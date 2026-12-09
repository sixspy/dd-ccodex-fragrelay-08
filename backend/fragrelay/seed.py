"""Load fixtures into SQLite on cold start."""

from __future__ import annotations

import json
from pathlib import Path

from backend.fragrelay import auth, db
from backend.fragrelay.airperf import sampler
from backend.fragrelay.burst import fragment
from backend.fragrelay.coldfrag import store as cold_store

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def load_json(name: str):
    path = FIXTURES / name
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def bootstrap_database() -> None:
    db.init_schema()
    auth.ensure_operator("mesh01", "mesh01", "应急网格一号台")
    with db.transaction() as conn:
        if db.fetch_one(conn, "SELECT id FROM mesh_gateways LIMIT 1"):
            return

    gateways = load_json("gateways.json") or []
    versions = load_json("protocol_versions.json") or []
    demo_burst = load_json("demo_burst.json")

    with db.transaction() as conn:
        for gw in gateways:
            db.execute(
                conn,
                """
                INSERT INTO mesh_gateways(gateway_code, callsign, sector, air_mac, last_heartbeat)
                VALUES (?,?,?,?,datetime('now'))
                """,
                (gw["gateway_code"], gw["callsign"], gw["sector"], gw["air_mac"]),
            )
        for ver in versions:
            db.execute(
                conn,
                """
                INSERT INTO protocol_versions(version_tag, checksum_algo, max_payload_bytes, seq_wrap, is_promotable)
                VALUES (?,?,?,?,?)
                """,
                (
                    ver["version_tag"],
                    ver["checksum_algo"],
                    ver["max_payload_bytes"],
                    ver.get("seq_wrap", 65536),
                    int(ver.get("is_promotable", 1)),
                ),
            )

    if demo_burst:
        fragment.simulate_burst(
            demo_burst["session_key"],
            demo_burst["gateway_code"],
            demo_burst["version_tag"],
            demo_burst["chunks"],
        )

    residuals = load_json("cold_residuals.json") or []
    for item in residuals:
        cold_store.store_residual(
            item["session_key"],
            int(item["seq_no"]),
            item["payload_b64"],
            item["gateway_code"],
            item.get("reason", "seed"),
        )

    latency = load_json("air_latency_seed.json") or []
    for row in latency:
        with db.transaction() as conn:
            gw = db.fetch_one(conn, "SELECT id FROM mesh_gateways WHERE gateway_code=?", (row["gateway_code"],))
            if gw:
                sampler.record_sample(int(gw["id"]), float(row["sample_ms"]), note=row.get("note"))