"""Extended gateway registry queries."""

from __future__ import annotations

from typing import Any

from backend.fragrelay import db
from backend.fragrelay.airperf import sampler


def gateway_dashboard() -> list[dict[str, Any]]:
    with db.transaction() as conn:
        rows = db.fetch_all(conn, "SELECT * FROM mesh_gateways ORDER BY gateway_code")
        result = []
        for row in rows:
            gid = int(row["id"])
            open_sess = db.fetch_one(
                conn,
                "SELECT COUNT(*) AS c FROM burst_sessions WHERE gateway_id=? AND state='open'",
                (gid,),
            )
            formal = db.fetch_one(
                conn,
                "SELECT COUNT(*) AS c FROM formal_messages WHERE gateway_id=?",
                (gid,),
            )
            item = db.row_to_dict(row) or {}
            item["open_sessions"] = int(open_sess["c"]) if open_sess else 0
            item["formal_count"] = int(formal["c"]) if formal else 0
            item["latency"] = sampler.gateway_latency_stats(gid)
            result.append(item)
        return result


def find_gateway(code: str) -> dict[str, Any] | None:
    with db.transaction() as conn:
        row = db.fetch_one(conn, "SELECT * FROM mesh_gateways WHERE gateway_code=?", (code,))
        return db.row_to_dict(row)