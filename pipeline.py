"""Step 5 - Orchestration: run all tasks in order, log status and duration.

Usage:
    python orchestration/pipeline.py                  # incremental: loads the NEXT month after the watermark
    python orchestration/pipeline.py --month 2024-01  # run one specific month (safe to repeat)
"""
import os
import sys
import time
import argparse
from datetime import datetime
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config
from ingestion.ingestion import run_ingestion
from transformations.cleaning import run_cleaning, build_gold
from transformations.quality_checks import run_quality_checks
from warehouse.load_warehouse import run_load

# DAG dependencies:
# ingestion -> cleaning -> quality_checks -> {load_warehouse, build_gold}
# load_warehouse reads SILVER/trips_valid_*.parquet.
# build_gold independently reads SILVER/trips_valid_* + SILVER/weather_*.
# Gold is an analytics mart and is NOT loaded into fact_trips.
TASKS = [
    ("ingestion", run_ingestion),
    ("cleaning", run_cleaning),
    ("quality_checks", run_quality_checks),
    ("load_warehouse", run_load),
    ("build_gold", build_gold),
]


def write_log(run_id, month, task, status, seconds, message=""):
    row = pd.DataFrame([{
        "run_id": run_id, "month": month, "task": task, "status": status,
        "duration_sec": round(seconds, 2), "message": message,
    }])
    row.to_csv(config.LOG_FILE, mode="a", index=False, header=not os.path.exists(config.LOG_FILE))


def run_month(month):
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    print(f"\n=== Pipeline run {run_id} for month {month} ===")
    for name, func in TASKS:
        print(f"[{name}] started")
        start = time.time()
        try:
            func(month)
        except Exception as e:
            write_log(run_id, month, name, "failed", time.time() - start, str(e)[:200])
            print(f"[{name}] FAILED: {e}")
            raise
        seconds = time.time() - start
        write_log(run_id, month, name, "success", seconds)
        print(f"[{name}] success in {seconds:.1f}s")

    config.set_watermark(month)   # only after everything succeeded
    print(f"Watermark is now {config.get_watermark()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", help="specific month, e.g. 2024-01")
    args = parser.parse_args()

    if args.month:
        month = args.month
    else:
        month = config.shift_month(config.get_watermark(), 1)
        if month > config.END_MONTH:
            print(f"No new data. Last loaded month: {config.get_watermark()}")
            return
    run_month(month)


if __name__ == "__main__":
    main()
