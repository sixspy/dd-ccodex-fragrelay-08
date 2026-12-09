"""Registry of fifteen fragment/bitmap cut stubs (POST → pending)."""

from __future__ import annotations

from typing import Any, Callable

from fastapi import APIRouter

from backend.fragrelay.burst.cuts import (
    cut01_seq_wrap,
    cut02_bitmap_false_complete,
    cut03_late_over_formal,
    cut04_duplicate_double_count,
    cut05_total_lt_received,
    cut06_burst_window_timeout,
    cut07_session_wrong_gateway,
    cut08_checksum_misaligned,
    cut09_oversize_payload,
    cut10_version_unregistered,
    cut11_reorder_beyond_window,
    cut12_dual_gateway_contention,
    cut13_journal_half_write,
    cut14_latency_green_bypass,
    cut15_cold_mixed_read_green,
)

CutHandler = Callable[[dict[str, Any]], dict[str, Any]]

CUTS: dict[str, dict[str, Any]] = {
    "cut01": {
        "title": "分片号回绕禁推进拼包窗",
        "module": "cut01_seq_wrap",
        "handler": cut01_seq_wrap.handle,
    },
    "cut02": {
        "title": "位图谎称齐套禁升正式报文",
        "module": "cut02_bitmap_false_complete",
        "handler": cut02_bitmap_false_complete.handle,
    },
    "cut03": {
        "title": "晚到残片顶正式禁覆盖已确认",
        "module": "cut03_late_over_formal",
        "handler": cut03_late_over_formal.handle,
    },
    "cut04": {
        "title": "重复片双计禁双写正式区",
        "module": "cut04_duplicate_double_count",
        "handler": cut04_duplicate_double_count.handle,
    },
    "cut05": {
        "title": "总片数小于已收禁标完整",
        "module": "cut05_total_lt_received",
        "handler": cut05_total_lt_received.handle,
    },
    "cut06": {
        "title": "突发窗超时残片禁并入正式",
        "module": "cut06_burst_window_timeout",
        "handler": cut06_burst_window_timeout.handle,
    },
    "cut07": {
        "title": "会话错绑网关禁拼进他源报文",
        "module": "cut07_session_wrong_gateway",
        "handler": cut07_session_wrong_gateway.handle,
    },
    "cut08": {
        "title": "校验和覆盖错位禁入册",
        "module": "cut08_checksum_misaligned",
        "handler": cut08_checksum_misaligned.handle,
    },
    "cut09": {
        "title": "分片载荷声明过长禁出正式",
        "module": "cut09_oversize_payload",
        "handler": cut09_oversize_payload.handle,
    },
    "cut10": {
        "title": "版本未登记禁升正式报文",
        "module": "cut10_version_unregistered",
        "handler": cut10_version_unregistered.handle,
    },
    "cut11": {
        "title": "空口乱序超窗禁重排入册",
        "module": "cut11_reorder_beyond_window",
        "handler": cut11_reorder_beyond_window.handle,
    },
    "cut12": {
        "title": "双网关同会话争用禁双成",
        "module": "cut12_dual_gateway_contention",
        "handler": cut12_dual_gateway_contention.handle,
    },
    "cut13": {
        "title": "拼包日志半写恢复禁丢位图",
        "module": "cut13_journal_half_write",
        "handler": cut13_journal_half_write.handle,
    },
    "cut14": {
        "title": "空口时延越阈禁标齐套绿",
        "module": "cut14_latency_green_bypass",
        "handler": cut14_latency_green_bypass.handle,
    },
    "cut15": {
        "title": "残片冷库混读正式禁假绿",
        "module": "cut15_cold_mixed_read_green",
        "handler": cut15_cold_mixed_read_green.handle,
    },
}


def mount_cut_routes(router: APIRouter) -> None:
    for cut_id, meta in CUTS.items():
        handler: CutHandler = meta["handler"]

        def _make(h: CutHandler, cid: str, title: str):
            async def endpoint(body: dict | None = None):
                payload = body or {}
                result = h(payload)
                return {"cut": cid, "title": title, **result}

            return endpoint

        router.add_api_route(
            f"/cuts/{cut_id}",
            _make(handler, cut_id, str(meta["title"])),
            methods=["POST"],
            name=f"cut_{cut_id}",
        )


def list_cuts() -> list[dict[str, Any]]:
    return [{"id": k, "title": v["title"], "module": v["module"]} for k, v in CUTS.items()]