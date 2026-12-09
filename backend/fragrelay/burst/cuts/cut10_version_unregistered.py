"""Cut stub: 版本未登记."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut10_version_unregistered",
        "note": "版本未登记 空桩，尚未接入主写路径",
        "received": payload,
    }
