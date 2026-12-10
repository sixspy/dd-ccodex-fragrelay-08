"""Cut 08: 校验和覆盖错位禁入册 (misaligned checksum coverage is barred from registry).

Operator policy is fixed once chosen: ``jia`` (reject-write) or ``yi``
(quarantine-then-correct).  The two paths are mutually exclusive per cut run.

甲 (jia): a misaligned-coverage fragment is refused before any ingress row,
          formal count stays unchanged, refusal is readable.
乙 (yi):  a misaligned fragment enters only the cold-fragment draft store;
          formal count stays unchanged until a correction is confirmed;
          the correction lands exactly once and the misaligned fragment is
          never promoted directly.

The exercise runs against the live database and report blocks are the same
read surfaces the console pages render, so the verdict does not come from
static source reading.
"""

from __future__ import annotations

import base64
import hashlib
from typing import Any

from backend.fragrelay import db
from backend.fragrelay.burst import bitmap, checksum_span, fragment
from backend.fragrelay.coldfrag import store as cold_store
from backend.fragrelay.relay import corrections, promoter

POLICY_JIA = "jia"
POLICY_YI = "yi"
POLICY_FIXED = POLICY_JIA  # 当班选定不许改口

_CUT08_PREFIX = "CUT08"
CASE_CHUNKS = ("【甲片】校验正常", "【乙片】覆盖错位", "【丙片】校验正常")
MISALIGNED_INDEX = 1


def _checksum(seq_no: int, payload: bytes) -> str:
    return checksum_span.compute_checksum(seq_no, payload)


def _body(
    session_key: str,
    seq_no: int,
    total: int,
    payload: bytes,
    checksum_hex: str,
    gateway_code: str,
    version_tag: str,
) -> dict[str, Any]:
    return {
        "session_key": session_key,
        "seq_no": seq_no,
        "total": total,
        "payload_b64": base64.b64encode(payload).decode(),
        "checksum_hex": checksum_hex,
        "gateway_code": gateway_code,
        "version_tag": version_tag,
    }


def _payload_of(body: dict[str, Any]) -> bytes:
    return base64.b64decode(str(body["payload_b64"]).encode())


def _formal_count(conn, session_key: str) -> int:
    row = db.fetch_one(
        conn,
        """
        SELECT COUNT(*) AS c FROM formal_messages m
        JOIN burst_sessions s ON s.id = m.session_id
        WHERE s.session_key=?
        """,
        (session_key,),
    )
    return int(row["c"]) if row else 0


def _reset_session(session_key: str) -> None:
    with db.immediate_transaction() as conn:
        sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (session_key,))
        if not sess:
            return
        sid = int(sess["id"])
        for table in (
            "fragment_ingress",
            "reassembly_preview",
            "reassembly_journal",
            "completeness_bitmaps",
            "formal_messages",
        ):
            db.execute(conn, f"DELETE FROM {table} WHERE session_id=?", (sid,))
        db.execute(conn, "DELETE FROM burst_sessions WHERE id=?", (sid,))
        db.execute(conn, "DELETE FROM cold_fragments WHERE session_key=?", (session_key,))


def _ingest_aligned_neighbours(session_key: str, total: int) -> None:
    for idx, text in enumerate(CASE_CHUNKS):
        if idx == MISALIGNED_INDEX:
            continue
        payload = text.encode()
        fragment.burst_feed_from_json(
            _body(
                session_key,
                idx,
                total,
                payload,
                _checksum(idx, payload),
                "GW-NORTH-01",
                "mesh-burst-v3",
            )
        )


def _misaligned_body(session_key: str, total: int) -> dict[str, Any]:
    payload = CASE_CHUNKS[MISALIGNED_INDEX].encode()
    # Misaligned span: checksum covered seq + payload + one trailing byte,
    # one byte past the declared payload boundary.
    checksum = checksum_span.checksum_over_extended_span(MISALIGNED_INDEX, payload, 1)
    body = _body(
        session_key,
        MISALIGNED_INDEX,
        total,
        payload,
        checksum,
        "GW-NORTH-01",
        "mesh-burst-v3",
    )
    body["checksum_span_start"] = 0
    body["checksum_span_len"] = len(payload) + 1
    return body


