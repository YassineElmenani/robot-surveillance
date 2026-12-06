
import sqlite3
from datetime import datetime, timezone

from pathlib import Path


# Locate the dashboard directory
BASE_DIR = Path(__file__).resolve().parent

# Database location
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = INSTANCE_DIR / "robot_surveillance.db"


def init_db():

    # Create the instance folder if it doesn't exist
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    # Connect to the SQLite database
    connection = sqlite3.connect(DB_PATH)

    try:
        # Create the database tables
        connection.executescript("""

            CREATE TABLE IF NOT EXISTS robot_status (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state TEXT NOT NULL
                    CHECK (state IN ('MOVING', 'STOPPED')),
                updated_at TEXT NOT NULL
            );


            CREATE TABLE IF NOT EXISTS detection_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                confidence REAL NOT NULL
                    CHECK (confidence >= 0 AND confidence <= 1),
                detected_at TEXT NOT NULL,
                snapshot_path TEXT
            );

        """)

        connection.commit()

    finally:
        connection.close()


def update_robot_status(state):

    # Generate the current timestamp
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    connection = sqlite3.connect(DB_PATH)

    try:
        connection.execute("""
            INSERT INTO robot_status (id, state, updated_at)
            VALUES (1, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                state = excluded.state,
                updated_at = excluded.updated_at
        """, (state, timestamp))

        connection.commit()

    finally:
        connection.close()


def get_robot_status():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        row = connection.execute("""
            SELECT state, updated_at
            FROM robot_status
            WHERE id = 1
        """).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()

def add_detection_event(confidence, snapshot_path):

    timestamp = datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )

    connection = sqlite3.connect(DB_PATH)

    try:
        cursor = connection.execute("""
            INSERT INTO detection_events (
                confidence,
                detected_at,
                snapshot_path
            )
            VALUES (?, ?, ?)
        """, (confidence, timestamp, snapshot_path))

        connection.commit()

        # Return the ID generated for this event
        return cursor.lastrowid

    finally:
        connection.close()


def get_detection_events():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute("""
            SELECT event_id, confidence, detected_at, snapshot_path
            FROM detection_events
            ORDER BY event_id DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()

if __name__ == "__main__":
    init_db()
    print(f"Database created successfully: {DB_PATH}")
