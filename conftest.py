import os

import pytest
import sqlalchemy as s
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

import db
import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    url = os.getenv("TEST_DATABASE_URL")
    engine = s.create_engine(url or "sqlite:///" + str(tmp_path / "test.db"))
    if url:
        # Only for a disposable database. Everything in it is removed.
        with engine.begin() as c:
            c.execute(s.text("DROP SCHEMA public CASCADE"))
            c.execute(s.text("CREATE SCHEMA public"))
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setenv("REGISTRATION", "open")
    monkeypatch.setenv("RESEARCH", "off")
    command.upgrade(Config("alembic.ini"), "head")
    main.limit.reset()
    with TestClient(
        main.app, base_url="https://testserver", headers={"x-rigscope": "1"}
    ) as client:
        yield client
    engine.dispose()
