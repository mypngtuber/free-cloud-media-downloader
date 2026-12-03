"""Small SQLite job store. No ORM, no external database."""
import sqlite3
import threading
from typing import Any

from .. import config

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    requested_quality TEXT NOT NULL,
    actual_quality TEXT,
    ext TEXT,
    filesize INTEGER,
    status TEXT NOT NULL,
    error_code TEXT,
    error_message TEXT,
    file_path TEXT,
    thumbnail TEXT,
    duration REAL,
    progress REAL,
    speed REAL,
    eta INTEGER,
    downloaded_bytes INTEGER,
    total_bytes INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    expires_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at DESC);
"""


def connect() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(config.DB_PATH, check_same_thread=False, timeout=30)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.execute("PRAGMA synchronous=NORMAL")
            _conn.executescript(SCHEMA)
            _conn.commit()
        return _conn


def execute(sql: str, params: tuple = ()) -> None:
    with _lock:
        conn = connect()
        conn.execute(sql, params)
        conn.commit()


def fetch_one(sql: str, params: tuple = ()) -> dict[str, Any] | None:
    with _lock:
        row = connect().execute(sql, params).fetchone()
        return dict(row) if row else None


def fetch_all(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    with _lock:
        rows = connect().execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def reset_for_tests() -> None:
    """Close the cached connection (tests only)."""
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
            _conn = None
