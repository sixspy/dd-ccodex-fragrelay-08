"""Operator authentication for mesh console."""

from __future__ import annotations

import hashlib
import secrets
from typing import Any

from fastapi import HTTPException, status

from backend.fragrelay import db

SESSION_COOKIE = "fragrelay_sess"
_ACTIVE_TOKENS: dict[str, str] = {}


def _hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{password}".encode()).hexdigest()
    return f"{salt}${digest}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    check = hashlib.sha256(f"{salt}:{password}".encode()).hexdigest()
    return secrets.compare_digest(check, digest)


def ensure_operator(username: str, password: str, display_name: str) -> None:
    with db.transaction() as conn:
        row = db.fetch_one(conn, "SELECT id FROM operators WHERE username=?", (username,))
        if row:
            return
        db.execute(
            conn,
            "INSERT INTO operators(username, password_hash, display_name) VALUES (?,?,?)",
            (username, _hash_password(password), display_name),
        )


def authenticate(username: str, password: str) -> dict[str, Any] | None:
    with db.transaction() as conn:
        row = db.fetch_one(
            conn,
            "SELECT id, username, display_name, role, password_hash FROM operators WHERE username=?",
            (username,),
        )
        if not row:
            return None
        if not verify_password(row["password_hash"], password):
            return None
        token = secrets.token_urlsafe(24)
        _ACTIVE_TOKENS[token] = username
        return {
            "token": token,
            "username": row["username"],
            "display_name": row["display_name"],
            "role": row["role"],
        }


def resolve_token(token: str | None) -> dict[str, Any]:
    if not token or token not in _ACTIVE_TOKENS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录或会话失效")
    username = _ACTIVE_TOKENS[token]
    with db.transaction() as conn:
        row = db.fetch_one(
            conn,
            "SELECT id, username, display_name, role FROM operators WHERE username=?",
            (username,),
        )
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="操作员不存在")
        return db.row_to_dict(row) or {}


def logout_token(token: str | None) -> None:
    if token and token in _ACTIVE_TOKENS:
        del _ACTIVE_TOKENS[token]


def require_mesh_operator(token: str | None) -> dict[str, Any]:
    op = resolve_token(token)
    if op.get("role") not in ("mesh_op", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="权限不足")
    return op