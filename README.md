# Habit Tracker

A command-line habit tracking application built with Python, using object-oriented and functional programming principles. Users can create, manage, and analyse daily and weekly habits, track streaks, and monitor their progress over time.

---

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the App](#running-the-app)
- [Using the App](#using-the-app)
- [Running the Tests](#running-the-tests)
- [Predefined Habits](#predefined-habits)
- [Creating a New Habit](#creating-a-new-habit)
- [Completing a Habit](#completing-a-habit)

---

## Features

- Create and delete daily or weekly habits
- Check off (complete) a habit at any point in time
- Track streaks — consecutive periods without breaking a habit
- Analytics module built with functional programming (`map`, `filter`, `reduce`)
  - List all tracked habits
  - Filter habits by periodicity (daily / weekly)
  - Find the longest streak across all habits
  - Find the longest streak for a specific habit
  - View current active streak
  - View completion rate
  - See which habits you struggle with most
- 5 predefined habits with 4 weeks of example data for testing
- Data persisted between sessions using SQLite

---

## Project Structure

```
habit_tracker/
├── main.py           # Entry point — interactive CLI
├── habit.py          # Habit class (OOP)
├── db.py             # DatabaseManager — all SQLite persistence
├── analyse.py        # HabitAnalytics — functional analytics module
├── counter.py        # Pure utility functions for streaks and periods
├── test_project.py   # Pytest test suite (53 tests)
└── README.md         # This file
```

---

## Requirements

- Python 3.7 or later
- No third-party libraries required to run the app (uses only the Python standard library)
- `pytest` is required to run the test suite

Check your Python version:

```bash
python --version
```

---

## Installation

**1. Download or clone the project files**

Place all `.py` files in the same folder, for example:

```
C:\Users\YourName\Desktop\Python Project\
```

**2. (Optional but recommended) Create a virtual environment**

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```

**3. Install pytest for running tests**

```bash
python -m pip install pytest
```

No other dependencies are needed. The app uses only Python's built-in `sqlite3`, `datetime`, and `functools` modules.

---

## Running the App

Navigate to your project folder in the terminal:

```bash
cd "C:\Users\YourName\Desktop\Python Project"
```

Then run:

```bash
python main.py
```

You will see the main menu:

```
══════════════════════════════════════════════════
  Habit Tracker  [not logged in]
──────────────────────────────────────────────────
  1. Log in / create user
  2. Load demo data (5 predefined habits)
  3. Add a habit
  4. Delete a habit
  5. Complete a habit (check off)
  6. Analytics
  0. Quit
```

---

## Using the App

### First time setup

1. Select **option 1** and enter a username to log in or create an account
2. Select **option 2** to load the 5 predefined habits with 4 weeks of example data (recommended for first use)

### Typical workflow

1. Log in (option 1)
2. Add a habit (option 3) — enter a name, choose daily or weekly, add a description
3. Complete a habit (option 5) — select the habit to check off for today
4. View analytics (option 6) — explore streaks, completion rates, and more

---

## Running the Tests

Make sure pytest is installed, then run from your project folder:

```bash
python -m pytest test_project.py -v
```

Expected output:

```
collected 53 items

test_project.py::TestHabit::test_valid_daily_habit PASSED
test_project.py::TestHabit::test_valid_weekly_habit PASSED
...
============================= 53 passed in 0.25s ==============================
```

To run a specific test class only:

```bash
python -m pytest test_project.py::TestDatabaseManager -v
python -m pytest test_project.py::TestCounter -v
python -m pytest test_project.py::TestHabitAnalytics -v
```

---

## Predefined Habits

The following 5 habits are available via **option 2 (Load demo data)**. Each comes with 4 weeks of example completion data (with a few intentional gaps to simulate realistic usage):

| Name | Periodicity | Description |
|---|---|---|
| Exercise | Daily | 30 minutes of cardio or strength training |
| Read | Daily | Read at least 20 pages of a book |
| Meditate | Daily | 10 minutes of mindfulness meditation |
| Grocery Run | Weekly | Buy fresh groceries for the week |
| Deep Clean | Weekly | Thorough apartment cleaning session |

---

## Creating a New Habit

1. Log in (option 1)
2. Select **option 3 — Add a habit**
3. Enter the habit name (e.g. `Drink water`)
4. Choose the periodicity: `daily` or `weekly`
5. Enter an optional description (press Enter to skip)

The habit is saved immediately to the database and will persist between sessions.

---

## Completing a Habit

1. Log in (option 1)
2. Select **option 5 — Complete a habit**
3. Your habits are listed with their IDs — enter the ID of the habit to check off
4. Choose whether to use the current time or enter a custom timestamp
   - Custom format: `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SS`

Each completion is stored with a timestamp. The analytics module uses these timestamps to calculate streaks and completion rates.

---

## Data Storage

Habit data is stored in a SQLite database file called `habits.db`, created automatically in your project folder on first run. This file persists all users, habits, and completions between sessions. No setup is required.
