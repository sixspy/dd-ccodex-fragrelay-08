import base64
import hashlib

import pytest

from backend.fragrelay.burst import fragment
from backend.fragrelay.relay import promoter


def _checksum(seq: int, text: str) -> str:
    raw = text.encode()
    h = hashlib.sha256()
    h.update(str(seq).encode())
    h.update(raw)
    return h.hexdigest()


def test_simulate_burst_promotes_formal(fresh_db):
    chunks = ["甲", "乙", "丙"]
    fragment.simulate_burst("MSG-T-1", "GW-NORTH-01", "mesh-burst-v3", chunks)
    formal = promoter.get_formal_by_uid("MSG-T-1")
    assert formal is not None
    assert formal["body_text"] == "甲乙丙"


def test_duplicate_fragment_status(fresh_db):
    text = "重复片"
    b64 = base64.b64encode(text.encode()).decode()
    body = {
        "session_key": "MSG-DUP",
        "seq_no": 0,
        "total": 1,
        "payload_b64": b64,
        "checksum_hex": _checksum(0, text),
        "gateway_code": "GW-NORTH-01",
        "version_tag": "mesh-burst-v3",
    }
    r1 = fragment.burst_feed_from_json(body)
    assert r1["status"] == "accepted"
    r2 = fragment.burst_feed_from_json(body)
    assert r2["status"] == "duplicate"


def test_bad_checksum_rejected(fresh_db):
    b64 = base64.b64encode(b"x").decode()
    body = {
        "session_key": "MSG-BAD",
        "seq_no": 0,
        "total": 1,
        "payload_b64": b64,
        "checksum_hex": "00" * 64,
        "gateway_code": "GW-NORTH-01",
        "version_tag": "mesh-burst-v3",
    }
    with pytest.raises(ValueError):
        fragment.burst_feed_from_json(body)