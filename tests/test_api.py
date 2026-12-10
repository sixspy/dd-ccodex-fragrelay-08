import os

import pytest
from fastapi.testclient import TestClient

from backend.fragrelay import db
from backend.fragrelay.app import app
from backend.fragrelay.seed import bootstrap_database


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FRAGRELAY_DB", str(tmp_path / "api.sqlite"))
    db.reset_database_for_tests()
    bootstrap_database()
    return TestClient(app)


def _login(client: TestClient) -> str:
    res = client.post("/api/auth/login", json={"username": "mesh01", "password": "mesh01"})
    assert res.status_code == 200
    return res.json()["token"]


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_login_failure(client):
    assert client.post("/api/auth/login", json={"username": "x", "password": "y"}).status_code == 401


def test_formal_list_after_seed(client):
    token = _login(client)
    res = client.get("/api/formal/messages", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    rows = res.json()
    assert any(r["message_uid"] == "MSG-SEED-001" for r in rows)


def test_cut_pending(client):
    token = _login(client)
    res = client.post("/api/cuts/cut02", json={"probe": True}, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "pending"


def test_cut08_active_exercise(client):
    token = _login(client)
    res = client.post(
        "/api/cuts/cut08",
        json={"policy": "jia", "session_key": "API-CUT08"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "active"
    ex = body["exercise"]
    assert ex["formal_delta"] == 0
    assert ex["faces"]["consistent"] is True
    assert ex["reject_latency"]["no_crash"] is True


def test_cut_other_still_pending(client):
    token = _login(client)
    res = client.post("/api/cuts/cut07", json={}, headers={"Authorization": f"Bearer {token}"})
    assert res.json()["status"] == "pending"


def test_console_snapshot(client):
    token = _login(client)
    res = client.get("/api/console/snapshot", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert "gateways" in body
    assert body["formal_messages"] >= 1


def test_index_html(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "FragRelay" in res.text