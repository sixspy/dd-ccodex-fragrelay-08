"""Cut stub: 乱序超窗."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut11_reorder_beyond_window",
        "note": "乱序超窗 空桩，尚未接入主写路径",
        "received": payload,
    }
