"""Air latency samples and budget checks for completeness green flags."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.fragrelay import db

DEFAULT_THRESHOLD_MS = 120.0


def record_sample(
    gateway_id: int,
    sample_ms: float,
    session_id: int | None = None,
    threshold_ms: float = DEFAULT_THRESHOLD_MS,
    note: str | None = None,
) -> dict[str, Any]:
    within = 1 if sample_ms <= threshold_ms else 0
    with db.transaction() as conn:
        rid = db.execute(
            conn,
            """
            INSERT INTO air_latency_board(session_id, gateway_id, sample_ms, threshold_ms, within_budget, note)
            VALUES (?,?,?,?,?,?)
            """,
            (session_id, gateway_id, sample_ms, threshold_ms, within, note),
        )
        row = db.fetch_one(conn, "SELECT * FROM air_latency_board WHERE id=?", (rid,))
        return db.row_to_dict(row) or {}


def board_rows(limit: int = 60) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            """
            SELECT a.*, g.gateway_code, g.callsign, s.session_key
            FROM air_latency_board a
            JOIN mesh_gateways g ON g.id = a.gateway_id
            LEFT JOIN burst_sessions s ON s.id = a.session_id
            ORDER BY a.sampled_at DESC LIMIT ?
            """,
            (limit,),
        )
        return db.rows_to_dicts(rows)


def session_within_budget(conn: sqlite3.Connection, session_id: int) -> bool:
    rows = db.fetch_all(
        conn,
        """
        SELECT within_budget FROM air_latency_board
        WHERE session_id=? ORDER BY sampled_at DESC LIMIT 5
        """,
        (session_id,),
    )
    if not rows:
        return True
    return all(int(r["within_budget"]) == 1 for r in rows)


def gateway_latency_stats(gateway_id: int) -> dict[str, Any]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            "SELECT sample_ms, within_budget FROM air_latency_board WHERE gateway_id=?",
            (gateway_id,),
        )
        if not rows:
            return {"samples": 0, "avg_ms": 0.0, "breach_count": 0}
        samples = [float(r["sample_ms"]) for r in rows]
        breaches = sum(1 for r in rows if not int(r["within_budget"]))
        return {
            "samples": len(samples),
            "avg_ms": sum(samples) / len(samples),
            "breach_count": breaches,
            "max_ms": max(samples),
        }