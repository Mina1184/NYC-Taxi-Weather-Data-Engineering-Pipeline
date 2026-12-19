"""Settings and small helper functions used by the whole pipeline."""
import os
import json
import calendar
import pandas as pd

# ---------- Folders ----------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRONZE_DIR = os.path.join(BASE_DIR, "data", "bronze")
SILVER_DIR = os.path.join(BASE_DIR, "data", "silver")
GOLD_DIR = os.path.join(BASE_DIR, "data", "gold")
QUARANTINE_DIR = os.path.join(BASE_DIR, "data", "quarantine")

WATERMARK_FILE = os.path.join(BASE_DIR, "config", "watermark.json")
LOG_FILE = os.path.join(BASE_DIR, "orchestration", "run_log.csv")
ROW_COUNTS_FILE = os.path.join(BASE_DIR, "orchestration", "row_counts.csv")

# ---------- Data sources ----------
# Months we are allowed to load (each month = one new taxi file)
START_MONTH = "2024-01"
END_MONTH = "2024-03"

TAXI_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{month}.parquet"
ZONE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
WEATHER_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude=40.71&longitude=-74.01"
    "&start_date={start}&end_date={end}"
    "&daily=temperature_2m_mean,precipitation_sum"
    "&timezone=America/New_York"
)

# Payment codes -> names
PAYMENT_TYPES = {
    0: "Unknown",
    1: "Credit card",
    2: "Cash",
    3: "No charge",
    4: "Dispute",
    5: "Unknown",
    6: "Voided trip",
}

# ---------- PostgreSQL (change here or use environment variables) ----------
DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "nyc_taxi_dw"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}


# ---------- Month helpers ----------
def shift_month(month, n):
    """shift_month('2024-01', 1) -> '2024-02'"""
    year, m = map(int, month.split("-"))
    index = year * 12 + (m - 1) + n
    return f"{index // 12}-{index % 12 + 1:02d}"


def month_range(month):
    """Return first and last day of a month as strings."""
    year, m = map(int, month.split("-"))
    last_day = calendar.monthrange(year, m)[1]
    return f"{month}-01", f"{month}-{last_day:02d}"


# ---------- Watermark (incremental load) ----------
def get_watermark():
    """Last month that was loaded successfully."""
    if os.path.exists(WATERMARK_FILE):
        with open(WATERMARK_FILE) as f:
            return json.load(f)["last_loaded_month"]
    return shift_month(START_MONTH, -1)  # nothing loaded yet


def set_watermark(month):
    """Save the watermark (never moves backwards)."""
    if month > get_watermark():
        with open(WATERMARK_FILE, "w") as f:
            json.dump({"last_loaded_month": month}, f)


# ---------- Row counts (proof that the pipeline works) ----------
def add_row_count(month, stage, rows):
    """Save the number of rows at a stage. Re-running replaces the old value."""
    new = pd.DataFrame([{"month": month, "stage": stage, "rows": int(rows)}])
    if os.path.exists(ROW_COUNTS_FILE):
        old = pd.read_csv(ROW_COUNTS_FILE)
        old = old[~((old["month"] == month) & (old["stage"] == stage))]
        new = pd.concat([old, new], ignore_index=True)
    new.to_csv(ROW_COUNTS_FILE, index=False)
