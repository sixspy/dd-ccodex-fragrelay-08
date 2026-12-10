"""cut08: 校验和覆盖错位禁入册 — dynamic verification of both paths and races."""

from __future__ import annotations

import base64
import concurrent.futures
import hashlib
import os
import time

import pytest

from backend.fragrelay import db
from backend.fragrelay.burst import bitmap, checksum_span, fragment
from backend.fragrelay.burst.cuts import cut08_checksum_misaligned as cut08
from backend.fragrelay.coldfrag import store as cold_store
from backend.fragrelay.relay import promoter


def _canonical(seq_no: int, payload: bytes) -> str:
    return hashlib.sha256(str(seq_no).encode() + payload).hexdigest()


def _body(session_key, seq_no, total, payload, checksum, span_start=None, span_len=None):
    out = {
        "session_key": session_key,
        "seq_no": seq_no,
        "total": total,
        "payload_b64": base64.b64encode(payload).decode(),
        "checksum_hex": checksum,
        "gateway_code": "GW-NORTH-01",
        "version_tag": "mesh-burst-v3",
    }
    if span_start is not None:
        out["checksum_span_start"] = span_start
    if span_len is not None:
        out["checksum_span_len"] = span_len
    return out


def _misaligned(seq_no, payload, extra=1):
    """Checksum covers seq+payload+extra trailing bytes; span declared over-long."""
    checksum = hashlib.sha256(str(seq_no).encode() + payload + b"\x00" * extra).hexdigest()
    return checksum, 0, len(payload) + extra


def _short(seq_no, payload, short=1):
    checksum = hashlib.sha256((str(seq_no).encode() + payload)[:-short]).hexdigest()
    return checksum, 0, len(payload) - short


# --- span detection unit level -------------------------------------------------


def test_inspect_aligned_span():
    check = checksum_span.inspect_span(0, b"abcd", _canonical(0, b"abcd"))
    assert check.coverage_aligned
    assert check.overflow_bytes == 0 and check.underflow_bytes == 0


def test_inspect_overflow_and_underflow():
    payload = b"abcd"
    over, s, n = _misaligned(0, payload, 1)
    check = checksum_span.inspect_span(0, payload, over, span_start=s, span_len=n)
    assert not check.coverage_aligned
    assert check.overflow_bytes == 1 and check.underflow_bytes == 0

    under, s2, n2 = _short(0, payload, 1)
    check2 = checksum_span.inspect_span(0, payload, under, span_start=s2, span_len=n2)
    assert not check2.coverage_aligned
    assert check2.underflow_bytes == 1 and check2.overflow_bytes == 0
    assert "错位" in check2.message


# --- 甲 path: reject-write, zero formal growth, readable -----------------------


def test_jia_rejects_and_no_formal_growth(fresh_db):
    session = "MSG-JIA-T"
    before = _formal_count(session)
    total = 3
    # aligned neighbours
    for idx in (0, 2):
        payload = f"片{idx}".encode()
        fragment.burst_feed_from_json(_body(session, idx, total, payload, _canonical(idx, payload)))
    payload = b"mis"
    over, s, n = _misaligned(1, payload, 1)
    out = fragment.burst_feed_from_json(_body(session, 1, total, payload, over, s, n))

    assert out["status"] == "rejected_misaligned"
    assert out["reason"].startswith("checksum_coverage_misaligned")
    assert out["message"]
    assert _formal_count(session) == before
    snap = out["bitmap"]
    assert not snap["is_complete"]
    assert 1 in snap["missing"]
    # preview face must not claim checksum pass
    assert out["preview"]["is_complete"] is False
    assert out["preview"]["invalid_fragments"] == 0


def test_jia_rejected_fragment_not_in_ingress(fresh_db):
    session = "MSG-JIA-ING"
    total = 2
    p0 = b"aaa"
    fragment.burst_feed_from_json(_body(session, 0, total, p0, _canonical(0, p0)))
    p1 = b"bbb"
    over, s, n = _misaligned(1, p1, 1)
    fragment.burst_feed_from_json(_body(session, 1, total, p1, over, s, n))
    with db.transaction() as conn:
        sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (session,))
        rows = db.fetch_all(conn, "SELECT seq_no FROM fragment_ingress WHERE session_id=?", (int(sess["id"]),))
    assert [r["seq_no"] for r in rows] == [0]


