"""Promote complete bursts into formal message registry."""

from __future__ import annotations

import hashlib
import sqlite3
from typing import Any

from backend.fragrelay import db
from backend.fragrelay.burst import bitmap, checksum_span
from backend.fragrelay.airperf import sampler as air_sampler


def try_promote_session(conn: sqlite3.Connection, session_id: int) -> dict[str, Any] | None:
    sess = db.fetch_one(conn, "SELECT * FROM burst_sessions WHERE id=?", (session_id,))
    if not sess:
        return None
    ver = db.fetch_one(conn, "SELECT * FROM protocol_versions WHERE version_tag=?", (sess["version_tag"],))
    if not ver or not int(ver["is_promotable"]):
        return None
    snap = bitmap.snapshot(conn, session_id)
    if not snap["is_complete"]:
        return None
    consistency = checksum_span.session_consistency(conn, session_id)
    if not consistency["consistent"]:
        db.journal_event(
            conn, session_id, "promotion_blocked_misaligned", {"consistency": consistency}
        )
        return None
    existing = db.fetch_one(conn, "SELECT id FROM formal_messages WHERE message_uid=?", (sess["message_uid"],))
    if existing:
        return db.row_to_dict(existing)

    preview = db.fetch_one(conn, "SELECT * FROM reassembly_preview WHERE session_id=?", (session_id,))
    body = preview["assembled_preview"] if preview else ""
    body_bytes = len(body.encode("utf-8"))
    checksum = hashlib.sha256(body.encode("utf-8")).hexdigest()

    latency_ok = air_sampler.session_within_budget(conn, session_id)
    if not latency_ok:
        db.journal_event(conn, session_id, "promotion_blocked_latency", {})
        return None

    msg_id = db.execute(
        conn,
        """
        INSERT INTO formal_messages(
            message_uid, session_id, gateway_id, version_tag, body_text, body_bytes, checksum_hex
        ) VALUES (?,?,?,?,?,?,?)
        """,
        (
            sess["message_uid"],
            session_id,
            int(sess["gateway_id"]),
            sess["version_tag"],
            body,
            body_bytes,
            checksum,
        ),
    )
    db.execute(
        conn,
        "UPDATE burst_sessions SET state='promoted', closed_at=datetime('now') WHERE id=?",
        (session_id,),
    )
    db.journal_event(conn, session_id, "promoted_formal", {"formal_id": msg_id})
    row = db.fetch_one(conn, "SELECT * FROM formal_messages WHERE id=?", (msg_id,))
    return db.row_to_dict(row)


def list_formal_messages(limit: int = 50) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            """
            SELECT m.*, g.gateway_code, g.callsign, s.session_key
            FROM formal_messages m
            JOIN mesh_gateways g ON g.id = m.gateway_id
            JOIN burst_sessions s ON s.id = m.session_id
            ORDER BY m.promoted_at DESC LIMIT ?
            """,
            (limit,),
        )
        return db.rows_to_dicts(rows)


def get_formal_by_uid(message_uid: str) -> dict[str, Any] | None:
    with db.transaction() as conn:
        row = db.fetch_one(conn, "SELECT * FROM formal_messages WHERE message_uid=?", (message_uid,))
        return db.row_to_dict(row)