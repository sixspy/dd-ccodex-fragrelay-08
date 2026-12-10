"""Checksum coverage span alignment for burst fragments (cut08).

The registered checksum algorithm covers ``seq_no || payload`` exactly, ending
at the declared payload boundary.  A fragment whose declared checksum span
differs from its payload boundary is *misaligned*: the checksum covers bytes
outside the payload (overflow) or stops short of it (underflow).

Misaligned spans must never enter the formal registry, must never set a
completeness bit, and the assembly preview must not report checksum success.
"""

from __future__ import annotations

import base64
import hashlib
import sqlite3
from dataclasses import dataclass
from typing import Any

from backend.fragrelay import db

ALIGNED = "aligned"
MISALIGNED = "misaligned"


@dataclass(frozen=True)
class SpanCheck:
    kind: str
    seq_no: int
    payload_len: int
    span_start: int
    span_len: int
    span_end: int
    matched: bool
    computed_checksum: str
    offer_checksum: str
    overflow_bytes: int
    underflow_bytes: int
    message: str

    @property
    def coverage_aligned(self) -> bool:
        return self.kind == ALIGNED

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "coverage_aligned": self.coverage_aligned,
            "seq_no": self.seq_no,
            "payload_len": self.payload_len,
            "declared_boundary": {"start": 0, "end": self.payload_len},
            "checksum_covered": {"start": self.span_start, "end": self.span_end},
            "overflow_bytes": self.overflow_bytes,
            "underflow_bytes": self.underflow_bytes,
            "checksum_matches_payload": self.matched,
            "computed_checksum": self.computed_checksum,
            "message": self.message,
        }


def canonical_span(seq_no: int, payload: bytes) -> bytes:
    return str(seq_no).encode() + payload


def compute_checksum(seq_no: int, payload: bytes) -> str:
    return hashlib.sha256(canonical_span(seq_no, payload)).hexdigest()


def checksum_over_extended_span(
    seq_no: int, payload: bytes, extend: int = 1, pad: bytes = b"\x00"
) -> str:
    """Test-vector helper: hash the canonical span plus ``extend`` trailing bytes.

    Models a sender whose checksum covered bytes past the payload boundary.
    """
    if extend < 0:
        raise ValueError("extend 必须非负")
    body = canonical_span(seq_no, payload) + pad * extend
    return hashlib.sha256(body).hexdigest()


def checksum_over_short_span(seq_no: int, payload: bytes, short: int = 1) -> str:
    """Test-vector helper: hash the canonical span minus ``short`` trailing bytes."""
    if short < 1 or short > len(payload):
        raise ValueError("short 超出载荷长度")
    body = canonical_span(seq_no, payload)[: -short]
    return hashlib.sha256(body).hexdigest()


def inspect_span(
    seq_no: int,
    payload: bytes,
    checksum_hex: str,
    span_start: int | None = None,
    span_len: int | None = None,
) -> SpanCheck:
    """Decide whether a fragment's checksum spans its declared payload boundary.

    The sender declares the covered window with ``span_start``/``span_len`` in
    payload-byte coordinates.  Omitting both means the canonical span.  Any
    declared window with ``start != 0`` or ``len != payload_len`` is misaligned.
    """
    payload_len = len(payload)
    start = 0 if span_start is None else int(span_start)
    length = payload_len if span_len is None else int(span_len)
    end = start + length
    offered = checksum_hex.lower()
    computed = compute_checksum(seq_no, payload)
    matched = offered == computed
    aligned = start == 0 and length == payload_len

    overflow = max(0, end - payload_len)
    underflow = (
        0
        if aligned
        else max(0, min(start, payload_len)) + max(0, payload_len - max(end, 0))
    )

    if aligned and matched:
        message = "校验覆盖与载荷边界一致"
    elif aligned:
        message = "校验覆盖对齐但校验值不匹配"
    else:
        message = (
            f"校验覆盖错位：载荷边界 [0,{payload_len})，校验覆盖 [{start},{end})；"
            f"多盖 {overflow} 字节，少盖 {underflow} 字节"
        )
        if not matched:
            message += "；校验值也不匹配载荷"
    return SpanCheck(
        kind=ALIGNED if aligned else MISALIGNED,
        seq_no=seq_no,
        payload_len=payload_len,
        span_start=start,
        span_len=length,
        span_end=end,
        matched=matched,
        computed_checksum=computed,
        offer_checksum=offered,
        overflow_bytes=overflow,
        underflow_bytes=underflow,
        message=message,
    )


def correction_digest(payload_b64: str) -> str:
    raw = base64.b64decode(payload_b64.encode())
    return hashlib.sha256(raw).hexdigest()


def quarantine_reason(check: SpanCheck) -> str:
    return f"checksum_coverage_misaligned:{check.span_start}:{check.span_end}"


def session_consistency(conn: sqlite3.Connection, session_id: int) -> dict[str, Any]:
    """Single source of truth across the three faces that can go falsely green.

    All three faces are derived from the same ingress rows and preview row in
    one read, so they can never disagree about whether a misaligned span was
    admitted:

    - coverage face: any accepted row with coverage_aligned=0/checksum_verified=0
    - registry face: a formal message may exist only when coverage holds
    - preview face: the preview's checksum-pass marker may be set only when
      coverage holds (raw marker exposed separately to detect false green)
    """
    frag = db.fetch_one(
        conn,
        """
        SELECT COUNT(*) AS total,
               COALESCE(SUM(CASE WHEN coverage_aligned=0 OR checksum_verified=0 THEN 1 ELSE 0 END), 0) AS bad
        FROM fragment_ingress WHERE session_id=?
        """,
        (session_id,),
    )
    total = int(frag["total"]) if frag else 0
    bad = int(frag["bad"]) if frag else 0
    rejected = db.fetch_one(
        conn,
        "SELECT COUNT(*) AS c FROM reassembly_journal WHERE session_id=? AND event_code='fragment_rejected_misaligned'",
        (session_id,),
    )
    preview = db.fetch_one(
        conn, "SELECT * FROM reassembly_preview WHERE session_id=?", (session_id,)
    )
    formal = db.fetch_one(
        conn, "SELECT COUNT(*) AS c FROM formal_messages WHERE session_id=?", (session_id,)
    )
    formal_count = int(formal["c"]) if formal else 0
    coverage_face = bad == 0
    raw_preview_marker = bool(
        preview
        and int(preview["checksum_all_ok"]) == 1
        and int(preview["coverage_aligned"]) == 1
    )
    preview_face = raw_preview_marker and coverage_face
    # The registry face is the claim "no formal message rests on an invalid
    # span", i.e. alignment holds.  A formal message present while alignment
    # fails is a false green under either ordering.
    registry_face = coverage_face
    false_green: list[str] = []
    if not coverage_face:
        if raw_preview_marker:
            false_green.append("preview_pass_marker")
        if formal_count > 0:
            false_green.append("formal_count")
    return {
        "session_id": session_id,
        "fragments": total,
        "invalid_fragments": bad,
        "misaligned_rejections": int(rejected["c"]) if rejected else 0,
        "coverage_face": coverage_face,
        "preview_face": preview_face,
        "registry_face": registry_face,
        "preview_stored_marker": raw_preview_marker,
        "formal_messages": formal_count,
        "false_green_faces": false_green,
        "consistent": coverage_face == preview_face == registry_face and not false_green,
    }
