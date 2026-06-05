from functools import reduce
import typing
from db import DatabaseManager
import counter


class HabitAnalytics:
    """Analytics for habit data using functional programming."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def get_all_habits(self, user_id: int) -> typing.List[typing.Dict[str, typing.Any]]:
        """Return all habits with completions attached."""
        return list(map(self._attach_completions, self.db.get_habits_for_user(user_id)))

    def get_habits_by_periodicity(self, user_id: int, periodicity: str) -> typing.List[typing.Dict[str, typing.Any]]:
        """Return habits filtered by periodicity."""
        return list(filter(lambda h: h["periodicity"] == periodicity, self.get_all_habits(user_id)))

    def get_longest_streak_all_habits(self, user_id: int) -> typing.Dict[str, typing.Any]:
        """Return the habit with the longest streak across all habits."""
        habits = self.get_all_habits(user_id)
        if not habits:
            return {"habit": None, "streak": 0}
        streaks = list(map(lambda h: {"habit": h, "streak": counter.compute_longest_streak(
            h["completions"], h["periodicity"])}, habits))
        return reduce(lambda best, c: c if c["streak"] > best["streak"] else best, streaks)

    def get_longest_streak_for_habit(self, habit_id: int) -> int:
        """Return the longest streak for a specific habit."""
        habit = self.db.get_habit_by_id(habit_id)
        if not habit:
            return 0
        habit = self._attach_completions(habit)
        return counter.compute_longest_streak(habit["completions"], habit["periodicity"])

    def get_current_streak_for_habit(self, habit_id: int) -> int:
        """Return the current ongoing streak for a specific habit."""
        habit = self.db.get_habit_by_id(habit_id)
        if not habit:
            return 0
        habit = self._attach_completions(habit)
        return counter.compute_current_streak(habit["completions"], habit["periodicity"])

    def get_struggled_habits(self, user_id: int, min_breaks: int = 2) -> typing.List[typing.Dict[str, typing.Any]]:
        """Return habits with the most missed periods."""
        habits = self.get_all_habits(user_id)
        with_breaks = list(map(lambda h: {**h, "breaks": counter.count_breaks(
            h["completions"], h["created_at"], h["periodicity"])}, habits))
        return sorted(filter(lambda h: h["breaks"] >= min_breaks, with_breaks),
                      key=lambda h: h["breaks"], reverse=True)

    def get_completion_rate(self, habit_id: int) -> float:
        """Return completion rate as a percentage."""
        habit = self.db.get_habit_by_id(habit_id)
        if not habit:
            return 0.0
        habit = self._attach_completions(habit)
        return counter.compute_completion_rate(
            habit["completions"], habit["created_at"], habit["periodicity"])

    def get_streak_history(self, habit_id: int) -> list:
        """Return all streaks as (start, end, length) tuples."""
        habit = self.db.get_habit_by_id(habit_id)
        if not habit:
            return []
        habit = self._attach_completions(habit)
        return counter.get_all_streaks(habit["completions"], habit["periodicity"])

    def _attach_completions(self, habit: typing.Dict[str, typing.Any]) -> typing.Dict[str, typing.Any]:
        """Attach completion timestamps to a habit dict."""
        return {**habit, "completions": self.db.get_completions_for_habit(habit["id"])}