"""Burst session lifecycle bound to mesh gateways."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Any

from backend.fragrelay import db
from backend.fragrelay.burst import bitmap


def open_or_get_session(
    conn: sqlite3.Connection,
    session_key: str,
    gateway_id: int,
    message_uid: str,
    total_fragments: int,
    version_tag: str,
    window_ms: int = 8000,
) -> sqlite3.Row:
    existing = db.fetch_one(conn, "SELECT * FROM burst_sessions WHERE session_key=?", (session_key,))
    if existing:
        if int(existing["gateway_id"]) != gateway_id:
            raise ValueError("会话已绑定其它网关")
        if int(existing["total_fragments"]) != total_fragments:
            raise ValueError("总片数与已开会话不一致")
        return existing
    sid = db.execute(
        conn,
        """
        INSERT INTO burst_sessions(session_key, gateway_id, message_uid, total_fragments, version_tag, window_ms)
        VALUES (?,?,?,?,?,?)
        """,
        (session_key, gateway_id, message_uid, total_fragments, version_tag, window_ms),
    )
    bitmap.ensure_bitmap(conn, sid, total_fragments)
    db.journal_event(conn, sid, "session_opened", {"session_key": session_key, "gateway_id": gateway_id})
    row = db.fetch_one(conn, "SELECT * FROM burst_sessions WHERE id=?", (sid,))
    assert row is not None
    return row


def list_open_sessions(limit: int = 40) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            """
            SELECT s.*, g.gateway_code, g.callsign
            FROM burst_sessions s
            JOIN mesh_gateways g ON g.id = s.gateway_id
            WHERE s.state='open' ORDER BY s.opened_at DESC LIMIT ?
            """,
            (limit,),
        )
        out = []
        for row in rows:
            item = db.row_to_dict(row) or {}
            item["bitmap"] = bitmap.snapshot(conn, int(row["id"]))
            out.append(item)
        return out


def close_stale_sessions(window_ms_default: int = 8000) -> int:
    closed = 0
    with db.transaction() as conn:
        rows = db.fetch_all(conn, "SELECT * FROM burst_sessions WHERE state='open'")
        now = datetime.utcnow()
        for row in rows:
            opened = datetime.fromisoformat(row["opened_at"])
            window = int(row["window_ms"] or window_ms_default)
            if now - opened > timedelta(milliseconds=window * 3):
                db.execute(
                    conn,
                    "UPDATE burst_sessions SET state='stale', closed_at=datetime('now') WHERE id=?",
                    (int(row["id"]),),
                )
                db.journal_event(conn, int(row["id"]), "session_stale", {"window_ms": window})
                closed += 1
    return closed


def gateway_directory() -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(conn, "SELECT * FROM mesh_gateways WHERE is_active=1 ORDER BY gateway_code")
        return db.rows_to_dicts(rows)


def acquire_gateway_lock(gateway_id: int, session_key: str, ttl_seconds: int = 30) -> bool:
    with db.transaction() as conn:
        row = db.fetch_one(conn, "SELECT * FROM gateway_locks WHERE gateway_id=?", (gateway_id,))
        if row and row["holder_session_key"] and row["holder_session_key"] != session_key:
            expires = row["expires_at"]
            if expires and datetime.fromisoformat(expires) > datetime.utcnow():
                return False
        exp = (datetime.utcnow() + timedelta(seconds=ttl_seconds)).isoformat()
        if row:
            db.execute(
                conn,
                """
                UPDATE gateway_locks SET holder_session_key=?, acquired_at=datetime('now'), expires_at=?
                WHERE gateway_id=?
                """,
                (session_key, exp, gateway_id),
            )
        else:
            db.execute(
                conn,
                "INSERT INTO gateway_locks(gateway_id, holder_session_key, acquired_at, expires_at) VALUES (?,?,datetime('now'),?)",
                (gateway_id, session_key, exp),
            )
        return True