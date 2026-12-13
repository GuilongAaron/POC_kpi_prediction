"""
time_index.py

Utility functions for converting between global timeline indices and
day/slot indices.

This module is intentionally stateless. It performs index conversion only
and does not depend on lookup tables, KPI data or dataset construction.

###need anchor-to-history
###need datetime_string convert

"""

from __future__ import annotations

# =============================================================================
# Constants
# =============================================================================

MINUTES_PER_DAY = 24 * 60


# =============================================================================
# Basic Utilities
# =============================================================================


def points_per_hour(sample_interval_minutes: int) -> int:
    """
    Return the number of sampling points in one hour.

    Args:
        sample_interval_minutes:
            Sampling interval in minutes.

    Returns:
        Number of points per hour.
    """
    if 60 % sample_interval_minutes != 0:
        raise ValueError(f"Invalid sampling interval: {sample_interval_minutes}")

    return 60 // sample_interval_minutes


def points_per_day(sample_interval_minutes: int) -> int:
    """
    Return the number of sampling points in one day.

    Args:
        sample_interval_minutes:
            Sampling interval in minutes.

    Returns:
        Number of points per day.
    """
    if MINUTES_PER_DAY % sample_interval_minutes != 0:
        raise ValueError(f"Invalid sampling interval: {sample_interval_minutes}")

    return MINUTES_PER_DAY // sample_interval_minutes


# =============================================================================
# Global <-> Day / Slot
# =============================================================================


def global_to_day_slot(
    global_index: int,
    sample_interval_minutes: int,
) -> tuple[int, int]:
    """
    Convert a global index to (day, slot).

    Args:
        global_index:
            Global timeline index.

        sample_interval_minutes:
            Sampling interval in minutes.

    Returns:
        (day_index, slot_index)
    """
    if global_index < 0:
        raise ValueError("Global index must be non-negative.")

    ppd = points_per_day(sample_interval_minutes)

    day = global_index // ppd
    slot = global_index % ppd

    return day, slot


def day_slot_to_global(
    day: int,
    slot: int,
    sample_interval_minutes: int,
) -> int:
    """
    Convert (day, slot) to global index.

    Args:
        day:
            Day index.

        slot:
            Slot index within the day.

        sample_interval_minutes:
            Sampling interval.

    Returns:
        Global index.
    """
    if day < 0:
        raise ValueError("Day must be non-negative.")

    ppd = points_per_day(sample_interval_minutes)

    if not 0 <= slot < ppd:
        raise ValueError(f"Slot must be between 0 and {ppd - 1}.")

    return day * ppd + slot


# =============================================================================
# Global <-> Day
# =============================================================================


def global_to_day(
    global_index: int,
    sample_interval_minutes: int,
) -> int:
    """
    Return the day index for a global index.
    """
    return global_to_day_slot(
        global_index,
        sample_interval_minutes,
    )[0]


def global_to_slot(
    global_index: int,
    sample_interval_minutes: int,
) -> int:
    """
    Return the slot index for a global index.
    """
    return global_to_day_slot(
        global_index,
        sample_interval_minutes,
    )[1]


# =============================================================================
# Offset Utilities
# =============================================================================


def offset_points(
    hours: int,
    sample_interval_minutes: int,
) -> int:
    """
    Convert hours into sampling points.

    Args:
        hours:
            Number of hours.

        sample_interval_minutes:
            Sampling interval.

    Returns:
        Number of sampling points.
    """
    return hours * points_per_hour(sample_interval_minutes)


def offset_days(
    days: int,
    sample_interval_minutes: int,
) -> int:
    """
    Convert days into sampling points.

    Args:
        days:
            Number of days.

        sample_interval_minutes:
            Sampling interval.

    Returns:
        Number of sampling points.
    """
    return days * points_per_day(sample_interval_minutes)


# =============================================================================
# Boundary Checking
# =============================================================================


def is_valid_global_index(
    global_index: int,
    timeline_length: int,
) -> bool:
    """
    Check whether a global index is inside the timeline.

    Args:
        global_index:
            Global index.

        timeline_length:
            Total number of timeline points.

    Returns:
        True if valid.
    """
    return 0 <= global_index < timeline_length


def require_valid_global_index(
    global_index: int,
    timeline_length: int,
) -> None:
    """
    Raise an exception if a global index is outside the timeline.

    Args:
        global_index:
            Global index.

        timeline_length:
            Total timeline length.
    """
    if not is_valid_global_index(global_index, timeline_length):
        raise IndexError(
            f"Global index {global_index} is outside "
            f"timeline [0, {timeline_length - 1}]."
        )
