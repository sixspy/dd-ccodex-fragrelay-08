"""Cut stub: 会话错绑网关."""

from __future__ import annotations

from typing import Any


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "pending",
        "cut": "cut07_session_wrong_gateway",
        "note": "会话错绑网关 空桩，尚未接入主写路径",
        "received": payload,
    }
