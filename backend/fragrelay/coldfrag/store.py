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
    draft: bool = False,
) -> dict[str, Any]:
    expires = (datetime.utcnow() + timedelta(hours=ttl_hours)).isoformat()
    with db.immediate_transaction() as conn:
        rid = db.execute(
            conn,
            """
            INSERT INTO cold_fragments(
                session_key, seq_no, payload_b64, reason, gateway_code, expires_at,
                is_draft, correction_state
            )
            VALUES (?,?,?,?,?,?,?,?)
            """,
            (
                session_key,
                seq_no,
                payload_b64,
                reason,
                gateway_code,
                expires,
                1 if draft else 0,
                "draft" if draft else "none",
            ),
        )
        row = db.fetch_one(conn, "SELECT * FROM cold_fragments WHERE id=?", (rid,))
        return db.row_to_dict(row) or {}


def get_cold(cold_id: int) -> dict[str, Any] | None:
    with db.transaction() as conn:
        row = db.fetch_one(conn, "SELECT * FROM cold_fragments WHERE id=?", (cold_id,))
        return db.row_to_dict(row)


def list_drafts(session_key: str | None = None) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        if session_key is None:
            rows = db.fetch_all(
                conn,
                "SELECT * FROM cold_fragments WHERE is_draft=1 ORDER BY id DESC LIMIT 80",
            )
        else:
            rows = db.fetch_all(
                conn,
                "SELECT * FROM cold_fragments WHERE is_draft=1 AND session_key=? ORDER BY id",
                (session_key,),
            )
        return db.rows_to_dicts(rows)


def mark_corrected(cold_id: int, linked_formal_id: int | None) -> dict[str, Any] | None:
    """Record that a draft was corrected and an aligned replacement ingested.

    A quarantine draft is never promoted itself; the link only proves the
    correction that replaced it reached exactly one formal message.
    """
    with db.immediate_transaction() as conn:
        row = db.fetch_one(conn, "SELECT * FROM cold_fragments WHERE id=?", (cold_id,))
        if not row:
            return None
        if not int(row["is_draft"]) or row["correction_state"] != "draft":
            return db.row_to_dict(row)
        db.execute(
            conn,
            """
            UPDATE cold_fragments
            SET correction_state='corrected', corrected_at=datetime('now'), linked_formal_id=?
            WHERE id=?
            """,
            (linked_formal_id, cold_id),
        )
        out = db.fetch_one(conn, "SELECT * FROM cold_fragments WHERE id=?", (cold_id,))
        return db.row_to_dict(out)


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
    """Never purge quarantined drafts; they are evidence until corrected."""
    with db.immediate_transaction() as conn:
        cur = conn.execute(
            "DELETE FROM cold_fragments WHERE is_draft=0 AND expires_at IS NOT NULL AND expires_at < datetime('now')"
        )
        return cur.rowcount


def cold_summary() -> dict[str, Any]:
    with db.transaction() as conn:
        total = db.fetch_one(conn, "SELECT COUNT(*) AS c FROM cold_fragments")
        drafts = db.fetch_one(conn, "SELECT COUNT(*) AS c FROM cold_fragments WHERE is_draft=1")
        reasons = db.fetch_all(
            conn,
            "SELECT reason, COUNT(*) AS c FROM cold_fragments GROUP BY reason ORDER BY c DESC",
        )
        return {
            "total": int(total["c"]) if total else 0,
            "drafts": int(drafts["c"]) if drafts else 0,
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