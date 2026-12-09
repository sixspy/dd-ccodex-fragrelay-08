"""Cut stub: 晚到残片顶正式."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut03_late_over_formal",
        "note": "晚到残片顶正式 空桩，尚未接入主写路径",
        "received": payload,
    }
