"""Reproducible evidence for idempotency and month-by-month incremental loading.

Run from project root after PostgreSQL is configured:
  python orchestration/proof_tests.py idempotency 2024-01
  python orchestration/proof_tests.py incremental

The tests execute real pipeline runs and save measured counts to proof_results.csv.
"""
import os
import sys
import csv
import psycopg2
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config
from orchestration.pipeline import run_month


PROOF_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proof_results.csv")


def counts():
    conn = psycopg2.connect(**config.DB)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM fact_trips")
            total = int(cur.fetchone()[0])
            cur.execute("""
                SELECT d.year, d.month, COUNT(*)
                FROM fact_trips f JOIN dim_date d ON d.date_key=f.pickup_date_key
                GROUP BY d.year,d.month ORDER BY d.year,d.month
            """)
            by_month = {f"{y}-{m:02d}": int(n) for y,m,n in cur.fetchall()}
        return total, by_month
    finally:
        conn.close()


def save(rows):
    df = pd.DataFrame(rows)
    if os.path.exists(PROOF_FILE):
        old = pd.read_csv(PROOF_FILE)
        df = pd.concat([old, df], ignore_index=True)
    df.to_csv(PROOF_FILE, index=False)


def idempotency_test(month):
    run_month(month)
    total_1, month_counts_1 = counts()
    month_1 = month_counts_1.get(month, 0)
    run_month(month)
    total_2, month_counts_2 = counts()
    month_2 = month_counts_2.get(month, 0)
    passed = total_1 == total_2 and month_1 == month_2
    rows = [
        {"test":"idempotency","month":month,"measurement":"total_fact_rows_after_run_1","value":total_1,"status":"measured"},
        {"test":"idempotency","month":month,"measurement":"total_fact_rows_after_run_2","value":total_2,"status":"measured"},
        {"test":"idempotency","month":month,"measurement":"month_fact_rows_after_run_1","value":month_1,"status":"measured"},
        {"test":"idempotency","month":month,"measurement":"month_fact_rows_after_run_2","value":month_2,"status":"measured"},
        {"test":"idempotency","month":month,"measurement":"same_counts","value":int(passed),"status":"PASSED" if passed else "FAILED"},
    ]
    save(rows)
    print("\n--- IDEMPOTENCY TEST ---")
    print(f"Total fact rows after run 1: {total_1:,}")
    print(f"Total fact rows after run 2: {total_2:,}")
    print(f"{month} rows after run 1: {month_1:,}")
    print(f"{month} rows after run 2: {month_2:,}")
    print("PASSED" if passed else "FAILED")
    return passed


def incremental_test():
    """Run the three configured months in order and measure each monthly increase."""
    months = []
    month = config.START_MONTH
    while month <= config.END_MONTH:
        months.append(month)
        month = config.shift_month(month, 1)
    initial_total, initial_months = counts()
    if initial_total != 0:
        raise RuntimeError(
            "Incremental proof requires an empty fact_trips table. "
            "Use a fresh test database, reset the schema, then run this test."
        )
    results = []
    for month in months:
        before_total, before_months = counts()
        run_month(month)
        after_total, after_months = counts()
        delta = after_total - before_total
        this_month = after_months.get(month, 0)
        passed = delta == this_month and this_month > 0
        results.append({"test":"incremental","month":month,"measurement":"warehouse_total_before","value":before_total,"status":"measured"})
        results.append({"test":"incremental","month":month,"measurement":"warehouse_total_after","value":after_total,"status":"measured"})
        results.append({"test":"incremental","month":month,"measurement":"new_rows_loaded","value":delta,"status":"PASSED" if passed else "FAILED"})
        print(f"{month}: total {before_total:,} -> {after_total:,}; new rows {delta:,}; month rows {this_month:,}; {'PASSED' if passed else 'FAILED'}")
        if not passed:
            raise AssertionError(f"Incremental check failed for {month}")
    save(results)
    print(f"Incremental proof saved to {PROOF_FILE}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "idempotency":
        idempotency_test(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "incremental":
        incremental_test()
    else:
        print(__doc__)
