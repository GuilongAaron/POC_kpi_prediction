#!/usr/bin/env python3
"""
generate_dummy_raw.py

Generate dummy KPI data.

Output:
    dummy_raw.csv

Time:
    2026-04-09 00:00 UTC
    9 days
    5-minute interval
Rows:
    2592
"""

from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "Data"
CALENDAR_DIR = PROJECT_ROOT / "calendar"

RAW_FILE = DATA_DIR / "dummy_raw.csv"
OUTPUT_FILE = DATA_DIR / "dummy_preprocessed.csv"

HOLIDAY_FILE = CALENDAR_DIR / "holiday_calendar.csv"

# ==========================================================
# Configuration
# ==========================================================

START_TIME = datetime(2026, 4, 9, 0, 0, 0, tzinfo=timezone.utc)

NUM_DAYS = 9

INTERVAL_MINUTES = 5

OUTPUT_FILE = DATA_DIR / "dummy_raw.csv"

SEED = 42


# ==========================================================
# Helper functions
# ==========================================================


def clip(values):
    """Clip values into [-1, 1]."""
    return np.clip(values, -1.0, 1.0)


def generate_day_profile(hours):
    """
    Generate a smooth daytime profile.

    Daytime:
        08:00 ~ 19:00

    Output roughly in [-1, 1].
    """

    profile = np.zeros_like(hours, dtype=float)

    daytime = (hours >= 8) & (hours <= 19)

    # Smooth half sine during daytime
    x = (hours[daytime] - 8) / 11.0 * np.pi
    profile[daytime] = np.sin(x)

    # Nighttime slightly negative
    profile[~daytime] = -0.35

    return profile


# ==========================================================
# Main
# ==========================================================


def main():

    np.random.seed(SEED)

    total_points = NUM_DAYS * 24 * (60 // INTERVAL_MINUTES)

    timestamps = [
        START_TIME + timedelta(minutes=i * INTERVAL_MINUTES)
        for i in range(total_points)
    ]

    hours = np.array([t.hour + t.minute / 60.0 for t in timestamps])

    day_profile = generate_day_profile(hours)

    t = np.arange(total_points)

    # ------------------------------------------------------
    # Metric 1
    # Smooth + daytime
    # ------------------------------------------------------

    metric_1 = (
        0.65 * day_profile
        + 0.18 * np.sin(2 * np.pi * t / 288)
        + 0.05 * np.random.randn(total_points)
    )

    # ------------------------------------------------------
    # Metric 2
    # Phase shifted
    # ------------------------------------------------------

    metric_2 = (
        0.55 * day_profile
        + 0.22 * np.sin(2 * np.pi * (t + 20) / 288)
        + 0.06 * np.random.randn(total_points)
    )

    # ------------------------------------------------------
    # Metric 3
    # Higher frequency
    # ------------------------------------------------------

    metric_3 = (
        0.45 * day_profile
        + 0.12 * np.sin(2 * np.pi * t / 36)
        + 0.10 * np.random.randn(total_points)
    )

    # ------------------------------------------------------
    # Metric 4
    # Very smooth
    # ------------------------------------------------------

    metric_4 = (
        0.75 * day_profile
        + 0.08 * np.sin(2 * np.pi * t / 576)
        + 0.03 * np.random.randn(total_points)
    )

    # ------------------------------------------------------
    # Metric 5
    # Related to metric1 + spikes
    # ------------------------------------------------------

    metric_5 = 0.70 * metric_1 + 0.12 * np.random.randn(total_points)

    spike_idx = np.random.choice(total_points, size=20, replace=False)

    metric_5[spike_idx] += np.random.uniform(0.25, 0.45, size=len(spike_idx))

    # Clip

    metric_1 = clip(metric_1)
    metric_2 = clip(metric_2)
    metric_3 = clip(metric_3)
    metric_4 = clip(metric_4)
    metric_5 = clip(metric_5)

    # DataFrame

    df = pd.DataFrame(
        {
            "timestamp": [ts.strftime("%Y-%m-%dT%H:%M:%SZ") for ts in timestamps],
            "metric_1": metric_1,
            "metric_2": metric_2,
            "metric_3": metric_3,
            "metric_4": metric_4,
            "metric_5": metric_5,
        }
    )

    df.to_csv(OUTPUT_FILE, index=False, float_format="%.6f")

    print(f"Generated {OUTPUT_FILE}")
    print(f"Rows : {len(df)}")
    print(f"Time : {df.iloc[0]['timestamp']} -> {df.iloc[-1]['timestamp']}")


if __name__ == "__main__":
    main()
