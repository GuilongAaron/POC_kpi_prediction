"""
dataset_builder/config.py

Experiment configuration for dataset construction.

This module stores dataset generation parameters only.
It does not implement:
- timeline processing
- index conversion
- sample generation
- label generation
- validation logic
"""

from dataclasses import dataclass


# ============================================================
# User Configuration
# ============================================================

# Timeline bucket interval.
# The input timeline is expected to be continuous with this interval.
BUCKET_INTERVAL_MINUTES = 5


# Historical context length.
# History window is defined by weeks.
HISTORY_WEEKS = 1


# Prediction horizon.
# Labels start from Anchor Time + 1 bucket.
# Current scope: future 4 hours.
PREDICTION_HOURS = 4


# Anchor offsets.
# Sampling policy may generate anchor points with these offsets.
# This configuration does not generate anchors.
ANCHOR_OFFSETS = [0, 5, 10]


# Production bucket offset.
# Current production timeline alignment starts from offset 0.
PRODUCTION_BUCKET_OFFSET = 0


# ============================================================
# Derived Configuration
# ============================================================

# One day bucket count.
POINTS_PER_DAY = (24 * 60) // BUCKET_INTERVAL_MINUTES


# Business-defined history days.
#
# Example:
# HISTORY_WEEKS = 1
#
# HISTORY_DAYS = 1 + 7 * 1 + 1 = 9
#
# The additional days are intentionally preserved as part of
# the dataset design definition.
HISTORY_DAYS = 1 + 7 * HISTORY_WEEKS + 1


# Total historical points required by one sample.
HISTORY_POINTS = HISTORY_DAYS * POINTS_PER_DAY


# Prediction points.
PREDICTION_POINTS = (
    PREDICTION_HOURS * 60
) // BUCKET_INTERVAL_MINUTES


# ============================================================
# Validation
# ============================================================

def validate_config() -> None:
    """
    Validate experiment configuration consistency.
    """

    if BUCKET_INTERVAL_MINUTES <= 0:
        raise ValueError(
            "BUCKET_INTERVAL_MINUTES must be positive"
        )

    if HISTORY_WEEKS <= 0:
        raise ValueError(
            "HISTORY_WEEKS must be positive"
        )

    if PREDICTION_HOURS <= 0:
        raise ValueError(
            "PREDICTION_HOURS must be positive"
        )

    if PRODUCTION_BUCKET_OFFSET not in range(
        BUCKET_INTERVAL_MINUTES
    ):
        raise ValueError(
            "Invalid PRODUCTION_BUCKET_OFFSET"
        )

    for offset in ANCHOR_OFFSETS:
        if offset < 0:
            raise ValueError(
                "ANCHOR_OFFSETS cannot contain negative values"
            )

        if offset >= BUCKET_INTERVAL_MINUTES:
            raise ValueError(
                "ANCHOR_OFFSET must be within bucket interval"
            )


# ============================================================
# Public Configuration Object
# ============================================================

@dataclass(frozen=True)
class DatasetConfig:
    """
    Immutable runtime configuration.

    Components receive this object instead of
    directly depending on module-level variables.
    """

    bucket_interval_minutes: int = BUCKET_INTERVAL_MINUTES

    history_weeks: int = HISTORY_WEEKS
    history_days: int = HISTORY_DAYS
    history_points: int = HISTORY_POINTS

    prediction_hours: int = PREDICTION_HOURS
    prediction_points: int = PREDICTION_POINTS

    anchor_offsets: tuple = tuple(ANCHOR_OFFSETS)

    production_bucket_offset: int = (
        PRODUCTION_BUCKET_OFFSET
    )


# Validate when imported.
validate_config()