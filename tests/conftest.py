import os
from pathlib import Path

import pytest

from backend.fragrelay import db
from backend.fragrelay.seed import bootstrap_database


@pytest.fixture()
def fresh_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test.sqlite"
    monkeypatch.setenv("FRAGRELAY_DB", str(db_file))
    db.reset_database_for_tests()
    bootstrap_database()
    yield db_file