"""Confirm a correction for a quarantined (misaligned) fragment draft.

A draft is never promoted itself.  Only a corrected payload whose checksum
spans the payload boundary exactly may be ingested, and it lands exactly once.
"""

from __future__ import annotations

import base64
import sqlite3
from typing import Any

from backend.fragrelay import db
from backend.fragrelay.burst import checksum_span, fragment
from backend.fragrelay.coldfrag import store as cold_store


def correct_draft(
    cold_id: int,
    payload_b64: str,
    checksum_hex: str,
    version_tag: str = "mesh-burst-v3",
    gateway_code: str | None = None,
) -> dict[str, Any]:
    draft = cold_store.get_cold(cold_id)
    if not draft or not int(draft["is_draft"]):
        raise ValueError("草稿不存在")
    if draft["correction_state"] == "corrected":
        raise ValueError("该草稿已纠正，不得二次入账")

    seq_no = int(draft["seq_no"])
    payload = base64.b64decode(payload_b64.encode())
    check = checksum_span.inspect_span(seq_no, payload, checksum_hex)
    if not check.coverage_aligned:
        raise ValueError(check.message)
    if checksum_hex.lower() != check.computed_checksum:
        raise ValueError("纠正校验值与载荷不匹配")

    session_key = str(draft["session_key"])
    total = _session_total(session_key)
    if total < 1:
        raise ValueError("会话不存在或总片数未登记")

    result = fragment.burst_feed_from_json(
        {
            "session_key": session_key,
            "seq_no": seq_no,
            "total": total,
            "payload_b64": payload_b64,
            "checksum_hex": checksum_hex,
            "gateway_code": gateway_code or str(draft["gateway_code"]),
            "version_tag": version_tag,
        }
    )
    promoted = result.get("promoted") if isinstance(result, dict) else None
    linked = int(promoted["id"]) if promoted else None
    corrected = cold_store.mark_corrected(cold_id, linked)
    with db.transaction() as conn:
        consistency = checksum_span.session_consistency(conn, int(result["session_id"]))
    return {
        "status": result.get("status"),
        "cold": corrected,
        "promoted": bool(promoted),
        "linked_formal_id": linked,
        "consistency": consistency,
    }


def _session_total(session_key: str) -> int:
    with db.transaction() as conn:
        sess = db.fetch_one(
            conn, "SELECT total_fragments FROM burst_sessions WHERE session_key=?", (session_key,)
        )
        return int(sess["total_fragments"]) if sess else 0


def direct_promotion_attempt(cold_id: int) -> dict[str, Any]:
    """Prove the quarantined draft cannot be promoted directly.

    Promotion reads only fragment_ingress; a draft lives elsewhere, so a
    session made *only* of the draft has no ingress rows, no bitmap bits, and
    must refuse promotion.
    """
    draft = cold_store.get_cold(cold_id)
    if not draft:
        raise ValueError("草稿不存在")
    with db.immediate_transaction() as conn:
        sess = db.fetch_one(
            conn,
            "SELECT * FROM burst_sessions WHERE session_key=?",
            (str(draft["session_key"]),),
        )
        if not sess:
            return {"promoted": False, "reason": "无会话可晋升"}
        from backend.fragrelay.burst import bitmap

        snap = bitmap.snapshot(conn, int(sess["id"]))
        if not snap["is_complete"]:
            return {"promoted": False, "reason": "位图未齐套（草稿不计入）"}
        from backend.fragrelay.relay import promoter

        promoted = promoter.try_promote_session(conn, int(sess["id"]))
        return {"promoted": bool(promoted), "reason": "草稿不在 ingress，不得直接晋升"}
