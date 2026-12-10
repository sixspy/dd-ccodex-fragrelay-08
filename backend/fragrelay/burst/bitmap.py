"""Completeness bitmap for burst fragment reassembly."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

from backend.fragrelay import db


def _mask_bytes(total: int) -> int:
    return max(1, math.ceil(total / 8))


def _empty_mask(total: int) -> bytes:
    return bytes(_mask_bytes(total))


def _set_bit(mask: bytearray, seq_no: int) -> None:
    byte_index = seq_no // 8
    bit_index = seq_no % 8
    mask[byte_index] |= 1 << bit_index


def _count_bits(mask: bytes, total: int) -> int:
    count = 0
    for seq in range(total):
        byte_index = seq // 8
        bit_index = seq % 8
        if mask[byte_index] & (1 << bit_index):
            count += 1
    return count


def _is_complete(mask: bytes, total: int) -> bool:
    return _count_bits(mask, total) >= total


def ensure_bitmap(conn: sqlite3.Connection, session_id: int, total: int) -> None:
    row = db.fetch_one(conn, "SELECT id FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if row:
        return
    db.execute(
        conn,
        """
        INSERT INTO completeness_bitmaps(session_id, total_fragments, received_mask, received_count)
        VALUES (?,?,?,0)
        """,
        (session_id, total, sqlite3.Binary(_empty_mask(total))),
    )


def mark_received(
    conn: sqlite3.Connection,
    session_id: int,
    seq_no: int,
    total: int,
    coverage_aligned: bool = True,
) -> None:
    """Set a bit for a verified payload. Misaligned checksum spans are excluded."""
    ensure_bitmap(conn, session_id, total)
    row = db.fetch_one(conn, "SELECT * FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if not row:
        return
    mask = bytearray(row["received_mask"])
    if seq_no >= total:
        raise ValueError("序号超出总片数")
    if not coverage_aligned:
        raise ValueError("校验覆盖错位分片不得置位")
    _set_bit(mask, seq_no)
    received = _count_bits(bytes(mask), total)
    complete_flag = 1 if _is_complete(bytes(mask), total) else 0
    db.execute(
        conn,
        """
        UPDATE completeness_bitmaps
        SET received_mask=?, received_count=?, claimed_complete=?, updated_at=datetime('now')
        WHERE session_id=?
        """,
        (sqlite3.Binary(bytes(mask)), received, complete_flag, session_id),
    )


def snapshot(conn: sqlite3.Connection, session_id: int) -> dict[str, Any]:
    row = db.fetch_one(conn, "SELECT * FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if not row:
        sess = db.fetch_one(conn, "SELECT total_fragments FROM burst_sessions WHERE id=?", (session_id,))
        total = int(sess["total_fragments"]) if sess else 0
        return {
            "session_id": session_id,
            "total_fragments": total,
            "received_count": 0,
            "is_complete": False,
            "mask_hex": _empty_mask(total).hex() if total else "",
        }
    total = int(row["total_fragments"])
    mask = bytes(row["received_mask"])
    received = int(row["received_count"])
    is_complete = _is_complete(mask, total) and received >= total
    return {
        "session_id": session_id,
        "total_fragments": total,
        "received_count": received,
        "claimed_complete": bool(row["claimed_complete"]),
        "is_complete": is_complete,
        "mask_hex": mask.hex(),
        "missing": missing_indices(mask, total),
    }


def missing_indices(mask: bytes, total: int) -> list[int]:
    out: list[int] = []
    for seq in range(total):
        byte_index = seq // 8
        bit_index = seq % 8
        if not (mask[byte_index] & (1 << bit_index)):
            out.append(seq)
    return out


def force_claim_complete(conn: sqlite3.Connection, session_id: int) -> dict[str, Any]:
    """Internal helper for airperf green-flag checks — does not promote alone."""
    row = db.fetch_one(conn, "SELECT * FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if not row:
        raise ValueError("无位图")
    db.execute(
        conn,
        "UPDATE completeness_bitmaps SET claimed_complete=1, updated_at=datetime('now') WHERE session_id=?",
        (session_id,),
    )
    return snapshot(conn, session_id)


def bitmap_summary_for_board(conn: sqlite3.Connection, limit: int = 30) -> list[dict[str, Any]]:
    rows = db.fetch_all(
        conn,
        """
        SELECT b.session_id, s.session_key, b.total_fragments, b.received_count, b.claimed_complete,
               s.state, g.callsign
        FROM completeness_bitmaps b
        JOIN burst_sessions s ON s.id = b.session_id
        JOIN mesh_gateways g ON g.id = s.gateway_id
        ORDER BY b.updated_at DESC LIMIT ?
        """,
        (limit,),
    )
    result = []
    for row in rows:
        snap = snapshot(conn, int(row["session_id"]))
        item = db.row_to_dict(row) or {}
        item["is_complete"] = snap["is_complete"]
        item["missing"] = snap.get("missing", [])
        result.append(item)
    return result