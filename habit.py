from datetime import datetime
from typing import List, Optional


class Habit:
    """
    Represents a single trackable habit.

    Attributes:
        habit_id (int | None): Database-assigned ID, None until persisted.
        user_id (int): ID of the owning user.
        name (str): Short name of the habit.
        periodicity (str): Either 'daily' or 'weekly'.
        description (str): Optional longer description.
        created_at (str): ISO-format timestamp of creation.
        completions (List[str]): Sorted list of completion timestamps.
    """

    VALID_PERIODICITIES = ("daily", "weekly")

    def __init__(
        self,
        user_id: int,
        name: str,
        periodicity: str,
        description: str = "",
        created_at: Optional[str] = None,
        habit_id: Optional[int] = None,
    ):
        if periodicity not in self.VALID_PERIODICITIES:
            raise ValueError(
                f"Invalid periodicity '{periodicity}'. "
                f"Choose from: {self.VALID_PERIODICITIES}"
            )
        self.habit_id = habit_id
        self.user_id = user_id
        self.name = name.strip()
        self.periodicity = periodicity
        self.description = description.strip()
        self.created_at = created_at or datetime.now().isoformat()
        self.completions: List[str] = []

    def add_completion(self, timestamp: Optional[str] = None) -> str:
        """Record a completion. Defaults to now."""
        ts = timestamp or datetime.now().isoformat()
        self.completions.append(ts)
        self.completions.sort()
        return ts

    @property
    def completion_count(self) -> int:
        """Read-only count of completions."""
        return len(self.completions)

    def __repr__(self) -> str:
        return (
            f"Habit(id={self.habit_id}, name={self.name!r}, "
            f"periodicity={self.periodicity!r}, "
            f"completions={self.completion_count})"
        )

    def to_dict(self) -> dict:
        """Serialise the habit to a plain dictionary."""
        return {
            "habit_id": self.habit_id,
            "user_id": self.user_id,
            "name": self.name,
            "periodicity": self.periodicity,
            "description": self.description,
            "created_at": self.created_at,
            "completion_count": self.completion_count,
        }