"""REST API for FragRelay mesh console."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from backend.fragrelay import auth
from backend.fragrelay.airperf import sampler
from backend.fragrelay.burst import bitmap, fragment
from backend.fragrelay.coldfrag import store as cold_store
from backend.fragrelay.mesh import sessions as mesh_sessions
from backend.fragrelay.console_catalog import build_home_snapshot, describe_session_state
from backend.fragrelay.relay import journal_reader, promoter

router = APIRouter(prefix="/api", tags=["fragrelay"])


class LoginBody(BaseModel):
    username: str
    password: str


class BurstIngestBody(BaseModel):
    session_key: str
    seq_no: int
    total: int
    payload_b64: str
    checksum_hex: str
    gateway_code: str
    version_tag: str
    checksum_span_start: int | None = None
    checksum_span_len: int | None = None


class ColdStoreBody(BaseModel):
    session_key: str
    seq_no: int
    payload_b64: str
    gateway_code: str
    reason: str = "manual_residual"
    draft: bool = False


class ColdCorrectBody(BaseModel):
    payload_b64: str
    checksum_hex: str
    version_tag: str = "mesh-burst-v3"
    gateway_code: str | None = None


class LatencyBody(BaseModel):
    gateway_code: str
    sample_ms: float
    session_key: str | None = None
    note: str | None = None


def _token(hdr: str | None) -> str | None:
    if not hdr:
        return None
    if hdr.lower().startswith("bearer "):
        return hdr.split(" ", 1)[1].strip()
    return hdr.strip()


@router.get("/health")
def health() -> dict[str, str]:
    return {"service": "fragrelay", "status": "ok"}


@router.post("/auth/login")
def login(body: LoginBody) -> dict[str, Any]:
    result = auth.authenticate(body.username, body.password)
    if not result:
        raise HTTPException(status_code=401, detail="用户名或口令错误")
    return result


@router.post("/auth/logout")
def logout(authorization: str | None = Header(default=None)) -> dict[str, str]:
    auth.logout_token(_token(authorization))
    return {"status": "logged_out"}


@router.get("/mesh/gateways")
def gateways(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    return mesh_sessions.gateway_directory()


@router.get("/mesh/sessions/open")
def open_sessions(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    return mesh_sessions.list_open_sessions()


@router.post("/burst/ingest")
def burst_ingest(body: BurstIngestBody, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    try:
        return fragment.burst_feed_from_json(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/burst/recent")
def recent_fragments(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    return fragment.list_recent_fragments()


@router.get("/preview/{session_key}")
def preview_session(session_key: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    try:
        return fragment.preview_session_detail(session_key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/preview/{session_key}/consistency")
def preview_consistency(session_key: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    from backend.fragrelay import db
    from backend.fragrelay.burst import checksum_span

    with db.transaction() as conn:
        sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (session_key,))
        if not sess:
            raise HTTPException(status_code=404, detail="会话不存在")
        return checksum_span.session_consistency(conn, int(sess["id"]))


@router.get("/bitmap/board")
def bitmap_board(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    from backend.fragrelay import db

    with db.transaction() as conn:
        return bitmap.bitmap_summary_for_board(conn)


@router.get("/formal/messages")
def formal_messages(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    return promoter.list_formal_messages()


@router.get("/cold/list")
def cold_list(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    return {"items": cold_store.list_cold(), "summary": cold_store.cold_summary()}


@router.post("/cold/store")
def cold_store_api(body: ColdStoreBody, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    return cold_store.store_residual(
        body.session_key,
        body.seq_no,
        body.payload_b64,
        body.gateway_code,
        body.reason,
        draft=body.draft,
    )


@router.get("/cold/drafts")
def cold_drafts(
    session_key: str | None = None, authorization: str | None = Header(default=None)
) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    return {"items": cold_store.list_drafts(session_key)}


@router.post("/cold/correct/{cold_id}")
def cold_correct(
    cold_id: int,
    body: ColdCorrectBody,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    """Confirm a correction for a quarantined draft, then ingest once.

    The quarantined draft itself is never promoted: only the corrected payload
    with a boundary-aligned checksum enters the burst session.
    """
    auth.require_mesh_operator(_token(authorization))
    from backend.fragrelay.relay import corrections

    try:
        return corrections.correct_draft(
            cold_id,
            body.payload_b64,
            body.checksum_hex,
            version_tag=body.version_tag,
            gateway_code=body.gateway_code,
        )
    except ValueError as exc:
        status_code = 409 if "二次入账" in str(exc) else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@router.get("/airperf/board")
def air_board(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    return sampler.board_rows()


@router.get("/console/snapshot")
def console_snapshot(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    return build_home_snapshot()


@router.get("/console/session/{session_key}")
def console_session(session_key: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    return describe_session_state(session_key)


@router.get("/journal/recent")
def journal_recent(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    auth.require_mesh_operator(_token(authorization))
    return journal_reader.list_events()


@router.post("/airperf/sample")
def air_sample(body: LatencyBody, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    auth.require_mesh_operator(_token(authorization))
    from backend.fragrelay import db

    with db.transaction() as conn:
        gw = db.fetch_one(conn, "SELECT id FROM mesh_gateways WHERE gateway_code=?", (body.gateway_code,))
        if not gw:
            raise HTTPException(status_code=404, detail="网关不存在")
        session_id = None
        if body.session_key:
            sess = db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (body.session_key,))
            session_id = int(sess["id"]) if sess else None
        return sampler.record_sample(int(gw["id"]), body.sample_ms, session_id=session_id, note=body.note)