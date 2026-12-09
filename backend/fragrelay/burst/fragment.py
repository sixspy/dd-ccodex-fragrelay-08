"""Fragment burst ingress, ordering, and checksum validation."""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any

from backend.fragrelay import db
from backend.fragrelay.burst import bitmap
from backend.fragrelay.mesh import sessions as mesh_sessions
from backend.fragrelay.relay import promoter


@dataclass
class FragmentPacket:
    session_key: str
    seq_no: int
    total: int
    payload_b64: str
    checksum_hex: str
    gateway_code: str
    version_tag: str

    def payload_bytes(self) -> bytes:
        return base64.b64decode(self.payload_b64.encode())

    def computed_checksum(self) -> str:
        h = hashlib.sha256()
        h.update(str(self.seq_no).encode())
        h.update(self.payload_bytes())
        return h.hexdigest()

    def payload_len_safe(self) -> int:
        return len(self.payload_bytes())


def _version_row(conn, tag: str):
    return db.fetch_one(conn, "SELECT * FROM protocol_versions WHERE version_tag=?", (tag,))


def ingest_fragment(packet: FragmentPacket) -> dict[str, Any]:
    """Mainline fragment ingest with bitmap update and optional promotion."""
    with db.transaction() as conn:
        gw = db.fetch_one(conn, "SELECT * FROM mesh_gateways WHERE gateway_code=?", (packet.gateway_code,))
        if not gw:
            raise ValueError(f"未知网关 {packet.gateway_code}")
        ver = _version_row(conn, packet.version_tag)
        if not ver:
            raise ValueError(f"协议版本未登记 {packet.version_tag}")
        if packet.payload_len_safe() > int(ver["max_payload_bytes"]):
            raise ValueError("分片载荷超过登记上限")
        if packet.seq_no < 0 or packet.seq_no >= int(ver["seq_wrap"]):
            raise ValueError("分片序号越界")
        if packet.computed_checksum() != packet.checksum_hex.lower():
            raise ValueError("分片校验和不匹配")

        session = mesh_sessions.open_or_get_session(
            conn,
            session_key=packet.session_key,
            gateway_id=int(gw["id"]),
            message_uid=packet.session_key,
            total_fragments=packet.total,
            version_tag=packet.version_tag,
        )
        session_id = int(session["id"])

        dup = db.fetch_one(
            conn,
            "SELECT id FROM fragment_ingress WHERE session_id=? AND seq_no=?",
            (session_id, packet.seq_no),
        )
        if dup:
            db.journal_event(
                conn,
                session_id,
                "duplicate_fragment",
                {"seq_no": packet.seq_no, "existing_id": int(dup["id"])},
            )
            preview = rebuild_preview(conn, session_id)
            return {
                "status": "duplicate",
                "session_id": session_id,
                "preview": preview,
                "bitmap": bitmap.snapshot(conn, session_id),
            }

        if packet.total < 1:
            raise ValueError("总片数非法")

        frag_id = db.execute(
            conn,
            """
            INSERT INTO fragment_ingress(
                session_id, seq_no, payload_b64, payload_len, checksum_hex, source_gateway_id
            ) VALUES (?,?,?,?,?,?)
            """,
            (
                session_id,
                packet.seq_no,
                packet.payload_b64,
                len(packet.payload_bytes()),
                packet.checksum_hex.lower(),
                int(gw["id"]),
            ),
        )
        bitmap.mark_received(conn, session_id, packet.seq_no, packet.total)
        preview = rebuild_preview(conn, session_id)
        snap = bitmap.snapshot(conn, session_id)
        db.journal_event(
            conn,
            session_id,
            "fragment_accepted",
            {"frag_id": frag_id, "seq_no": packet.seq_no, "received_count": snap["received_count"]},
        )

        promoted = None
        if snap["is_complete"] and int(ver["is_promotable"]):
            promoted = promoter.try_promote_session(conn, session_id)

        return {
            "status": "accepted",
            "session_id": session_id,
            "fragment_id": frag_id,
            "preview": preview,
            "bitmap": snap,
            "promoted": promoted,
        }


