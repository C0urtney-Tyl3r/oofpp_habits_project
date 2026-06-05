from datetime import datetime, timedelta
from functools import reduce
from typing import List, Tuple


def period_key(timestamp: str, periodicity: str) -> str:
    """Convert an ISO timestamp into a period bucket key."""
    dt = datetime.fromisoformat(timestamp)
    if periodicity == "daily":
        return dt.strftime("%Y-%m-%d")
    if periodicity == "weekly":
        iso_year, iso_week, _ = dt.isocalendar()
        return f"{iso_year}-W{iso_week:02d}"
    raise ValueError(f"Unknown periodicity: {periodicity!r}")


def next_period(key: str, periodicity: str) -> str:
    """Return the period key immediately following the given key."""
    if periodicity == "daily":
        dt = datetime.strptime(key, "%Y-%m-%d") + timedelta(days=1)
        return dt.strftime("%Y-%m-%d")
    year, week = int(key[:4]), int(key[6:])
    dt = datetime.strptime(f"{year}-W{week:02d}-1", "%G-W%V-%u") + timedelta(weeks=1)
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def previous_period(key: str, periodicity: str) -> str:
    """Return the period key immediately preceding the given key."""
    if periodicity == "daily":
        dt = datetime.strptime(key, "%Y-%m-%d") - timedelta(days=1)
        return dt.strftime("%Y-%m-%d")
    year, week = int(key[:4]), int(key[6:])
    dt = datetime.strptime(f"{year}-W{week:02d}-1", "%G-W%V-%u") - timedelta(weeks=1)
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def are_consecutive(key1: str, key2: str, periodicity: str) -> bool:
    """Return True if key2 is exactly one period after key1."""
    return next_period(key1, periodicity) == key2


def get_unique_period_keys(timestamps: List[str], periodicity: str) -> List[str]:
    """Convert timestamps into sorted unique period bucket keys."""
    return sorted(set(map(lambda ts: period_key(ts, periodicity), timestamps)))


def compute_longest_streak(timestamps: List[str], periodicity: str) -> int:
    """Compute the longest consecutive streak from completion timestamps."""
    keys = get_unique_period_keys(timestamps, periodicity)
    if not keys:
        return 0

    def _step(acc: dict, key: str) -> dict:
        current = acc["current"] + 1 if (
            acc["prev"] is not None and are_consecutive(acc["prev"], key, periodicity)
        ) else 1
        return {"prev": key, "current": current, "best": max(acc["best"], current)}

    return reduce(_step, keys, {"prev": None, "current": 0, "best": 0})["best"]


def compute_current_streak(timestamps: List[str], periodicity: str) -> int:
    """Compute the streak active as of today."""
    keys = get_unique_period_keys(timestamps, periodicity)
    if not keys:
        return 0
    today = period_key(datetime.now().isoformat(), periodicity)
    streak, expected = 0, today
    for key in reversed(keys):
        if key == expected:
            streak += 1
            expected = previous_period(expected, periodicity)
        elif key < expected:
            break
    return streak


def count_total_periods(created_at: str, periodicity: str) -> int:
    """Count total expected periods from habit creation to today."""
    delta = datetime.now() - datetime.fromisoformat(created_at)
    return max(delta.days + 1, 1) if periodicity == "daily" else max(delta.days // 7 + 1, 1)


def compute_completion_rate(timestamps: List[str], created_at: str, periodicity: str) -> float:
    """Calculate completion rate as a percentage."""
    total = count_total_periods(created_at, periodicity)
    completed = len(get_unique_period_keys(timestamps, periodicity))
    return round(min(completed / total * 100, 100.0), 1)


def count_breaks(timestamps: List[str], created_at: str, periodicity: str) -> int:
    """Count periods where the habit was not completed."""
    return max(count_total_periods(created_at, periodicity) -
               len(get_unique_period_keys(timestamps, periodicity)), 0)


def get_all_streaks(timestamps: List[str], periodicity: str) -> List[Tuple[str, str, int]]:
    """Return all streaks as (start_key, end_key, length) tuples."""
    keys = get_unique_period_keys(timestamps, periodicity)
    if not keys:
        return []
    streaks, start, length = [], keys[0], 1
    for prev, curr in zip(keys, keys[1:]):
        if are_consecutive(prev, curr, periodicity):
            length += 1
        else:
            streaks.append((start, prev, length))
            start, length = curr, 1
    streaks.append((start, keys[-1], length))
    return streaks