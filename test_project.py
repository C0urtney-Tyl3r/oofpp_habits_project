import pytest
from datetime import datetime, timedelta

from habit import Habit
from db import DatabaseManager
from counter import (
    period_key,
    next_period,
    previous_period,
    are_consecutive,
    get_unique_period_keys,
    compute_longest_streak,
    compute_current_streak,
    count_total_periods,
    compute_completion_rate,
    count_breaks,
    get_all_streaks,
)
from analyse import HabitAnalytics

# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

@pytest.fixture
def in_memory_db():
    """Provide a fresh in-memory DatabaseManager for each test."""
    return DatabaseManager(":memory:")


@pytest.fixture
def seeded_db(in_memory_db):
    """DB with a user and the 5 predefined habits seeded."""
    user_id = in_memory_db.get_or_create_user("test_user")
    in_memory_db.seed_predefined_habits(user_id)
    return in_memory_db, user_id


@pytest.fixture
def analytics(in_memory_db):
    """HabitAnalytics bound to an in-memory DB."""
    return HabitAnalytics(in_memory_db), in_memory_db


# ------------------------------------------------------------------
# Habit class tests
# ------------------------------------------------------------------

class TestHabit:
    def test_valid_daily_habit(self):
        h = Habit(user_id=1, name="Exercise", periodicity="daily")
        assert h.name == "Exercise"
        assert h.periodicity == "daily"
        assert h.completions == []
        assert h.habit_id is None

    def test_valid_weekly_habit(self):
        h = Habit(user_id=1, name="Clean", periodicity="weekly")
        assert h.periodicity == "weekly"

    def test_invalid_periodicity_raises(self):
        with pytest.raises(ValueError, match="Invalid periodicity"):
            Habit(user_id=1, name="Bad", periodicity="monthly")

    def test_add_completion_defaults_to_now(self):
        h = Habit(user_id=1, name="Read", periodicity="daily")
        ts = h.add_completion()
        assert len(h.completions) == 1
        assert ts == h.completions[0]

    def test_add_completion_custom_timestamp(self):
        h = Habit(user_id=1, name="Read", periodicity="daily")
        ts = "2024-03-15T08:00:00"
        h.add_completion(ts)
        assert h.completions[0] == ts

    def test_completions_sorted(self):
        h = Habit(user_id=1, name="Read", periodicity="daily")
        h.add_completion("2024-03-17T08:00:00")
        h.add_completion("2024-03-15T08:00:00")
        h.add_completion("2024-03-16T08:00:00")
        assert h.completions == sorted(h.completions)

    def test_to_dict(self):
        h = Habit(user_id=1, name="Meditate", periodicity="daily", habit_id=5)
        d = h.to_dict()
        assert d["name"] == "Meditate"
        assert d["habit_id"] == 5
        assert "completion_count" in d

    def test_repr(self):
        h = Habit(user_id=1, name="Run", periodicity="daily", habit_id=2)
        assert "Run" in repr(h)
        assert "daily" in repr(h)


# ------------------------------------------------------------------
# DatabaseManager tests
# ------------------------------------------------------------------

class TestDatabaseManager:
    def test_add_user(self, in_memory_db):
        uid = in_memory_db.add_user("alice")
        assert isinstance(uid, int)
        assert uid > 0

    def test_duplicate_user_raises(self, in_memory_db):
        import sqlite3
        in_memory_db.add_user("alice")
        with pytest.raises(sqlite3.IntegrityError):
            in_memory_db.add_user("alice")

    def test_get_or_create_user_creates(self, in_memory_db):
        uid = in_memory_db.get_or_create_user("bob")
        assert isinstance(uid, int)

    def test_get_or_create_user_returns_existing(self, in_memory_db):
        uid1 = in_memory_db.get_or_create_user("carol")
        uid2 = in_memory_db.get_or_create_user("carol")
        assert uid1 == uid2

    def test_add_habit(self, in_memory_db):
        uid = in_memory_db.add_user("dave")
        hid = in_memory_db.add_habit(uid, "Exercise", "daily")
        assert isinstance(hid, int)

    def test_get_habits_for_user(self, in_memory_db):
        uid = in_memory_db.add_user("eve")
        in_memory_db.add_habit(uid, "Exercise", "daily")
        in_memory_db.add_habit(uid, "Clean", "weekly")
        habits = in_memory_db.get_habits_for_user(uid)
        assert len(habits) == 2

    def test_delete_habit(self, in_memory_db):
        uid = in_memory_db.add_user("frank")
        hid = in_memory_db.add_habit(uid, "Read", "daily")
        assert in_memory_db.delete_habit(hid) is True
        assert in_memory_db.get_habit_by_id(hid) is None

    def test_delete_nonexistent_habit(self, in_memory_db):
        assert in_memory_db.delete_habit(9999) is False

    def test_record_completion(self, in_memory_db):
        uid = in_memory_db.add_user("grace")
        hid = in_memory_db.add_habit(uid, "Meditate", "daily")
        cid = in_memory_db.record_completion(hid)
        assert isinstance(cid, int)

    def test_get_completions_for_habit(self, in_memory_db):
        uid = in_memory_db.add_user("hank")
        hid = in_memory_db.add_habit(uid, "Stretch", "daily")
        ts1 = "2024-03-15T08:00:00"
        ts2 = "2024-03-16T08:00:00"
        in_memory_db.record_completion(hid, ts1)
        in_memory_db.record_completion(hid, ts2)
        completions = in_memory_db.get_completions_for_habit(hid)
        assert ts1 in completions
        assert ts2 in completions

    def test_seed_predefined_habits(self, in_memory_db):
        uid = in_memory_db.get_or_create_user("seed_user")
        ids = in_memory_db.seed_predefined_habits(uid)
        assert len(ids) == 5
        habits = in_memory_db.get_habits_for_user(uid)
        names = [h["name"] for h in habits]
        assert "Exercise" in names
        assert "Grocery Run" in names

    def test_seed_idempotent(self, in_memory_db):
        uid = in_memory_db.get_or_create_user("idempotent_user")
        ids1 = in_memory_db.seed_predefined_habits(uid)
        ids2 = in_memory_db.seed_predefined_habits(uid)
        assert ids1 == ids2
        assert len(in_memory_db.get_habits_for_user(uid)) == 5

    def test_cascade_delete_removes_completions(self, in_memory_db):
        uid = in_memory_db.add_user("cascade_user")
        hid = in_memory_db.add_habit(uid, "Run", "daily")
        in_memory_db.record_completion(hid, "2024-03-15T08:00:00")
        in_memory_db.delete_habit(hid)
        assert in_memory_db.get_completions_for_habit(hid) == []