def rebuild_preview(conn, session_id: int) -> dict[str, Any]:
    rows = db.fetch_all(
        conn,
        """
        SELECT seq_no, payload_b64 FROM fragment_ingress
        WHERE session_id=? ORDER BY seq_no ASC
        """,
        (session_id,),
    )
    parts: list[str] = []
    total_bytes = 0
    for row in rows:
        chunk = base64.b64decode(row["payload_b64"].encode()).decode("utf-8", errors="replace")
        parts.append(chunk)
        total_bytes += len(chunk.encode())
    assembled = "".join(parts)
    session = db.fetch_one(conn, "SELECT total_fragments FROM burst_sessions WHERE id=?", (session_id,))
    total = int(session["total_fragments"]) if session else 0
    snap = bitmap.snapshot(conn, session_id)
    is_complete = bool(snap and snap.get("is_complete"))
    existing = db.fetch_one(conn, "SELECT id FROM reassembly_preview WHERE session_id=?", (session_id,))
    if existing:
        db.execute(
            conn,
            """
            UPDATE reassembly_preview
            SET assembled_preview=?, preview_bytes=?, is_complete=?, last_seq=?, updated_at=datetime('now')
            WHERE session_id=?
            """,
            (assembled, total_bytes, int(is_complete), len(rows) - 1 if rows else None, session_id),
        )
    else:
        db.execute(
            conn,
            """
            INSERT INTO reassembly_preview(session_id, assembled_preview, preview_bytes, is_complete, last_seq)
            VALUES (?,?,?,?,?)
            """,
            (session_id, assembled, total_bytes, int(is_complete), len(rows) - 1 if rows else None),
        )
    return {
        "session_id": session_id,
        "text": assembled,
        "bytes": total_bytes,
        "parts": len(rows),
        "expected_total": total,
        "is_complete": is_complete,
    }


def list_recent_fragments(limit: int = 50) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(
            conn,
            """
            SELECT f.id, f.seq_no, f.payload_len, f.received_at, s.session_key, g.gateway_code
            FROM fragment_ingress f
            JOIN burst_sessions s ON s.id = f.session_id
            JOIN mesh_gateways g ON g.id = f.source_gateway_id
            ORDER BY f.id DESC LIMIT ?
            """,
            (limit,),
        )
        return db.rows_to_dicts(rows)


def burst_feed_from_json(body: dict[str, Any]) -> dict[str, Any]:
    packet = FragmentPacket(
        session_key=str(body["session_key"]),
        seq_no=int(body["seq_no"]),
        total=int(body["total"]),
        payload_b64=str(body["payload_b64"]),
        checksum_hex=str(body["checksum_hex"]),
        gateway_code=str(body["gateway_code"]),
        version_tag=str(body["version_tag"]),
    )
    return ingest_fragment(packet)


def export_session_fragments(session_key: str) -> dict[str, Any]:
    with db.transaction() as conn:
        sess = db.fetch_one(conn, "SELECT * FROM burst_sessions WHERE session_key=?", (session_key,))
        if not sess:
            raise ValueError("会话不存在")
        frags = db.fetch_all(
            conn,
            "SELECT seq_no, payload_b64, checksum_hex, received_at FROM fragment_ingress WHERE session_id=? ORDER BY seq_no",
            (int(sess["id"]),),
        )
        return {
            "session": db.row_to_dict(sess),
            "fragments": db.rows_to_dicts(frags),
            "bitmap": bitmap.snapshot(conn, int(sess["id"])),
        }


def simulate_burst(session_key: str, gateway_code: str, version_tag: str, chunks: list[str]) -> dict[str, Any]:
    """Helper used by tests and seed demos to push an entire burst."""
    results = []
    total = len(chunks)
    for idx, text in enumerate(chunks):
        raw = text.encode("utf-8")
        b64 = base64.b64encode(raw).decode()
        h = hashlib.sha256()
        h.update(str(idx).encode())
        h.update(raw)
        packet = FragmentPacket(
            session_key=session_key,
            seq_no=idx,
            total=total,
            payload_b64=b64,
            checksum_hex=h.hexdigest(),
            gateway_code=gateway_code,
            version_tag=version_tag,
        )
        results.append(ingest_fragment(packet))
    return {"session_key": session_key, "steps": results}