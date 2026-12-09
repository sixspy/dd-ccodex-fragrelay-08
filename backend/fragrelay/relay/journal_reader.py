"""Read reassembly journal for preview board."""

from __future__ import annotations

import json
from typing import Any

from backend.fragrelay import db


def list_events(session_id: int | None = None, limit: int = 80) -> list[dict[str, Any]]:
    with db.transaction() as conn:
        if session_id is None:
            rows = db.fetch_all(
                conn,
                """
                SELECT j.*, s.session_key FROM reassembly_journal j
                JOIN burst_sessions s ON s.id = j.session_id
                ORDER BY j.id DESC LIMIT ?
                """,
                (limit,),
            )
        else:
            rows = db.fetch_all(
                conn,
                "SELECT * FROM reassembly_journal WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, limit),
            )
        out = []
        for row in rows:
            item = db.row_to_dict(row) or {}
            try:
                item["detail"] = json.loads(row["detail_json"])
            except (json.JSONDecodeError, TypeError):
                item["detail"] = {}
            out.append(item)
        return out