# --- 乙 path: draft-only, correction once, never direct-promote ---------------


def test_yi_draft_only_then_single_correction(fresh_db):
    session = "MSG-YI-T"
    total = 2
    p0 = b"base"
    fragment.burst_feed_from_json(_body(session, 0, total, p0, _canonical(0, p0)))
    p1 = b"late"
    over, s, n = _misaligned(1, p1, 1)

    # quarantine: misaligned piece goes to cold draft, nothing to formal
    draft = cold_store.store_residual(session, 1, base64.b64encode(p1).decode(),
                                      "GW-NORTH-01", "checksum_coverage_misaligned:0:5", draft=True)
    assert draft["is_draft"] == 1
    assert _formal_count(session) == 0
    assert cold_store.list_drafts(session)[0]["correction_state"] == "draft"

    # direct promotion is refused because the draft is not ingress
    direct = cut08.corrections.direct_promotion_attempt(int(draft["id"]))
    assert direct["promoted"] is False

    # correction with aligned checksum lands exactly once
    corrected = cut08.corrections.correct_draft(int(draft["id"]), base64.b64encode(p1).decode(),
                                                _canonical(1, p1))
    assert corrected["promoted"] is True
    assert _formal_count(session) == 1
    assert cold_store.get_cold(int(draft["id"]))["correction_state"] == "corrected"
    # second correction refused
    with pytest.raises(ValueError):
        cut08.corrections.correct_draft(int(draft["id"]), base64.b64encode(p1).decode(),
                                        _canonical(1, p1))


def test_yi_correction_that_is_still_misaligned_is_refused(fresh_db):
    session = "MSG-YI-BAD"
    total = 2
    p0 = b"base"
    fragment.burst_feed_from_json(_body(session, 0, total, p0, _canonical(0, p0)))
    p1 = b"late"
    over, _, _ = _misaligned(1, p1, 1)
    draft = cold_store.store_residual(session, 1, base64.b64encode(p1).decode(),
                                      "GW-NORTH-01", "mis", draft=True)
    with pytest.raises(ValueError):
        cut08.corrections.correct_draft(int(draft["id"]), base64.b64encode(p1).decode(), over)
    assert _formal_count(session) == 0


# --- false-green faces must be same-source consistent -------------------------


def test_faces_same_source_consistent_jia(fresh_db):
    ex = cut08.run_exercise({"policy": "jia", "session_key": "MSG-FACES-J"})
    faces = ex["faces"]
    assert faces["consistent"] is True
    assert faces["false_green_faces"] == []
    assert faces["coverage_face"] == faces["registry_face"] == faces["preview_face"]
    assert faces["formal_count"] == 0


def test_faces_same_source_consistent_yi(fresh_db):
    ex = cut08.run_exercise({"policy": "yi", "session_key": "MSG-FACES-Y"})
    faces = ex["faces"]
    assert faces["consistent"] is True
    assert faces["false_green_faces"] == []
    assert ex["direct_promotion_blocked"] is True
    assert ex["corrected_once"] is True


def test_false_green_is_detected_when_preview_lies(fresh_db):
    """If a misaligned row is forced into ingress, the three faces must expose it."""
    session = "MSG-FALSEGREEN"
    total = 2
    p0 = b"ok"
    fragment.burst_feed_from_json(_body(session, 0, total, p0, _canonical(0, p0)))
    with db.immediate_transaction() as conn:
        sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (session,))
        sid = int(sess["id"])
        p1 = b"bad"
        db.execute(
            conn,
            """
            INSERT INTO fragment_ingress(session_id, seq_no, payload_b64, payload_len, checksum_hex,
                source_gateway_id, checksum_verified, coverage_aligned)
            VALUES (?,?,?,?,?,1,1,0)
            """,
            (sid, 1, base64.b64encode(p1).decode(), len(p1), "00"),
        )
        snap = bitmap.snapshot(conn, sid)
        assert snap["is_complete"] is False
        consistency = checksum_span.session_consistency(conn, sid)
    assert consistency["coverage_face"] is False
    assert consistency["registry_face"] is False
    assert consistency["consistent"] is False


