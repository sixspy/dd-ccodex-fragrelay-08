"""Cut stub: 校验和覆盖错位."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut08_checksum_misaligned",
        "note": "校验和覆盖错位 空桩，尚未接入主写路径",
        "received": payload,
    }
