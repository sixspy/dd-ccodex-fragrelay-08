"""Cut stub: 总片数小于已收."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut05_total_lt_received",
        "note": "总片数小于已收 空桩，尚未接入主写路径",
        "received": payload,
    }
