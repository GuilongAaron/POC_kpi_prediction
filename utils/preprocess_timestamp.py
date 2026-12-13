#!/usr/bin/env python3
"""
preprocess_timestamp.py

Preprocess timestamp features.

Input:
    Data/dummy_raw.csv

Output:
    Data/dummy_preprocessed.csv

Functions
---------
1. Floor timestamp to 5-minute bucket.
2. Generate cyclic hour features.
3. Generate working hour feature.
4. Generate cyclic weekday features.
5. Generate weekday feature.
6. Generate holiday feature.
"""

from pathlib import Path
from datetime import datetime
import math
import pandas as pd

# ==========================================================
# Paths
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "Data"
CALENDAR_DIR = PROJECT_ROOT / "calendar"

INPUT_FILE = DATA_DIR / "dummy_raw.csv"
OUTPUT_FILE = DATA_DIR / "dummy_preprocessed.csv"

HOLIDAY_FILE = CALENDAR_DIR / "holiday_calendar.csv"


# ==========================================================
# Holiday
# ==========================================================


def load_holiday_calendar(file_path: Path) -> set:
    """
    Load holiday dates.

    CSV format

    date,holiday_name

    2026-01-01,NewYear
    """

    holiday_set = set()

    if not file_path.exists():
        print("[INFO] holiday_calendar.csv not found.")
        print("[INFO] Weekend will be treated as holiday.")
        return holiday_set

    df = pd.read_csv(file_path)

    if "date" not in df.columns:
        raise ValueError("holiday_calendar.csv must contain column 'date'")

    holiday_set = set(df["date"].astype(str))

    print(f"[INFO] Loaded {len(holiday_set)} holidays.")

    return holiday_set


# ==========================================================
# Time helpers
# ==========================================================


def floor_to_5min(dt: datetime) -> datetime:
    """
    Floor timestamp to 5-minute bucket.
    """

    minute = (dt.minute // 5) * 5

    return dt.replace(minute=minute, second=0, microsecond=0)


def hour_decimal(dt: datetime) -> float:
    """
    Decimal hour.

    Example

    08:30

    -> 8.5
    """

    return dt.hour + dt.minute / 60.0


def is_working_hour(dt: datetime) -> int:
    """
    Working hour

    09:00 <= time < 17:30
    """

    minutes = dt.hour * 60 + dt.minute

    return int(9 * 60 <= minutes < 17 * 60 + 30)


def weekday_binary(dt: datetime) -> int:
    """
    Monday-Friday -> 1

    Weekend -> 0
    """

    return int(dt.weekday() < 5)


def holiday_binary(dt: datetime, holiday_set: set) -> int:
    """
    Weekend OR holiday calendar.
    """

    if dt.weekday() >= 5:
        return 1

    date_str = dt.strftime("%Y-%m-%d")

    return int(date_str in holiday_set)


# ==========================================================
# Main preprocess
# ==========================================================


def preprocess_timestamp(
    input_file: Path,
    output_file: Path,
    holiday_file: Path,
):

    holiday_set = load_holiday_calendar(holiday_file)

    df = pd.read_csv(input_file)

    bucket_times = []
    hour_sin = []
    hour_cos = []

    working_hours = []

    weekday_sin = []
    weekday_cos = []

    weekdays = []
    holidays = []

    for ts in df["timestamp"]:

        dt = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")

        bucket = floor_to_5min(dt)

        bucket_times.append(bucket.strftime("%Y-%m-%dT%H:%M:%SZ"))

        # ---------------------------
        # hour
        # ---------------------------

        h = hour_decimal(bucket)

        angle = 2.0 * math.pi * h / 24.0

        hour_sin.append(math.sin(angle))
        hour_cos.append(math.cos(angle))

        # ---------------------------
        # working hour
        # ---------------------------

        working_hours.append(is_working_hour(bucket))

        # ---------------------------
        # weekday
        # ---------------------------

        wd = bucket.weekday()

        weekdays.append(weekday_binary(bucket))

        angle = 2.0 * math.pi * wd / 7.0

        weekday_sin.append(math.sin(angle))

        weekday_cos.append(math.cos(angle))

        # ---------------------------
        # holiday
        # ---------------------------

        holidays.append(holiday_binary(bucket, holiday_set))

    # insert after timestamp

    insert_pos = 1

    df.insert(insert_pos, "bucket_time", bucket_times)

    insert_pos += 1
    df.insert(insert_pos, "hour_sin", hour_sin)

    insert_pos += 1
    df.insert(insert_pos, "hour_cos", hour_cos)

    insert_pos += 1
    df.insert(insert_pos, "working_hour", working_hours)

    insert_pos += 1
    df.insert(insert_pos, "weekday_sin", weekday_sin)

    insert_pos += 1
    df.insert(insert_pos, "weekday_cos", weekday_cos)

    insert_pos += 1
    df.insert(insert_pos, "weekday", weekdays)

    insert_pos += 1
    df.insert(insert_pos, "holiday", holidays)

    output_file.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(output_file, index=False, float_format="%.6f")

    print(f"[INFO] Input : {input_file}")
    print(f"[INFO] Output: {output_file}")
    print(f"[INFO] Rows  : {len(df)}")


# ==========================================================
# Entry
# ==========================================================

if __name__ == "__main__":

    preprocess_timestamp(INPUT_FILE, OUTPUT_FILE, HOLIDAY_FILE)
