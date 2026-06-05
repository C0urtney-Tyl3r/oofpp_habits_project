import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any


class DatabaseManager:
    def __init__(self, db_path: str = 'habits.db'):
        self.db_path = db_path
        self._conn = None
        self._init_db()

    def get_connection(self):
        if self.db_path == ':memory:':
            if self._conn is None:
                self._conn = sqlite3.connect(':memory:')
                self._conn.row_factory = sqlite3.Row
                self._conn.execute('PRAGMA foreign_keys = ON')
            return self._conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        return conn

    def _init_db(self):
        conn = self.get_connection()
        conn.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            periodicity TEXT NOT NULL CHECK(periodicity IN ('daily','weekly')),
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
            completed_at TEXT NOT NULL)''')
        conn.commit()

    def add_user(self, username):
        conn = self.get_connection()
        cursor = conn.execute('INSERT INTO users (username) VALUES (?)', (username,))
        conn.commit()
        return cursor.lastrowid

    def get_or_create_user(self, username):
        try:
            return self.add_user(username)
        except sqlite3.IntegrityError:
            conn = self.get_connection()
            row = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
            if row:
                return row['id']
            raise RuntimeError(f'Could not find or create user: {username}')

    def get_user_by_username(self, username):
        conn = self.get_connection()
        row = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        return dict(row) if row else None

    def add_habit(self, user_id, name, periodicity, description='', created_at=None):
        ts = created_at or datetime.now().isoformat()
        conn = self.get_connection()
        cursor = conn.execute(
            'INSERT INTO habits (user_id, name, periodicity, description, created_at) VALUES (?, ?, ?, ?, ?)',
            (user_id, name.strip(), periodicity, description.strip(), ts))
        conn.commit()
        return cursor.lastrowid

    def get_habits_for_user(self, user_id):
        conn = self.get_connection()
        rows = conn.execute('SELECT * FROM habits WHERE user_id = ? ORDER BY created_at', (user_id,)).fetchall()
        return [dict(r) for r in rows]

    def get_habit_by_id(self, habit_id):
        conn = self.get_connection()
        row = conn.execute('SELECT * FROM habits WHERE id = ?', (habit_id,)).fetchone()
        return dict(row) if row else None

    def delete_habit(self, habit_id):
        conn = self.get_connection()
        cursor = conn.execute('DELETE FROM habits WHERE id = ?', (habit_id,))
        conn.commit()
        return cursor.rowcount > 0

    def record_completion(self, habit_id, timestamp=None):
        ts = timestamp or datetime.now().isoformat()
        conn = self.get_connection()
        cursor = conn.execute(
            'INSERT INTO completions (habit_id, completed_at) VALUES (?, ?)', (habit_id, ts))
        conn.commit()
        return cursor.lastrowid

    def get_completions_for_habit(self, habit_id):
        conn = self.get_connection()
        rows = conn.execute(
            'SELECT completed_at FROM completions WHERE habit_id = ? ORDER BY completed_at',
            (habit_id,)).fetchall()
        return [r['completed_at'] for r in rows]

    def get_all_completions_for_user(self, user_id):
        conn = self.get_connection()
        rows = conn.execute(
            'SELECT c.habit_id, h.name AS habit_name, c.completed_at FROM completions c JOIN habits h ON h.id = c.habit_id WHERE h.user_id = ? ORDER BY c.completed_at',
            (user_id,)).fetchall()
        return [dict(r) for r in rows]

    def seed_predefined_habits(self, user_id):
        predefined = [
            {'name': 'Exercise',    'periodicity': 'daily',  'description': '30 minutes of cardio'},
            {'name': 'Read',        'periodicity': 'daily',  'description': 'Read 20 pages'},
            {'name': 'Meditate',    'periodicity': 'daily',  'description': '10 minutes meditation'},
            {'name': 'Grocery Run', 'periodicity': 'weekly', 'description': 'Buy fresh groceries'},
            {'name': 'Deep Clean',  'periodicity': 'weekly', 'description': 'Clean the apartment'},
        ]
        start = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0) - timedelta(weeks=4)
        existing = {h['name'] for h in self.get_habits_for_user(user_id)}
        habit_ids = []
        for h in predefined:
            if h['name'] in existing:
                conn = self.get_connection()
                row = conn.execute('SELECT id FROM habits WHERE user_id=? AND name=?',
                                   (user_id, h['name'])).fetchone()
                habit_ids.append(row['id'])
                continue
            habit_id = self.add_habit(user_id, h['name'], h['periodicity'],
                                      h['description'], start.isoformat())
            habit_ids.append(habit_id)
            if h['periodicity'] == 'daily':
                missed = {3, 7, 14, 20}
                for i in range(28):
                    if i not in missed:
                        self.record_completion(habit_id, (start + timedelta(days=i)).isoformat())
            else:
                for w in range(4):
                    self.record_completion(habit_id, (start + timedelta(weeks=w, days=2)).isoformat())
        return habit_ids
