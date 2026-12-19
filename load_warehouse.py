"""Step 4 - Load silver data into the PostgreSQL star schema.
Idempotent: for a month we first DELETE that month's rows, then insert them again.
"""
import io
import os
import sys
import json
import calendar
import pandas as pd
import psycopg2

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

FACT_COLUMNS = ["pickup_date_key", "pickup_hour", "pickup_zone_key", "dropoff_zone_key",
                "payment_key", "passenger_count", "trip_distance", "trip_minutes",
                "fare_amount", "tip_amount", "total_amount"]


def create_schema(cur):
    with open(SCHEMA_FILE) as f:
        cur.execute(f.read())


def load_dimensions(cur, month):
    # dim_payment
    for key, name in config.PAYMENT_TYPES.items():
        cur.execute("""INSERT INTO dim_payment (payment_key, payment_type) VALUES (%s, %s)
                       ON CONFLICT (payment_key) DO UPDATE SET payment_type = EXCLUDED.payment_type""",
                    (key, name))

    # dim_zone
    zones = pd.read_parquet(os.path.join(config.SILVER_DIR, "zones.parquet"))
    for z in zones.itertuples():
        cur.execute("""INSERT INTO dim_zone (zone_key, borough, zone_name, service_zone)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT (zone_key) DO UPDATE SET borough = EXCLUDED.borough,
                       zone_name = EXCLUDED.zone_name, service_zone = EXCLUDED.service_zone""",
                    (int(z.location_id), z.borough, z.zone_name, z.service_zone))

    # dim_date (every day of the month)
    year, m = map(int, month.split("-"))
    days = calendar.monthrange(year, m)[1]
    for d in pd.date_range(f"{month}-01", periods=days):
        cur.execute("""INSERT INTO dim_date (date_key, full_date, year, month, day, day_name, is_weekend)
                       VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (date_key) DO NOTHING""",
                    (int(d.strftime("%Y%m%d")), d.date(), d.year, d.month, d.day,
                     d.strftime("%A"), d.weekday() >= 5))

    # dim_weather
    weather = pd.read_parquet(os.path.join(config.SILVER_DIR, f"weather_{month}.parquet"))
    for w in weather.itertuples():
        cur.execute("""INSERT INTO dim_weather (date_key, temp_mean, precipitation_mm, is_rainy)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT (date_key) DO UPDATE SET temp_mean = EXCLUDED.temp_mean,
                       precipitation_mm = EXCLUDED.precipitation_mm, is_rainy = EXCLUDED.is_rainy""",
                    (int(w.date.replace("-", "")), float(w.temp_mean),
                     float(w.precipitation_mm), bool(w.is_rainy)))


def load_fact(cur, month):
    df = pd.read_parquet(os.path.join(config.SILVER_DIR, f"trips_valid_{month}.parquet"))
    fact = pd.DataFrame({
        "pickup_date_key": df["pickup_datetime"].dt.strftime("%Y%m%d").astype(int),
        "pickup_hour": df["pickup_hour"].astype(int),
        "pickup_zone_key": df["pu_location_id"].astype(int),
        "dropoff_zone_key": df["do_location_id"].astype(int),
        "payment_key": df["payment_type"].astype(int),
        "passenger_count": df["passenger_count"].astype(int),
        "trip_distance": df["trip_distance"],
        "trip_minutes": df["trip_minutes"],
        "fare_amount": df["fare_amount"],
        "tip_amount": df["tip_amount"],
        "total_amount": df["total_amount"],
    })[FACT_COLUMNS]

    # idempotency: remove this month's rows first
    first = int(month.replace("-", "") + "01")
    last = int(month.replace("-", "") + "31")
    cur.execute("DELETE FROM fact_trips WHERE pickup_date_key BETWEEN %s AND %s", (first, last))

    # fast bulk insert with COPY
    buffer = io.StringIO()
    fact.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    cur.copy_expert(f"COPY fact_trips ({', '.join(FACT_COLUMNS)}) FROM STDIN WITH CSV", buffer)

    cur.execute("SELECT COUNT(*) FROM fact_trips WHERE pickup_date_key BETWEEN %s AND %s", (first, last))
    month_rows = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM fact_trips")
    total_rows = cur.fetchone()[0]
    config.add_row_count(month, "warehouse", month_rows)
    print(f"  warehouse rows for {month}: {month_rows} | total in fact_trips: {total_rows}")


def load_quarantine_summary(cur, month):
    path = os.path.join(config.QUARANTINE_DIR, f"quality_report_{month}.json")
    with open(path) as f:
        report = json.load(f)
    cur.execute("DELETE FROM quarantine_summary WHERE month = %s", (month,))
    for rule, count in report.items():
        cur.execute("INSERT INTO quarantine_summary (month, rule_name, bad_rows) VALUES (%s, %s, %s)",
                    (month, rule, count))


def run_load(month):
    conn = psycopg2.connect(**config.DB)
    try:
        with conn:  # one transaction: all or nothing
            with conn.cursor() as cur:
                create_schema(cur)
                load_dimensions(cur, month)
                load_fact(cur, month)
                load_quarantine_summary(cur, month)
    finally:
        conn.close()


if __name__ == "__main__":
    run_load(sys.argv[1] if len(sys.argv) > 1 else config.START_MONTH)
