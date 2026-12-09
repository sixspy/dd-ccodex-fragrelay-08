"""Binary-ish mesh burst frame notes and validators (fragment+b_BITMAP only)."""

from __future__ import annotations

import base64
import struct
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class WireHeader:
    magic: int
    session_id_hint: int
    seq_no: int
    total_frags: int
    payload_len: int

    @classmethod
    def unpack(cls, blob: bytes) -> "WireHeader":
        if len(blob) < 16:
            raise ValueError("帧头过短")
        magic, sid, seq, total, plen = struct.unpack(">HHHHH", blob[:10])
        if magic != 0xF1AE:
            raise ValueError("魔数不匹配")
        return cls(magic, sid, seq, total, plen)

    def pack(self) -> bytes:
        return struct.pack(
            ">HHHHH",
            self.magic,
            self.session_id_hint,
            self.seq_no,
            self.total_frags,
            self.payload_len,
        )


def b64_payload(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode()


def decode_payload(b64: str) -> str:
    return base64.b64decode(b64.encode()).decode("utf-8", errors="replace")


def validate_seq_window(seq_no: int, total: int, seq_wrap: int) -> None:
    if total < 1:
        raise ValueError("总片数必须为正")
    if seq_no < 0 or seq_no >= total:
        raise ValueError("序号不在报文范围内")
    if seq_no >= seq_wrap:
        raise ValueError("分片号触及回绕边界")


def reorder_within_window(received: Iterable[int], window: int) -> list[int]:
    items = sorted(set(received))
    if not items:
        return []
    low = items[0]
    return [x for x in items if x - low <= window]


def describe_bitmap_hex(mask_hex: str, total: int) -> dict:
    raw = bytes.fromhex(mask_hex) if mask_hex else b""
    missing = []
    for seq in range(total):
        byte_index = seq // 8
        bit_index = seq % 8
        if byte_index >= len(raw) or not (raw[byte_index] & (1 << bit_index)):
            missing.append(seq)
    return {"total": total, "missing": missing, "have": total - len(missing)}


def chunk_message(text: str, chunk_size: int = 24) -> list[str]:
    return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)] or [""]