def _read_faces(conn, session_key: str) -> dict[str, Any]:
    """The three faces that can go falsely green, read from the same store."""
    sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (session_key,))
    if not sess:
        return {"session_exists": False}
    sid = int(sess["id"])
    consistency = checksum_span.session_consistency(conn, sid)
    preview = db.fetch_one(conn, "SELECT * FROM reassembly_preview WHERE session_id=?", (sid,))
    preview = db.row_to_dict(preview) or {}
    return {
        "session_exists": True,
        "session_id": sid,
        "formal_count": _formal_count(conn, session_key),
        "coverage_face": consistency["coverage_face"],
        "registry_face": consistency["registry_face"],
        "preview_face": consistency["preview_face"],
        "false_green_faces": consistency["false_green_faces"],
        "misaligned_rejections": consistency["misaligned_rejections"],
        "consistent": consistency["consistent"],
        "preview": {
            "checksum_all_ok": bool(preview.get("checksum_all_ok", 1)),
            "coverage_aligned": bool(preview.get("coverage_aligned", 1)),
            "invalid_fragments": int(preview.get("invalid_fragments", 0)),
            "is_complete": bool(preview.get("is_complete", 0)),
        },
        "bitmap": bitmap.snapshot(conn, sid),
    }


def run_exercise(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    opts = payload or {}
    policy = str(opts.get("policy") or POLICY_FIXED)
    if policy not in (POLICY_JIA, POLICY_YI):
        raise ValueError(f"未知路径 {policy}")
    session_key = str(
        opts.get("session_key")
        or f"{_CUT08_PREFIX}-{hashlib.sha1(str(sorted(opts.items())).encode()).hexdigest()[:8]}"
    )
    total = len(CASE_CHUNKS)

    _reset_session(session_key)
    with db.immediate_transaction() as conn:
        formal_before = _formal_count(conn, session_key)

    # Base state: every aligned neighbour already in ingress.  A direct
    # promotion attempt here proves the draft alone cannot promote.
    _ingest_aligned_neighbours(session_key, total)
    mis_body = _misaligned_body(session_key, total)

    if policy == POLICY_JIA:
        result = _run_jia(session_key, mis_body, formal_before)
        result["baseline_direct_promotion"] = _baseline_promotion(session_key)
    else:
        result = _run_yi(session_key, mis_body, formal_before)

    result["policy"] = policy
    result["policy_fixed"] = POLICY_FIXED
    result["session_key"] = session_key
    result["faces"] = _read_faces_after(session_key)
    return result


def _baseline_promotion(session_key: str) -> dict[str, Any]:
    """Attempt to promote the incomplete session before the misaligned piece."""
    with db.transaction() as conn:
        sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (session_key,))
        if not sess:
            return {"promoted": False}
        promoted = promoter.try_promote_session(conn, int(sess["id"]))
        return {"promoted": bool(promoted)}


def _read_faces_after(session_key: str) -> dict[str, Any]:
    with db.transaction() as conn:
        return _read_faces(conn, session_key)


def _run_jia(session_key: str, mis_body: dict[str, Any], formal_before: int) -> dict[str, Any]:
    outcome = fragment.burst_feed_from_json(mis_body)
    with db.immediate_transaction() as conn:
        formal_after = _formal_count(conn, session_key)
        cold = cold_store.lookup_session_cold(session_key)
        bitmap_snap = outcome["bitmap"]
    return {
        "path": POLICY_JIA,
        "status": outcome.get("status"),
        "reason": outcome.get("reason"),
        "rejected_readable": bool(outcome.get("reason")) and outcome.get("status") == "rejected_misaligned",
        "align": outcome.get("align"),
        "formal_before": formal_before,
        "formal_after": formal_after,
        "formal_delta": formal_after - formal_before,
        "cold_drafts": len(cold),
        "bitmap": bitmap_snap,
    }


