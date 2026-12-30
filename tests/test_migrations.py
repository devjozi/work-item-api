"""Verify the work_items-to-jobs migration preserves existing records."""
import sqlite3

from alembic import command
from alembic.config import Config

from app.config import get_settings


def test_rename_migration_preserves_existing_job_data(tmp_path, monkeypatch):
    database = tmp_path / "existing.db"
    monkeypatch.setenv("FOUNDATION_DATABASE_URL", f"sqlite:///{database.as_posix()}")
    get_settings.cache_clear()
    config = Config("alembic.ini")

    try:
        command.upgrade(config, "0001_create_work_items")
        with sqlite3.connect(database) as db:
            db.execute(
                """
                INSERT INTO work_items
                    (id, name, state, payload, error_message, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "existing-job-id", "legacy-record", "PENDING",
                    '{"source":"migration-test"}', None,
                    "2026-01-01 00:00:00", "2026-01-01 00:00:00",
                ),
            )
            db.commit()
        command.upgrade(config, "head")
        with sqlite3.connect(database) as db:
            record = db.execute(
                "SELECT id, name, state, payload FROM jobs WHERE id = ?",
                ("existing-job-id",),
            ).fetchone()
            assert record == (
                "existing-job-id", "legacy-record", "PENDING",
                '{"source":"migration-test"}',
            )
            assert db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='work_items'"
            ).fetchone() is None
    finally:
        get_settings.cache_clear()
