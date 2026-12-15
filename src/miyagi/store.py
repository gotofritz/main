"""SQLite storage: the connection, append-only migrations, and the kata table.

`PRAGMA user_version` is the number of migrations applied. Never edit an
entry in MIGRATIONS; add one.
"""

import sqlite3
from collections.abc import Iterable
from pathlib import Path

MIGRATIONS: list[str] = [
    """
    CREATE TABLE kata (
        id TEXT PRIMARY KEY,
        address TEXT NOT NULL,
        title TEXT NOT NULL,
        first_seen_at TEXT NOT NULL,
        deleted_at TEXT
    );
    CREATE TABLE run (
        id INTEGER PRIMARY KEY,
        kata_id TEXT NOT NULL REFERENCES kata(id),
        started_at TEXT NOT NULL,
        finished_at TEXT,
        step_count INTEGER NOT NULL,
        manual INTEGER NOT NULL DEFAULT 0
    );
    CREATE UNIQUE INDEX run_one_unfinished_per_kata ON run(kata_id)
        WHERE finished_at IS NULL;
    CREATE TABLE attempt (
        id INTEGER PRIMARY KEY,
        run_id INTEGER NOT NULL REFERENCES run(id) ON DELETE CASCADE,
        step_index INTEGER NOT NULL,
        step_slug TEXT NOT NULL,
        state TEXT NOT NULL CHECK (state IN ('active', 'parked', 'done')),
        timebox_s INTEGER,
        sitting_started_at TEXT,
        duration_s INTEGER,
        finished_at TEXT,
        outcome TEXT CHECK (outcome IN ('easy', 'normal', 'hard', 'wrong')),
        reported_by TEXT CHECK (reported_by IN ('user')),
        revealed INTEGER NOT NULL DEFAULT 0,
        note TEXT NOT NULL DEFAULT ''
    );
    CREATE UNIQUE INDEX attempt_one_active ON attempt(state) WHERE state = 'active';
    CREATE UNIQUE INDEX attempt_one_open_per_run ON attempt(run_id) WHERE state <> 'done';
    CREATE TABLE segment (
        id INTEGER PRIMARY KEY,
        attempt_id INTEGER NOT NULL REFERENCES attempt(id) ON DELETE CASCADE,
        started_at TEXT NOT NULL,
        ended_at TEXT
    );
    CREATE UNIQUE INDEX segment_one_open_per_attempt ON segment(attempt_id)
        WHERE ended_at IS NULL;
    """,
    # Steps made of prompts: where an attempt is within its step.
    """
    ALTER TABLE attempt ADD COLUMN prompt_index INTEGER NOT NULL DEFAULT 1;
    ALTER TABLE attempt ADD COLUMN prompt_count INTEGER NOT NULL DEFAULT 1;
    """,
]


def connect(path: Path) -> sqlite3.Connection:
    """Open the database, migrating it to the latest version."""
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, sql in enumerate(MIGRATIONS[version:], start=version + 1):
        conn.executescript(f"BEGIN; {sql}; PRAGMA user_version = {number}; COMMIT;")
    return conn


def sync_katas(
    conn: sqlite3.Connection, *, katas: Iterable[tuple[str, str, str]], now: str
) -> None:
    """Record the katas read from the instance as (id, address, title)."""
    with conn:
        conn.executemany(
            """
            INSERT INTO kata (id, address, title, first_seen_at) VALUES (?, ?, ?, ?)
            ON CONFLICT (id) DO UPDATE
            SET address = excluded.address, title = excluded.title, deleted_at = NULL
            """,
            [(kata_id, address, title, now) for kata_id, address, title in katas],
        )


def mark_deleted(conn: sqlite3.Connection, *, kata_id: str, now: str) -> None:
    """Keep a deleted kata's history under its id and last address."""
    with conn:
        conn.execute("UPDATE kata SET deleted_at = ? WHERE id = ?", (now, kata_id))
