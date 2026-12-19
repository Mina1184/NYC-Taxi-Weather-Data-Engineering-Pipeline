"""Step 3 - Data quality: apply rules, send bad rows to quarantine, count them."""
import os
import sys
import json
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config


def run_quality_checks(month):
    df = pd.read_parquet(os.path.join(config.SILVER_DIR, f"trips_clean_{month}.parquet"))
    zones = pd.read_parquet(os.path.join(config.SILVER_DIR, "zones.parquet"))
    valid_zone_ids = set(zones["location_id"])

    # Each rule returns True for the BAD rows
    rules = {
        "not_null_keys": df[["pickup_datetime", "dropoff_datetime",
                             "pu_location_id", "do_location_id"]].isnull().any(axis=1),
        "dropoff_after_pickup": df["dropoff_datetime"] <= df["pickup_datetime"],
        "valid_distance_0_to_100": ~df["trip_distance"].between(0.01, 100),
        "valid_fare_0_to_500": ~df["fare_amount"].between(0.01, 500),
        "valid_passengers_1_to_6": ~df["passenger_count"].between(1, 6),
        "valid_zone_reference": ~(df["pu_location_id"].isin(valid_zone_ids)
                                  & df["do_location_id"].isin(valid_zone_ids)),
        "pickup_inside_month": df["pickup_datetime"].dt.strftime("%Y-%m") != month,
    }

    failed_rules = pd.Series("", index=df.index)
    report = {}
    for name, bad in rules.items():
        report[name] = int(bad.sum())
        failed_rules[bad] = failed_rules[bad] + name + ";"
        print(f"  rule {name}: {report[name]} bad rows")

    is_bad = failed_rules != ""

    # bad rows -> quarantine (with the reason), good rows -> silver "valid"
    quarantine = df[is_bad].copy()
    quarantine["failed_rules"] = failed_rules[is_bad]
    quarantine.to_csv(os.path.join(config.QUARANTINE_DIR, f"trips_{month}.csv"), index=False)
    df[~is_bad].to_parquet(os.path.join(config.SILVER_DIR, f"trips_valid_{month}.parquet"), index=False)

    with open(os.path.join(config.QUARANTINE_DIR, f"quality_report_{month}.json"), "w") as f:
        json.dump(report, f, indent=2)

    config.add_row_count(month, "quarantine", is_bad.sum())
    config.add_row_count(month, "silver_valid", (~is_bad).sum())
    for name, count in report.items():
        config.add_row_count(month, f"quarantine_{name}", count)
    print(f"  valid: {(~is_bad).sum()} | quarantined: {is_bad.sum()}")


if __name__ == "__main__":
    run_quality_checks(sys.argv[1] if len(sys.argv) > 1 else config.START_MONTH)
