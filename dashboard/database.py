import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path


# Locate the dashboard directory
BASE_DIR = Path(__file__).resolve().parent

# Database location
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = INSTANCE_DIR / "robot_surveillance.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    connection = get_connection()

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS robot_status (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state TEXT NOT NULL
                    CHECK (state IN ('MOVING', 'STOPPED')),
                updated_at TEXT NOT NULL,
                device_id TEXT,
                pi_timestamp TEXT
            );

            CREATE TABLE IF NOT EXISTS detection_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                confidence REAL NOT NULL
                    CHECK (confidence >= 0 AND confidence <= 1),
                detected_at TEXT NOT NULL,
                snapshot_path TEXT,
                source_event_id TEXT,
                device_id TEXT,
                event_type TEXT,
                pi_timestamp TEXT,
                received_at TEXT,
                snapshot_filename TEXT,
                detections_json TEXT
            );
        """)

        # Migrate existing detection_events table without deleting old records.
        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(detection_events)"
            ).fetchall()
        }

        new_columns = {
            "source_event_id": "TEXT",
            "device_id": "TEXT",
            "event_type": "TEXT",
            "pi_timestamp": "TEXT",
            "received_at": "TEXT",
            "snapshot_filename": "TEXT",
            "detections_json": "TEXT"
        }

        for column_name, column_type in new_columns.items():
            if column_name not in existing_columns:
                connection.execute(
                    f"ALTER TABLE detection_events "
                    f"ADD COLUMN {column_name} {column_type}"
                )

        # Migrate existing robot_status table.
        robot_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(robot_status)"
            ).fetchall()
        }

        robot_new_columns = {
            "device_id": "TEXT",
            "pi_timestamp": "TEXT"
        }

        for column_name, column_type in robot_new_columns.items():
            if column_name not in robot_columns:
                connection.execute(
                    f"ALTER TABLE robot_status "
                    f"ADD COLUMN {column_name} {column_type}"
                )

        # Prevent duplicate events from the Raspberry Pi.
        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_detection_source_event_id
            ON detection_events(source_event_id)
        """)

        # Preserve old timestamps as reception timestamps.
        connection.execute("""
            UPDATE detection_events
            SET received_at = detected_at
            WHERE received_at IS NULL
        """)

        # Create a default MOVING state only when no status exists yet.
        # Existing status records are deliberately preserved.
        initial_time = datetime.now(timezone.utc).isoformat(timespec="seconds")
        connection.execute("""
            INSERT OR IGNORE INTO robot_status (
                id, state, updated_at, device_id, pi_timestamp
            )
            VALUES (1, 'MOVING', ?, 'manual-dashboard', ?)
        """, (initial_time, initial_time))

        connection.commit()

    finally:
        connection.close()


def update_robot_status(state, device_id, pi_timestamp):
    # Server reception time
    received_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO robot_status (
                id,
                state,
                updated_at,
                device_id,
                pi_timestamp
            )
            VALUES (1, ?, ?, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                state = excluded.state,
                updated_at = excluded.updated_at,
                device_id = excluded.device_id,
                pi_timestamp = excluded.pi_timestamp
        """, (
            state,
            received_at,
            device_id,
            pi_timestamp
        ))
        connection.commit()

    finally:
        connection.close()


def get_robot_status():
    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT
                state,
                updated_at,
                device_id,
                pi_timestamp
            FROM robot_status
            WHERE id = 1
        """).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def add_detection_event(event, snapshot_path):
    # Server reception time is our reference time.
    received_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    detections_json = json.dumps(event["detections"])
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT OR IGNORE INTO detection_events (
                confidence,
                detected_at,
                snapshot_path,
                source_event_id,
                device_id,
                event_type,
                pi_timestamp,
                received_at,
                snapshot_filename,
                detections_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            float(event["score"]),
            received_at,
            snapshot_path,
            event["event_id"],
            event["device_id"],
            event["event_type"],
            event["timestamp"],
            received_at,
            event["snapshot_filename"],
            detections_json
        ))

        inserted = cursor.rowcount == 1

        if inserted:
            database_event_id = cursor.lastrowid
        else:
            # The same Raspberry Pi event was already received.
            existing = connection.execute("""
                SELECT event_id
                FROM detection_events
                WHERE source_event_id = ?
            """, (event["event_id"],)).fetchone()

            if existing is None:
                raise RuntimeError("Detection event could not be inserted")

            database_event_id = existing["event_id"]

        connection.commit()
        return database_event_id, inserted

    finally:
        connection.close()


def get_detection_events():
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                event_id,
                confidence,
                detected_at,
                snapshot_path,
                source_event_id,
                device_id,
                event_type,
                pi_timestamp,
                received_at,
                snapshot_filename,
                detections_json
            FROM detection_events
            ORDER BY event_id DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialized successfully: {DB_PATH}")
