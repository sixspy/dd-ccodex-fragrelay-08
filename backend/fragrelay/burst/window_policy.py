"""Burst window timing policy for stale fragment handling."""

from __future__ import annotations

from datetime import datetime, timedelta

from backend.fragrelay import db
from backend.fragrelay.coldfrag import store as cold_store


def evacuate_stale_fragments() -> int:
    """Move fragments from expired open sessions into cold storage."""
    moved = 0
    with db.transaction() as conn:
        sessions = db.fetch_all(conn, "SELECT * FROM burst_sessions WHERE state='open'")
        now = datetime.utcnow()
        for sess in sessions:
            opened = datetime.fromisoformat(sess["opened_at"])
            window = timedelta(milliseconds=int(sess["window_ms"]))
            if now - opened <= window * 2:
                continue
            frags = db.fetch_all(
                conn,
                "SELECT * FROM fragment_ingress WHERE session_id=?",
                (int(sess["id"]),),
            )
            gw = db.fetch_one(conn, "SELECT gateway_code FROM mesh_gateways WHERE id=?", (int(sess["gateway_id"]),))
            code = gw["gateway_code"] if gw else "UNKNOWN"
            for frag in frags:
                cold_store.store_residual(
                    sess["session_key"],
                    int(frag["seq_no"]),
                    frag["payload_b64"],
                    code,
                    "突发窗超时残片",
                )
                moved += 1
            db.execute(
                conn,
                "UPDATE burst_sessions SET state='evacuated', closed_at=datetime('now') WHERE id=?",
                (int(sess["id"]),),
            )
    return moved


def window_status(session_row: dict) -> dict:
    opened = datetime.fromisoformat(session_row["opened_at"])
    window = int(session_row.get("window_ms") or 8000)
    elapsed_ms = (datetime.utcnow() - opened).total_seconds() * 1000
    return {
        "elapsed_ms": elapsed_ms,
        "window_ms": window,
        "overdue": elapsed_ms > window * 2,
    }