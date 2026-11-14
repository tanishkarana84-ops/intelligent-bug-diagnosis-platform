
import sqlite3
from pathlib import Path
from datetime import datetime

# Find the main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database location
DB_PATH = BASE_DIR / "database" / "bugs.db"


# Create database and table
def init_db():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bugs (
            bug_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            file_name TEXT,
            created_at TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# Save a submitted bug
def save_bug(title, description, file_name=None):

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO bugs (title, description, file_name, created_at)
        VALUES (?, ?, ?, ?)
    """, (title, description, file_name, created_at))

    bug_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return bug_id


# Retrieve all saved bugs
def get_all_bugs():

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT bug_id, title, description, file_name, created_at
        FROM bugs
        ORDER BY bug_id DESC
    """)

    bugs = cursor.fetchall()

    connection.close()

    return bugs