# ------------------------------------------------------------------
# Counter utility tests
# ------------------------------------------------------------------

class TestCounter:
    def test_period_key_daily(self):
        assert period_key("2024-03-15T08:00:00", "daily") == "2024-03-15"

    def test_period_key_weekly(self):
        # March 15 2024 is in ISO week 11
        assert period_key("2024-03-15T08:00:00", "weekly") == "2024-W11"

    def test_period_key_invalid(self):
        with pytest.raises(ValueError):
            period_key("2024-03-15T08:00:00", "monthly")

    def test_next_period_daily(self):
        assert next_period("2024-03-15", "daily") == "2024-03-16"

    def test_next_period_daily_month_boundary(self):
        assert next_period("2024-03-31", "daily") == "2024-04-01"

    def test_next_period_weekly(self):
        assert next_period("2024-W11", "weekly") == "2024-W12"

    def test_previous_period_daily(self):
        assert previous_period("2024-03-15", "daily") == "2024-03-14"

    def test_are_consecutive_daily_true(self):
        assert are_consecutive("2024-03-15", "2024-03-16", "daily") is True

    def test_are_consecutive_daily_false(self):
        assert are_consecutive("2024-03-15", "2024-03-17", "daily") is False

    def test_are_consecutive_weekly_true(self):
        assert are_consecutive("2024-W11", "2024-W12", "weekly") is True

    def test_get_unique_period_keys_deduplicates(self):
        timestamps = [
            "2024-03-15T08:00:00",
            "2024-03-15T20:00:00",  # same day
            "2024-03-16T08:00:00",
        ]
        keys = get_unique_period_keys(timestamps, "daily")
        assert keys == ["2024-03-15", "2024-03-16"]

    def test_compute_longest_streak_perfect(self):
        base = datetime(2024, 3, 1)
        timestamps = [(base + timedelta(days=i)).isoformat() for i in range(10)]
        assert compute_longest_streak(timestamps, "daily") == 10

    def test_compute_longest_streak_with_gap(self):
        base = datetime(2024, 3, 1)
        # Days 0-4, gap, days 7-13 (7 days = longer streak)
        timestamps = (
            [(base + timedelta(days=i)).isoformat() for i in range(5)]
            + [(base + timedelta(days=i)).isoformat() for i in range(7, 14)]
        )
        assert compute_longest_streak(timestamps, "daily") == 7

    def test_compute_longest_streak_empty(self):
        assert compute_longest_streak([], "daily") == 0

    def test_compute_longest_streak_weekly(self):
        base = datetime(2024, 1, 7)  # ISO week 1
        timestamps = [(base + timedelta(weeks=i)).isoformat() for i in range(4)]
        assert compute_longest_streak(timestamps, "weekly") == 4

    def test_compute_current_streak_active(self):
        # Build a streak ending today
        today = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        timestamps = [(today - timedelta(days=i)).isoformat() for i in range(5)]
        assert compute_current_streak(timestamps, "daily") == 5

    def test_compute_current_streak_broken(self):
        # Streak that ended 2 days ago
        day = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        timestamps = [(day - timedelta(days=i + 2)).isoformat() for i in range(5)]
        assert compute_current_streak(timestamps, "daily") == 0

    def test_count_total_periods_daily(self):
        created = (datetime.now() - timedelta(days=6)).isoformat()
        assert count_total_periods(created, "daily") == 7

    def test_compute_completion_rate_perfect(self):
        created = (datetime.now() - timedelta(days=6)).isoformat()
        timestamps = [
            (datetime.now() - timedelta(days=i)).isoformat() for i in range(7)
        ]
        rate = compute_completion_rate(timestamps, created, "daily")
        assert rate == 100.0

    def test_compute_completion_rate_partial(self):
        created = (datetime.now() - timedelta(days=9)).isoformat()
        timestamps = [
            (datetime.now() - timedelta(days=i)).isoformat() for i in range(5)
        ]
        rate = compute_completion_rate(timestamps, created, "daily")
        assert 0.0 < rate < 100.0

    def test_count_breaks(self):
        created = (datetime.now() - timedelta(days=6)).isoformat()
        # Miss 2 days out of 7
        timestamps = [
            (datetime.now() - timedelta(days=i)).isoformat() for i in range(5)
        ]
        breaks = count_breaks(timestamps, created, "daily")
        assert breaks == 2

    def test_get_all_streaks(self):
        base = datetime(2024, 3, 1)
        # Streak of 3, gap, streak of 2
        timestamps = (
            [(base + timedelta(days=i)).isoformat() for i in range(3)]
            + [(base + timedelta(days=i)).isoformat() for i in range(5, 7)]
        )
        streaks = get_all_streaks(timestamps, "daily")
        lengths = [s[2] for s in streaks]
        assert 3 in lengths
        assert 2 in lengths


