from __future__ import annotations

import sqlite3
from pathlib import Path

from backend.config import DATABASE_PATH
from backend.models import SessionMetadata


SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    name TEXT,
    interface_id TEXT,
    interface_name TEXT,
    capture_filter TEXT,
    start_time TEXT,
    stop_time TEXT,
    duration_seconds REAL,
    total_packets INTEGER,
    total_bytes INTEGER,
    pcapng_path TEXT,
    csv_path TEXT,
    pdf_path TEXT,
    summary_path TEXT
);
"""


def init_db() -> None:
    with _connect() as connection:
        connection.execute(SCHEMA)
        connection.commit()


def save_session(metadata: SessionMetadata) -> None:
    with _connect() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO sessions (
                id, name, interface_id, interface_name, capture_filter,
                start_time, stop_time, duration_seconds, total_packets,
                total_bytes, pcapng_path, csv_path, pdf_path, summary_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                metadata.id,
                metadata.name,
                metadata.interface_id,
                metadata.interface_name,
                metadata.capture_filter,
                metadata.start_time.isoformat(),
                metadata.stop_time.isoformat() if metadata.stop_time else None,
                metadata.duration_seconds,
                metadata.total_packets,
                metadata.total_bytes,
                metadata.pcapng_path,
                metadata.csv_path,
                metadata.pdf_path,
                metadata.summary_path,
            ),
        )
        connection.commit()


def list_sessions() -> list[dict[str, object]]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM sessions ORDER BY start_time DESC"
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_session(session_id: str) -> dict[str, object] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT * FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
    return _row_to_dict(row) if row else None


def delete_session(session_id: str) -> dict[str, object] | None:
    existing = get_session(session_id)
    if not existing:
        return None

    with _connect() as connection:
        connection.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        connection.commit()
    return existing


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _row_to_dict(row: sqlite3.Row) -> dict[str, object]:
    item = dict(row)
    item["saved"] = True
    return item
