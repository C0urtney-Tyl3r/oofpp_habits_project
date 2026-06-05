import sqlite3

from datetime import datetime
from sqlite3.dbapi2 import Timestamp
from analyse import HabitAnalytics
from db import DatabaseManager


def run_demo():
    db = DatabaseManager("habits.db")
    analytics = HabitAnalytics(db)

    user_id = None #Initialize to avoid before assignment

    # 1. Setup User
    try:
        user_id = db.add_user("John_Doe")
    except sqlite3.IntegrityError:
        #If user already exists, fetch them
        with db.get_connection() as conn:
            result = conn.execute("SELECT id FROM users WHERE username = ?", ("John_Doe",)).fetchone()['id']
            if result:
                user_id = result['id']
            else:
                raise #or handle the error accordingly
    # Check if user_id is assigned
        if user_id is None:
            raise Exception("Failed to get user_id for John_Doe.")

    # 2. Add Habit
    habit_id = db.add_habit(
        user_id=user_id,
        name="Exercise",
        periodicity="daily",
        description="30 minutes of cardio"
    )

    # 3. Action
    db.record_completion(habit_id, Timestamp)
    print(f"Record completion for habit ID {habit_id}")

    # 4. Analytics
    habits = analytics.get_all_habits_for_user(user_id)
    for habit in habits:
        print(f"Habit: {habit['name']} | Goal: {habit['periodicity']}")

if __name__ == "__main__":
    try:
        run_demo()
    except Exception as e:
        print(f"An error occurred: {e}")