# ------------------------------------------------------------------
# HabitAnalytics tests
# ------------------------------------------------------------------

class TestHabitAnalytics:
    def _setup(self, db):
        uid = db.get_or_create_user("analytics_user")
        db.seed_predefined_habits(uid)
        return uid, HabitAnalytics(db)

    def test_get_all_habits_returns_five(self, in_memory_db):
        uid, ana = self._setup(in_memory_db)
        habits = ana.get_all_habits(uid)
        assert len(habits) == 5

    def test_get_all_habits_have_completions_key(self, in_memory_db):
        uid, ana = self._setup(in_memory_db)
        habits = ana.get_all_habits(uid)
        assert all("completions" in h for h in habits)

    def test_get_habits_by_periodicity_daily(self, in_memory_db):
        uid, ana = self._setup(in_memory_db)
        daily = ana.get_habits_by_periodicity(uid, "daily")
        assert all(h["periodicity"] == "daily" for h in daily)
        assert len(daily) == 3  # Exercise, Read, Meditate

    def test_get_habits_by_periodicity_weekly(self, in_memory_db):
        uid, ana = self._setup(in_memory_db)
        weekly = ana.get_habits_by_periodicity(uid, "weekly")
        assert all(h["periodicity"] == "weekly" for h in weekly)
        assert len(weekly) == 2  # Grocery Run, Deep Clean

    def test_get_longest_streak_all_habits_returns_dict(self, in_memory_db):
        uid, ana = self._setup(in_memory_db)
        result = ana.get_longest_streak_all_habits(uid)
        assert "habit" in result
        assert "streak" in result
        assert result["streak"] > 0

    def test_get_longest_streak_all_habits_no_habits(self, in_memory_db):
        uid = in_memory_db.get_or_create_user("empty_user")
        ana = HabitAnalytics(in_memory_db)
        result = ana.get_longest_streak_all_habits(uid)
        assert result == {"habit": None, "streak": 0}

    def test_get_longest_streak_for_habit(self, in_memory_db):
        uid = in_memory_db.get_or_create_user("streak_user")
        hid = in_memory_db.add_habit(uid, "Run", "daily",
                                     created_at=(datetime.now() - timedelta(days=10)).isoformat())
        base = datetime.now() - timedelta(days=9)
        for i in range(7):
            in_memory_db.record_completion(hid, (base + timedelta(days=i)).isoformat())
        ana = HabitAnalytics(in_memory_db)
        streak = ana.get_longest_streak_for_habit(hid)
        assert streak == 7

    def test_get_longest_streak_nonexistent_habit(self, in_memory_db):
        ana = HabitAnalytics(in_memory_db)
        assert ana.get_longest_streak_for_habit(9999) == 0

    def test_get_completion_rate(self, in_memory_db):
        uid = in_memory_db.get_or_create_user("rate_user")
        created = (datetime.now() - timedelta(days=9)).isoformat()
        hid = in_memory_db.add_habit(uid, "Yoga", "daily", created_at=created)
        for i in range(5):
            in_memory_db.record_completion(
                hid, (datetime.now() - timedelta(days=i)).isoformat()
            )
        ana = HabitAnalytics(in_memory_db)
        rate = ana.get_completion_rate(hid)
        assert 0.0 < rate <= 100.0

    def test_get_struggled_habits(self, in_memory_db):
        uid, ana = self._setup(in_memory_db)
        struggled = ana.get_struggled_habits(uid, min_breaks=1)
        assert all("breaks" in h for h in struggled)
        assert all(h["breaks"] >= 1 for h in struggled)