"""Cut stub: 分片载荷过长."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut09_oversize_payload",
        "note": "分片载荷过长 空桩，尚未接入主写路径",
        "received": payload,
    }
