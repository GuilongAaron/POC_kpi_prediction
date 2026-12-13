#!/usr/bin/env python3
"""
generate_day_lookup.py

Generate lookup tables for day-of-week features.

Outputs
-------
lookup/
    day_feature_lookup.csv
    day_feature_lookup.py

The CSV file is intended for QA / auditing.

The Python file is intended for runtime import.

DO NOT edit the generated Python file manually.

Weekday convention
------------------
Sunday = 0, Monday = 1, ..., Saturday = 6.

Features
--------
day_sin, day_cos : sin / cos of 2 * pi * weekday / 7
flag_weekday     : 1 for Monday..Friday, else 0
flag_holiday     : 1 for Saturday / Sunday, or for any date listed in
                   holiday.csv, else 0

Holiday file
------------
<project root>/holiday.csv, with a header row and a column named "date"
(dates in YYYY-MM-DD):

    date
    2026-12-08
    2026-12-09

If the file does not exist, only Saturday / Sunday are flagged as holiday.

The generated Python file embeds the holiday dates, so runtime code does not
read any file.
"""

from pathlib import Path
import math
import pandas as pd

# ==========================================================
# Paths
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

LOOKUP_DIR = PROJECT_ROOT / "lookup"

HOLIDAY_CSV = PROJECT_ROOT / "holiday.csv"

DAY_LOOKUP_CSV = LOOKUP_DIR / "day_feature_lookup.csv"
DAY_LOOKUP_PY = LOOKUP_DIR / "day_feature_lookup.py"


# ==========================================================
# Configuration
# ==========================================================

DAYS_PER_WEEK = 7

# Index = weekday number. Sunday = 0.
WEEKDAY_NAMES = [
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
]

WEEKEND_WEEKDAYS = (0, 6)


# ==========================================================
# Feature generation
# ==========================================================


def flag_weekday(weekday: int) -> int:
    """
    Weekday flag

    Monday..Friday -> 1
    """

    return int(1 <= weekday <= 5)


def flag_weekend(weekday: int) -> int:
    """
    Weekend flag

    Sunday, Saturday -> 1
    """

    return int(weekday in WEEKEND_WEEKDAYS)


# ==========================================================
# Holiday loading
# ==========================================================


def load_holiday_dates() -> list:
    """
    Load holiday dates from holiday.csv as sorted YYYY-MM-DD strings.
    """

    if not HOLIDAY_CSV.exists():

        print(f"[WARN] Holiday file not found: {HOLIDAY_CSV}")
        print("[WARN] Only Saturday / Sunday will be flagged as holiday.")

        return []

    df = pd.read_csv(HOLIDAY_CSV)

    if "date" not in df.columns:
        raise ValueError(f"{HOLIDAY_CSV} must have a header column named 'date'")

    try:
        dates = pd.to_datetime(df["date"].dropna(), format="%Y-%m-%d")
    except ValueError as e:
        raise ValueError(f"{HOLIDAY_CSV}: dates must be YYYY-MM-DD ({e})") from None

    return sorted({d.strftime("%Y-%m-%d") for d in dates})


# ==========================================================
# Python module template
# ==========================================================

RUNTIME_HELPER = '''

WEEKEND_WEEKDAYS = (0, 6)


def get_day_features(d):
    """
    Return (day_sin, day_cos, flag_weekday, flag_holiday) for a date.

    d can be a datetime.date, datetime.datetime or pandas.Timestamp.
    Weekday convention: Sunday = 0, Monday = 1, ..., Saturday = 6.
    """

    weekday = (d.weekday() + 1) % 7

    day_sin, day_cos, flag_weekday = DAY_FEATURE_LOOKUP[weekday]

    flag_holiday = int(
        weekday in WEEKEND_WEEKDAYS or d.strftime("%Y-%m-%d") in HOLIDAY_DATES
    )

    return day_sin, day_cos, flag_weekday, flag_holiday
'''


# ==========================================================
# Main
# ==========================================================


def main():

    LOOKUP_DIR.mkdir(parents=True, exist_ok=True)

    holiday_dates = load_holiday_dates()

    rows = []

    runtime_lookup = []

    for weekday in range(DAYS_PER_WEEK):

        angle = 2.0 * math.pi * weekday / DAYS_PER_WEEK

        day_sin = math.sin(angle)
        day_cos = math.cos(angle)

        weekday_flag = flag_weekday(weekday)

        rows.append(
            {
                "weekday_index": weekday,
                "weekday_name": WEEKDAY_NAMES[weekday],
                "day_sin": round(day_sin, 6),
                "day_cos": round(day_cos, 6),
                "flag_weekday": weekday_flag,
                "flag_holiday_weekend": flag_weekend(weekday),
            }
        )

        runtime_lookup.append((day_sin, day_cos, weekday_flag))

    # ------------------------------------------------------
    # CSV
    # ------------------------------------------------------

    df = pd.DataFrame(rows)

    df.to_csv(DAY_LOOKUP_CSV, index=False, float_format="%.6f")

    # ------------------------------------------------------
    # Python
    # ------------------------------------------------------

    with open(DAY_LOOKUP_PY, "w", encoding="utf-8") as f:

        f.write('"""\n')
        f.write("AUTO-GENERATED FILE.\n\n")
        f.write("Generated by:\n")
        f.write("    utils/generate_day_lookup.py\n\n")
        f.write("DO NOT EDIT MANUALLY.\n")
        f.write('"""\n\n')

        f.write("# Index = weekday (Sunday = 0 ... Saturday = 6)\n")
        f.write("# Value = (day_sin, day_cos, flag_weekday)\n")
        f.write("DAY_FEATURE_LOOKUP = [\n")

        for day_sin, day_cos, weekday_flag in runtime_lookup:

            f.write(f"    ({day_sin:.12f}, {day_cos:.12f}, {weekday_flag}),\n")

        f.write("]\n\n")

        f.write("# Dates listed in holiday.csv (YYYY-MM-DD).\n")
        f.write("# Saturday / Sunday are handled by WEEKEND_WEEKDAYS.\n")
        f.write("HOLIDAY_DATES = frozenset([\n")

        for d in holiday_dates:

            f.write(f'    "{d}",\n')

        f.write("])\n")

        f.write(RUNTIME_HELPER)

    print(f"[INFO] CSV : {DAY_LOOKUP_CSV}")
    print(f"[INFO] PY  : {DAY_LOOKUP_PY}")
    print(f"[INFO] Generated {DAYS_PER_WEEK} weekday entries.")
    print(f"[INFO] Embedded {len(holiday_dates)} holiday dates.")


# ==========================================================
# Entry
# ==========================================================

if __name__ == "__main__":
    main()