def _run_yi(session_key: str, mis_body: dict[str, Any], formal_before: int) -> dict[str, Any]:
    payload = _payload_of(mis_body)
    span = checksum_span.inspect_span(
        int(mis_body["seq_no"]), payload, str(mis_body["checksum_hex"]),
        span_start=0, span_len=len(payload) + 1,
    )
    cold_row = cold_store.store_residual(
        session_key=session_key,
        seq_no=int(mis_body["seq_no"]),
        payload_b64=str(mis_body["payload_b64"]),
        gateway_code=str(mis_body["gateway_code"]),
        reason=checksum_span.quarantine_reason(span),
        draft=True,
    )
    with db.immediate_transaction() as conn:
        formal_at_draft = _formal_count(conn, session_key)

    # Prove the quarantined draft cannot promote directly: the session is
    # incomplete (draft is not ingress), so promotion refuses.
    direct = corrections.direct_promotion_attempt(int(cold_row["id"]))

    aligned_checksum = _checksum(int(mis_body["seq_no"]), payload)
    corrected_body = {k: v for k, v in mis_body.items() if k not in ("checksum_span_start", "checksum_span_len")}
    corrected_body["checksum_hex"] = aligned_checksum
    correction_result = fragment.burst_feed_from_json(corrected_body)

    promoted = correction_result.get("promoted")
    linked_id = int(promoted["id"]) if promoted else None
    cold_after = cold_store.mark_corrected(int(cold_row["id"]), linked_id)
    with db.transaction() as conn:
        formal_after = _formal_count(conn, session_key)
        sid = int(correction_result["session_id"])
        consistency = checksum_span.session_consistency(conn, sid)
        cold_rows = cold_store.lookup_session_cold(session_key)

    return {
        "path": POLICY_YI,
        "draft_id": int(cold_row["id"]),
        "draft_state": "quarantined",
        "direct_promotion": direct,
        "direct_promotion_blocked": not direct["promoted"],
        "formal_at_draft": formal_at_draft,
        "formal_before": formal_before,
        "formal_after": formal_after,
        "formal_delta": formal_after - formal_before,
        "corrected_once": formal_after - formal_at_draft == 1,
        "direct_promotion_blocked": not direct["promoted"],
        "correction_status": correction_result.get("status"),
        "promoted": bool(promoted),
        "linked_formal_id": linked_id,
        "cold_after": cold_after,
        "cold_drafts": len(cold_rows),
        "bitmap": correction_result["bitmap"],
        "consistency": consistency,
    }


def measure_reject_latency(session_key: str, samples: int = 32, workers: int = 8,
                           budget_ms: float = 250.0) -> dict[str, Any]:
    """Stress the reject path concurrently and return latency + crash stats.

    Uses its own probe session so it cannot disturb the exercise session's
    total_fragments bookkeeping.
    """
    import base64 as _b64
    import concurrent.futures
    import time as _time

    probe_key = f"{session_key}-PROBE"
    total = 400
    payload = b"pressure"

    with db.immediate_transaction() as conn:
        sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (probe_key,))
        if sess:
            sid = int(sess["id"])
            for table in ("fragment_ingress", "reassembly_preview", "reassembly_journal",
                          "completeness_bitmaps", "formal_messages"):
                db.execute(conn, f"DELETE FROM {table} WHERE session_id=?", (sid,))
            db.execute(conn, "DELETE FROM burst_sessions WHERE id=?", (sid,))

    def send(i: int) -> tuple[str, float]:
        seq = 200 + i
        over = checksum_span.checksum_over_extended_span(seq, payload, 1 + i % 3)
        body = {
            "session_key": probe_key,
            "seq_no": seq,
            "total": total,
            "payload_b64": _b64.b64encode(payload).decode(),
            "checksum_hex": over,
            "gateway_code": "GW-NORTH-01",
            "version_tag": "mesh-burst-v3",
            "checksum_span_start": 0,
            "checksum_span_len": len(payload) + 1 + i % 3,
        }
        start = _time.perf_counter()
        try:
            outcome = fragment.burst_feed_from_json(body)
            status = outcome.get("status", "unknown")
        except Exception as exc:  # noqa: BLE001 - record, never crash the run
            status = f"error:{type(exc).__name__}"
        return status, (_time.perf_counter() - start) * 1000.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(send, range(samples)))
    statuses = [s for s, _ in results]
    latencies = sorted(ms for _, ms in results)
    p95 = latencies[max(0, int(len(latencies) * 0.95) - 1)] if latencies else 0.0
    crashed = sorted({s for s in statuses if s.startswith("error:")})
    return {
        "samples": samples,
        "workers": workers,
        "statuses_ok": all(s == "rejected_misaligned" for s in statuses),
        "errors": crashed,
        "latency_ms": {
            "p50": round(latencies[len(latencies) // 2], 2) if latencies else 0.0,
            "p95": round(p95, 2),
            "max": round(latencies[-1], 2) if latencies else 0.0,
        },
        "budget_ms": budget_ms,
        "within_budget": p95 <= budget_ms,
        "no_crash": not crashed,
    }


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    exercise = run_exercise(payload)
    latency = measure_reject_latency(exercise["session_key"])
    exercise["reject_latency"] = latency
    return {
        "status": "active",
        "cut": "cut08_checksum_misaligned",
        "title": "校验和覆盖错位禁入册",
        "policy": POLICY_FIXED,
        "paths": {
            "jia": "错位分片零入册；拒写可读",
            "yi": "错位分片仅进残片冷库草稿；纠正确认后一次入账，错位片不得直接晋升",
        },
        "received": payload,
        "exercise": exercise,
    }
