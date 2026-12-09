"""Cut stub: 拼包日志半写."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut13_journal_half_write",
        "note": "拼包日志半写 空桩，尚未接入主写路径",
        "received": payload,
    }
