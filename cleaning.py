"""Step 2 - Cleaning: read bronze, fix problems, save clean Parquet files to silver."""
import os
import sys
import json
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

TAXI_COLUMNS = {
    "tpep_pickup_datetime": "pickup_datetime",
    "tpep_dropoff_datetime": "dropoff_datetime",
    "passenger_count": "passenger_count",
    "trip_distance": "trip_distance",
    "PULocationID": "pu_location_id",
    "DOLocationID": "do_location_id",
    "payment_type": "payment_type",
    "fare_amount": "fare_amount",
    "tip_amount": "tip_amount",
    "total_amount": "total_amount",
}


def clean_zones():
    df = pd.read_csv(os.path.join(config.BRONZE_DIR, "taxi_zone_lookup.csv"))
    df = df.rename(columns={
        "LocationID": "location_id",
        "Borough": "borough",
        "Zone": "zone_name",
        "service_zone": "service_zone",
    })
    df = df.drop_duplicates(subset="location_id")
    # missing text -> "Unknown", remove extra spaces
    for col in ["borough", "zone_name", "service_zone"]:
        df[col] = df[col].fillna("Unknown").str.strip()
    df.to_parquet(os.path.join(config.SILVER_DIR, "zones.parquet"), index=False)
    return len(df)


def clean_weather(month):
    with open(os.path.join(config.BRONZE_DIR, f"weather_{month}.json")) as f:
        daily = json.load(f)["daily"]
    df = pd.DataFrame({
        "date": daily["time"],
        "temp_mean": daily["temperature_2m_mean"],
        "precipitation_mm": daily["precipitation_sum"],
    })
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset="date")
    df["temp_mean"] = df["temp_mean"].fillna(df["temp_mean"].mean()).round(1)
    df["precipitation_mm"] = df["precipitation_mm"].fillna(0)
    df["is_rainy"] = df["precipitation_mm"] >= 1   # 1 mm or more = rainy day
    df.to_parquet(os.path.join(config.SILVER_DIR, f"weather_{month}.parquet"), index=False)
    return len(df)


def clean_taxi(month):
    path = os.path.join(config.BRONZE_DIR, f"yellow_tripdata_{month}.parquet")
    df = pd.read_parquet(path, columns=list(TAXI_COLUMNS.keys()))
    df = df.rename(columns=TAXI_COLUMNS)

    # 1. remove duplicates
    df = df.drop_duplicates()

    # 2. fix data types
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"])
    df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"])

    # 3. handle missing values
    df["passenger_count"] = df["passenger_count"].fillna(1).astype(int)
    df["payment_type"] = df["payment_type"].fillna(0).astype(int)
    for col in ["fare_amount", "tip_amount", "total_amount"]:
        df[col] = df[col].fillna(0)

    # 4. standardise codes (unknown payment codes -> 0 = Unknown)
    df.loc[~df["payment_type"].isin(config.PAYMENT_TYPES.keys()), "payment_type"] = 0

    # 5. new useful columns
    df["pickup_date"] = df["pickup_datetime"].dt.strftime("%Y-%m-%d")
    df["pickup_hour"] = df["pickup_datetime"].dt.hour
    df["trip_minutes"] = (
        (df["dropoff_datetime"] - df["pickup_datetime"]).dt.total_seconds() / 60
    ).round(2)

    df.to_parquet(os.path.join(config.SILVER_DIR, f"trips_clean_{month}.parquet"), index=False)
    return len(df)


def run_cleaning(month):
    os.makedirs(config.SILVER_DIR, exist_ok=True)
    os.makedirs(config.GOLD_DIR, exist_ok=True)
    os.makedirs(config.QUARANTINE_DIR, exist_ok=True)
    zones = clean_zones()
    weather = clean_weather(month)
    trips = clean_taxi(month)
    config.add_row_count(month, "silver", trips)
    # Explicit artifact check: cleaned trip data must exist as Parquet for this month.
    clean_path = os.path.join(config.SILVER_DIR, f"trips_clean_{month}.parquet")
    check = pd.read_parquet(clean_path, columns=["pickup_datetime"])
    config.add_row_count(month, "silver_clean_parquet", len(check))
    print(f"  silver rows -> trips: {trips}, zones: {zones}, weather days: {weather}")


def build_gold(month):
    """Gold = ready for use: one row per day with trip numbers + weather."""
    trips = pd.read_parquet(os.path.join(config.SILVER_DIR, f"trips_valid_{month}.parquet"))
    weather = pd.read_parquet(os.path.join(config.SILVER_DIR, f"weather_{month}.parquet"))

    daily = trips.groupby("pickup_date").agg(
        total_trips=("pickup_datetime", "count"),
        avg_fare=("fare_amount", "mean"),
        avg_tip=("tip_amount", "mean"),
        avg_distance=("trip_distance", "mean"),
    ).reset_index().round(2)

    weather = weather.rename(columns={"date": "pickup_date"})
    daily = daily.merge(weather, on="pickup_date", how="left")
    gold_path = os.path.join(config.GOLD_DIR, f"daily_summary_{month}.parquet")
    daily.to_parquet(gold_path, index=False)
    # Gold is a separate analytics output. It is NOT the source for fact_trips.
    config.add_row_count(month, "gold_daily_summary", len(daily))
    print(f"  gold daily_summary rows: {len(daily)}")


if __name__ == "__main__":
    run_cleaning(sys.argv[1] if len(sys.argv) > 1 else config.START_MONTH)