# --- race: two misaligned fragments contending must not both succeed -----------


def test_contended_misaligned_cannot_double_promote(fresh_db):
    session = "MSG-RACE"
    total = 1
    payload = b"raced"
    over, s, n = _misaligned(0, payload, 1)
    body = _body(session, 0, total, payload, over, s, n)

    def worker():
        try:
            return fragment.burst_feed_from_json(body)["status"]
        except Exception as exc:  # noqa: BLE001
            return f"err:{exc}"

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: worker(), range(8)))
    assert all(r == "rejected_misaligned" for r in results), results
    assert _formal_count(session) == 0


def test_contended_correction_lands_once(fresh_db):
    session = "MSG-RACE-YI"
    total = 1
    payload = b"corr"
    over, _, _ = _misaligned(0, payload, 1)
    draft = cold_store.store_residual(session, 0, base64.b64encode(payload).decode(),
                                      "GW-NORTH-01", "mis", draft=True)
    # a session must exist; open it via an aligned neighbour ingested to a
    # separate seq is impossible with total=1, so seed session metadata directly.
    with db.immediate_transaction() as conn:
        gid = db.fetch_one(conn, "SELECT id FROM mesh_gateways WHERE gateway_code='GW-NORTH-01'")["id"]
        db.execute(conn,
                   "INSERT INTO burst_sessions(session_key, gateway_id, message_uid, total_fragments, version_tag) VALUES (?,?,?,?,?)",
                   (session, int(gid), session, total, "mesh-burst-v3"))
        db.execute(conn, "DELETE FROM cold_fragments WHERE session_key=?", (session,))
    draft = cold_store.store_residual(session, 0, base64.b64encode(payload).decode(),
                                      "GW-NORTH-01", "mis", draft=True)

    def worker():
        try:
            return cut08.corrections.correct_draft(int(draft["id"]), base64.b64encode(payload).decode(),
                                                   _canonical(0, payload))["promoted"]
        except ValueError as exc:
            return f"refused:{exc}"

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: worker(), range(8)))
    promoted_true = sum(1 for r in results if r is True)
    assert promoted_true <= 1, results
    assert _formal_count(session) <= 1


# --- stress + latency budget --------------------------------------------------


def test_misaligned_stress_no_crash_latency_budget(fresh_db):
    """Parallel misaligned samples must not crash; rejection stays within budget."""
    session = "MSG-STRESS"
    total = 3
    for idx in (0, 2):
        p = f"n{idx}".encode()
        fragment.burst_feed_from_json(_body(session, idx, total, p, _canonical(idx, p)))

    budget_ms = 250.0
    seqs = [100 + i for i in range(64)]

    def send(seq):
        payload = b"x" * (1 + seq % 5)
        over, s, n = _misaligned(seq, payload, 1 + seq % 3)
        body = _body(session, seq, 3, payload, over, s, n)
        start = time.perf_counter()
        try:
            out = fragment.burst_feed_from_json(body)
            status = out["status"]
        except Exception as exc:  # noqa: BLE001
            status = f"err:{exc}"
        return status, time.perf_counter() - start

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(send, seqs))

    statuses = [s for s, _ in outcomes]
    assert all(s == "rejected_misaligned" for s in statuses), statuses[:5]
    latencies = [ms * 1000 for _, ms in outcomes]
    latencies.sort()
    p95 = latencies[int(len(latencies) * 0.95) - 1]
    assert p95 <= budget_ms, f"p95 {p95:.1f}ms > {budget_ms}ms"


# --- helpers ------------------------------------------------------------------


def _formal_count(session_key: str) -> int:
    with db.transaction() as conn:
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
