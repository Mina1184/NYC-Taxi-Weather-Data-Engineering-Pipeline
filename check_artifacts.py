"""Check expected Bronze/Silver/Gold Parquet artifacts without guessing or fabricating data."""
import os
import sys
import pyarrow.parquet as pq

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

MONTHS = ["2024-01", "2024-02", "2024-03"]

def check(path, parquet=False):
    if not os.path.isfile(path):
        return "MISSING"
    if os.path.getsize(path) == 0:
        return "EMPTY"
    if parquet:
        try:
            meta = pq.ParquetFile(path).metadata
            return f"OK ({meta.num_rows:,} rows, {os.path.getsize(path):,} bytes)"
        except Exception as exc:
            return f"INVALID PARQUET ({exc})"
    return f"OK ({os.path.getsize(path):,} bytes)"

def main():
    print("BRONZE")
    paths = [os.path.join(config.BRONZE_DIR, "taxi_zone_lookup.csv")]
    for m in MONTHS:
        paths += [
            os.path.join(config.BRONZE_DIR, f"yellow_tripdata_{m}.parquet"),
            os.path.join(config.BRONZE_DIR, f"weather_{m}.json"),
        ]
    for p in paths:
        print(os.path.relpath(p, config.BASE_DIR), "->", check(p, p.endswith(".parquet")))
    print("\\nSILVER")
    paths = [os.path.join(config.SILVER_DIR, "zones.parquet")]
    for m in MONTHS:
        paths += [
            os.path.join(config.SILVER_DIR, f"trips_clean_{m}.parquet"),
            os.path.join(config.SILVER_DIR, f"trips_valid_{m}.parquet"),
            os.path.join(config.SILVER_DIR, f"weather_{m}.parquet"),
        ]
    for p in paths:
        print(os.path.relpath(p, config.BASE_DIR), "->", check(p, p.endswith(".parquet")))
    print("\\nGOLD")
    for m in MONTHS:
        p = os.path.join(config.GOLD_DIR, f"daily_summary_{m}.parquet")
        print(os.path.relpath(p, config.BASE_DIR), "->", check(p, True))

if __name__ == "__main__":
    main()
