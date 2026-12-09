"""Cold storage for late or stale mesh fragments."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from backend.fragrelay import db


def store_residual(
    session_key: str,
    seq_no: int,
    payload_b64: str,
    gateway_code: str,
    reason: str,
    ttl_hours: int = 72,
) -> dict[str, Any]:
    expires = (datetime.utcnow() + timedelta(hours=ttl_hours)).isoformat()
    with db.transaction() as conn:
        rid = db.execute(
            conn,
            """
            INSERT INTO cold_fragments(session_key, seq_no, payload_b64, reason, gateway_code, expires_at)
            VALUES (?,?,?,?,?,?)
            """,
            (session_key, seq_no, payload_b64, reason, gateway_code, expires),
        )
        row = db.fetch_one(conn, "SELECT * FROM cold_fragments WHERE id=?", (rid,))
        return db.row_to_dict(row) or {}


def list_cold(limit: int = 80) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            """
            SELECT * FROM cold_fragments
            ORDER BY stored_at DESC LIMIT ?
            """,
            (limit,),
        )
        return db.rows_to_dicts(rows)


def purge_expired() -> int:
    with db.transaction() as conn:
        cur = conn.execute("DELETE FROM cold_fragments WHERE expires_at IS NOT NULL AND expires_at < datetime('now')")
        return cur.rowcount


def cold_summary() -> dict[str, Any]:
    with db.transaction() as conn:
        total = db.fetch_one(conn, "SELECT COUNT(*) AS c FROM cold_fragments")
        reasons = db.fetch_all(
            conn,
            "SELECT reason, COUNT(*) AS c FROM cold_fragments GROUP BY reason ORDER BY c DESC",
        )
        return {
            "total": int(total["c"]) if total else 0,
            "by_reason": db.rows_to_dicts(reasons),
        }


def lookup_session_cold(session_key: str) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            "SELECT * FROM cold_fragments WHERE session_key=? ORDER BY seq_no",
            (session_key,),
        )
        return db.rows_to_dicts(rows)