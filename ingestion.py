"""Step 1 - Ingestion: download raw data into the bronze zone (no changes to the data)."""
import os
import sys
import json
import requests
import pyarrow.parquet as pq
from pathlib import Path

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config


def download_file(url, path):
    """Download a file and save it. Running again just overwrites it (idempotent)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp_path = path + ".part"
    print(f"  downloading {url}")
    response = requests.get(url, stream=True, timeout=(30, 300))
    response.raise_for_status()
    try:
        with open(temp_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
        if os.path.getsize(temp_path) == 0:
            raise RuntimeError(f"Downloaded file is empty: {url}")
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def ingest_taxi(month):
    """Source 1: taxi trips (Parquet)."""
    url = config.TAXI_URL.format(month=month)
    path = os.path.join(config.BRONZE_DIR, f"yellow_tripdata_{month}.parquet")
    download_file(url, path)
    parquet = pq.ParquetFile(path)
    rows = parquet.metadata.num_rows
    if rows < 10_000:
        raise RuntimeError(f"Unexpectedly small taxi source: {rows} rows")
    config.add_row_count(month, "source", rows)
    config.add_row_count(month, "bronze", rows)
    print(f"  taxi rows in bronze: {rows}")


def ingest_zones():
    """Source 2: taxi zone lookup (CSV)."""
    path = os.path.join(config.BRONZE_DIR, "taxi_zone_lookup.csv")
    download_file(config.ZONE_URL, path)


def ingest_weather(month):
    """Source 3: daily weather from Open-Meteo (JSON API)."""
    start, end = config.month_range(month)
    url = config.WEATHER_URL.format(start=start, end=end)
    print(f"  calling weather API for {start} -> {end}")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    path = os.path.join(config.BRONZE_DIR, f"weather_{month}.json")
    with open(path, "w") as f:
        json.dump(response.json(), f)


def verify_bronze(month):
    """Fail early if any raw source is missing, empty, or unreadable."""
    expected = [
        os.path.join(config.BRONZE_DIR, f"yellow_tripdata_{month}.parquet"),
        os.path.join(config.BRONZE_DIR, "taxi_zone_lookup.csv"),
        os.path.join(config.BRONZE_DIR, f"weather_{month}.json"),
    ]
    for path in expected:
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise FileNotFoundError(f"Bronze source missing or empty: {path}")
    pq.ParquetFile(expected[0])  # validates Parquet footer
    with open(expected[1], encoding="utf-8") as f:
        if not f.readline().strip():
            raise RuntimeError("Taxi zone CSV has no header")
    with open(expected[2], encoding="utf-8") as f:
        json.load(f)  # validates JSON syntax
    print("  bronze verification: 3/3 source files present and readable")


def run_ingestion(month):
    os.makedirs(config.BRONZE_DIR, exist_ok=True)
    ingest_taxi(month)
    ingest_zones()
    ingest_weather(month)
    verify_bronze(month)


if __name__ == "__main__":
    run_ingestion(sys.argv[1] if len(sys.argv) > 1 else config.START_MONTH)
