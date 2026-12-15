"""SQLite storage: migrations and the rules the schema enforces."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from miyagi import store


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Db path."""
    return tmp_path / "miyagi.db"


@pytest.fixture
def conn(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Conn."""
    connection = store.connect(db_path)
    connection.execute(
        "INSERT INTO kata (id, address, title, first_seen_at) VALUES ('k1', 'a/b', 'B', 't')"
    )
    connection.execute(
        "INSERT INTO kata (id, address, title, first_seen_at) VALUES ('k2', 'a/c', 'C', 't')"
    )
    yield connection
    connection.close()


def _run(conn: sqlite3.Connection, kata_id: str) -> int:
    cursor = conn.execute(
        "INSERT INTO run (kata_id, started_at, step_count) VALUES (?, 't', 1)", (kata_id,)
    )
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def _attempt(conn: sqlite3.Connection, run_id: int, state: str) -> None:
    conn.execute(
        "INSERT INTO attempt (run_id, step_index, step_slug, state) VALUES (?, 1, 's', ?)",
        (run_id, state),
    )


def test_fresh_database_migrates_to_the_latest_version(conn: sqlite3.Connection) -> None:
    """A fresh database migrates to the latest version."""
    assert conn.execute("PRAGMA user_version").fetchone()[0] == len(store.MIGRATIONS)
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"kata", "run", "attempt", "segment"} <= tables


def test_reopening_is_a_no_op(db_path: Path) -> None:
    """Reopening is a no op."""
    store.connect(db_path).close()

    with closing(store.connect(db_path)) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == len(store.MIGRATIONS)


def test_a_second_active_attempt_is_refused(conn: sqlite3.Connection) -> None:
    """A second active attempt is refused."""
    _attempt(conn, _run(conn, "k1"), "active")

    with pytest.raises(sqlite3.IntegrityError):
        _attempt(conn, _run(conn, "k2"), "active")


def test_parked_attempts_may_be_many(conn: sqlite3.Connection) -> None:
    """Parked attempts may be many."""
    _attempt(conn, _run(conn, "k1"), "parked")
    _attempt(conn, _run(conn, "k2"), "parked")


def test_a_second_unfinished_run_per_kata_is_refused(conn: sqlite3.Connection) -> None:
    """A second unfinished run per kata is refused."""
    _run(conn, "k1")

    with pytest.raises(sqlite3.IntegrityError):
        _run(conn, "k1")


def test_finished_runs_may_be_many(conn: sqlite3.Connection) -> None:
    """Finished runs may be many."""
    conn.execute(
        "INSERT INTO run (kata_id, started_at, finished_at, step_count) VALUES ('k1', 't', 't', 1)"
    )
    _run(conn, "k1")


def test_deleting_a_run_deletes_its_attempts(conn: sqlite3.Connection) -> None:
    """Deleting a run deletes its attempts."""
    run_id = _run(conn, "k1")
    _attempt(conn, run_id, "parked")
    conn.execute("DELETE FROM run WHERE id = ?", (run_id,))

    assert conn.execute("SELECT count(*) FROM attempt").fetchone()[0] == 0


def test_sync_katas_records_present_and_marks_deleted(conn: sqlite3.Connection) -> None:
    """Sync katas records present and marks deleted."""
    store.sync_katas(conn, katas=[("k1", "x/b", "New B")], now="now")
    store.mark_deleted(conn, kata_id="k2", now="later")

    rows = {r["id"]: r for r in conn.execute("SELECT * FROM kata")}
    assert rows["k1"]["address"] == "x/b"
    assert rows["k1"]["title"] == "New B"
    assert rows["k1"]["first_seen_at"] == "t"
    assert rows["k2"]["deleted_at"] == "later"


def test_sync_katas_adds_new_and_revives_deleted(conn: sqlite3.Connection) -> None:
    """Sync katas adds new and revives deleted."""
    store.mark_deleted(conn, kata_id="k1", now="later")
    store.sync_katas(conn, katas=[("k1", "a/b", "B"), ("k3", "a/d", "D")], now="now")

    rows = {r["id"]: r for r in conn.execute("SELECT * FROM kata")}
    assert rows["k1"]["deleted_at"] is None
    assert rows["k3"]["first_seen_at"] == "now"


def test_attempts_from_before_prompts_read_as_prompt_one_of_one(db_path: Path) -> None:
    """An attempt made under the first migration has reached its only prompt."""
    old = sqlite3.connect(db_path)
    old.executescript(f"BEGIN; {store.MIGRATIONS[0]}; PRAGMA user_version = 1; COMMIT;")
    old.execute("INSERT INTO kata VALUES ('k1', 'python/a', 'A', '2026-12-01T12:00:00Z', NULL)")
    old.execute(
        "INSERT INTO run (kata_id, started_at, step_count) VALUES ('k1', '2026-12-01T12:00:00Z', 1)"
    )
    old.execute(
        "INSERT INTO attempt (run_id, step_index, step_slug, state) VALUES (1, 1, 'start', 'parked')"
    )
    old.commit()
    old.close()

    conn = store.connect(db_path)

    row = conn.execute("SELECT prompt_index, prompt_count FROM attempt").fetchone()
    assert tuple(row) == (1, 1)
