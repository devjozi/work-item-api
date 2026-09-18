import os
from pathlib import Path

DB_PATH = Path("data/test.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

if DB_PATH.exists():
    DB_PATH.unlink()

os.environ["FOUNDATION_DATABASE_URL"] = f"sqlite:///{DB_PATH.as_posix()}"

from alembic import command
from alembic.config import Config

command.upgrade(Config("alembic.ini"), "head")

from fastapi.testclient import TestClient

from app.main import app

import pytest


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client
