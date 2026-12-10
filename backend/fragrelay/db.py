"""SQLite access and schema for FragRelay mesh burst reassembly."""

from __future__ import annotations

import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Iterable, Mapping, Sequence

DEFAULT_DB = os.environ.get("FRAGRELAY_DB", "data/fragrelay.sqlite")

_SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS operators (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        display_name TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'mesh_op',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS mesh_gateways (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        gateway_code TEXT NOT NULL UNIQUE,
        callsign TEXT NOT NULL,
        sector TEXT NOT NULL,
        air_mac TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1,
        last_heartbeat TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS protocol_versions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version_tag TEXT NOT NULL UNIQUE,
        checksum_algo TEXT NOT NULL,
        max_payload_bytes INTEGER NOT NULL,
        seq_wrap INTEGER NOT NULL DEFAULT 65536,
        registered_at TEXT NOT NULL DEFAULT (datetime('now')),
        is_promotable INTEGER NOT NULL DEFAULT 0
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS burst_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_key TEXT NOT NULL UNIQUE,
        gateway_id INTEGER NOT NULL REFERENCES mesh_gateways(id),
        message_uid TEXT NOT NULL,
        total_fragments INTEGER NOT NULL,
        version_tag TEXT NOT NULL,
        window_ms INTEGER NOT NULL DEFAULT 8000,
        opened_at TEXT NOT NULL DEFAULT (datetime('now')),
        closed_at TEXT,
        state TEXT NOT NULL DEFAULT 'open',
        FOREIGN KEY (version_tag) REFERENCES protocol_versions(version_tag)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS fragment_ingress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL REFERENCES burst_sessions(id),
        seq_no INTEGER NOT NULL,
        payload_b64 TEXT NOT NULL,
        payload_len INTEGER NOT NULL,
        checksum_hex TEXT NOT NULL,
        received_at TEXT NOT NULL DEFAULT (datetime('now')),
        source_gateway_id INTEGER NOT NULL REFERENCES mesh_gateways(id),
        duplicate_of INTEGER,
        checksum_span_start INTEGER NOT NULL DEFAULT 0,
        checksum_span_len INTEGER,
        checksum_verified INTEGER NOT NULL DEFAULT 1,
        coverage_aligned INTEGER NOT NULL DEFAULT 1,
        UNIQUE(session_id, seq_no)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS completeness_bitmaps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL UNIQUE REFERENCES burst_sessions(id),
        total_fragments INTEGER NOT NULL,
        received_mask BLOB NOT NULL,
        received_count INTEGER NOT NULL DEFAULT 0,
        claimed_complete INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS reassembly_preview (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL UNIQUE REFERENCES burst_sessions(id),
        assembled_preview TEXT,
        preview_bytes INTEGER NOT NULL DEFAULT 0,
        is_complete INTEGER NOT NULL DEFAULT 0,
        last_seq INTEGER,
        checksum_all_ok INTEGER NOT NULL DEFAULT 1,
        coverage_aligned INTEGER NOT NULL DEFAULT 1,
        invalid_fragments INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS formal_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_uid TEXT NOT NULL UNIQUE,
        session_id INTEGER NOT NULL REFERENCES burst_sessions(id),
        gateway_id INTEGER NOT NULL REFERENCES mesh_gateways(id),
        version_tag TEXT NOT NULL,
        body_text TEXT NOT NULL,
        body_bytes INTEGER NOT NULL,
        promoted_at TEXT NOT NULL DEFAULT (datetime('now')),
        checksum_hex TEXT NOT NULL,
        completeness_verified INTEGER NOT NULL DEFAULT 1
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS cold_fragments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_key TEXT NOT NULL,
        seq_no INTEGER NOT NULL,
        payload_b64 TEXT NOT NULL,
        reason TEXT NOT NULL,
        stored_at TEXT NOT NULL DEFAULT (datetime('now')),
        gateway_code TEXT NOT NULL,
        expires_at TEXT,
        is_draft INTEGER NOT NULL DEFAULT 0,
        correction_state TEXT NOT NULL DEFAULT 'none',
        corrected_at TEXT,
        linked_formal_id INTEGER
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS air_latency_board (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER REFERENCES burst_sessions(id),
        gateway_id INTEGER NOT NULL REFERENCES mesh_gateways(id),
        sample_ms REAL NOT NULL,
        threshold_ms REAL NOT NULL,
        within_budget INTEGER NOT NULL,
        sampled_at TEXT NOT NULL DEFAULT (datetime('now')),
        note TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS reassembly_journal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL REFERENCES burst_sessions(id),
        event_code TEXT NOT NULL,
        detail_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS gateway_locks (
        gateway_id INTEGER PRIMARY KEY REFERENCES mesh_gateways(id),
        holder_session_key TEXT,
        acquired_at TEXT,
        expires_at TEXT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_frag_session ON fragment_ingress(session_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_burst_gateway ON burst_sessions(gateway_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_formal_gateway ON formal_messages(gateway_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_cold_session ON cold_fragments(session_key);
    """,
)

_local = threading.local()


def db_path() -> Path:
    raw = os.environ.get("FRAGRELAY_DB", DEFAULT_DB)
    path = Path(raw)
    if not path.is_absolute():
        root = Path(__file__).resolve().parents[2]
        path = root / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path()), check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # journal_mode is a database-wide persistent setting; setting it on every
    # connection forces a lock round-trip under contention.  init_schema sets it
    # once instead (see _ensure_wal).
    # synchronous=NORMAL keeps WAL crash-safe (no corruption) while avoiding the
    # per-commit fsync serialization that would blow the reject-latency budget
    # under concurrent misaligned-fragment pressure.
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


def _ensure_wal(conn: sqlite3.Connection) -> None:
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.OperationalError:
        pass


def _migrate_schema(conn: sqlite3.Connection) -> None:
    """Add cut08 columns to databases created before checksum-span tracking."""
    upgrades = (
        ("fragment_ingress", "checksum_span_start", "INTEGER NOT NULL DEFAULT 0"),
        ("fragment_ingress", "checksum_span_len", "INTEGER"),
        ("fragment_ingress", "checksum_verified", "INTEGER NOT NULL DEFAULT 1"),
        ("fragment_ingress", "coverage_aligned", "INTEGER NOT NULL DEFAULT 1"),
        ("reassembly_preview", "checksum_all_ok", "INTEGER NOT NULL DEFAULT 1"),
        ("reassembly_preview", "coverage_aligned", "INTEGER NOT NULL DEFAULT 1"),
        ("reassembly_preview", "invalid_fragments", "INTEGER NOT NULL DEFAULT 0"),
        ("cold_fragments", "is_draft", "INTEGER NOT NULL DEFAULT 0"),
        ("cold_fragments", "correction_state", "TEXT NOT NULL DEFAULT 'none'"),
        ("cold_fragments", "corrected_at", "TEXT"),
        ("cold_fragments", "linked_formal_id", "INTEGER"),
    )
    for table, column, decl in upgrades:
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        if column in existing:
            continue
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")


def init_schema(conn: sqlite3.Connection | None = None) -> None:
    owns = conn is None
    if owns:
        conn = connect()
    try:
        for stmt in _SCHEMA_STATEMENTS:
            conn.executescript(stmt)
        _migrate_schema(conn)
        if owns:
            _ensure_wal(conn)
            conn.commit()
    finally:
        if owns:
            conn.close()


@contextmanager
def transaction() -> Generator[sqlite3.Connection, None, None]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def immediate_transaction() -> Generator[sqlite3.Connection, None, None]:
    """Write-serialized transaction: BEGIN IMMEDIATE prevents double-promotion races."""
    conn = connect()
    conn.isolation_level = None
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_one(conn: sqlite3.Connection, sql: str, params: Sequence[Any] = ()) -> sqlite3.Row | None:
    cur = conn.execute(sql, params)
    return cur.fetchone()


def fetch_all(conn: sqlite3.Connection, sql: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
    cur = conn.execute(sql, params)
    return list(cur.fetchall())


def execute(conn: sqlite3.Connection, sql: str, params: Sequence[Any] = ()) -> int:
    cur = conn.execute(sql, params)
    return int(cur.lastrowid or 0)


def executemany(conn: sqlite3.Connection, sql: str, rows: Iterable[Sequence[Any]]) -> None:
    conn.executemany(sql, rows)


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def rows_to_dicts(rows: Sequence[sqlite3.Row]) -> list[dict[str, Any]]:
    return [row_to_dict(r) or {} for r in rows]


def journal_event(conn: sqlite3.Connection, session_id: int, event_code: str, detail: Mapping[str, Any]) -> None:
    import json

    execute(
        conn,
        "INSERT INTO reassembly_journal(session_id, event_code, detail_json) VALUES (?,?,?)",
        (session_id, event_code, json.dumps(detail, ensure_ascii=False)),
    )


def reset_database_for_tests() -> None:
    path = db_path()
    if path.exists():
        path.unlink()
    init_schema()