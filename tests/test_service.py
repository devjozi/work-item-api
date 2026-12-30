from pathlib import Path
import sqlite3
import sys

from app.db import engine
from scripts.backup import main as backup_main
from scripts.restore import main as restore_main


def test_health(client):
    assert client.get("/health/live").json() == {"status": "live"}
    assert client.get("/health/ready").json() == {"status": "ready"}


def test_job_lifecycle(client):
    created = client.post(
        "/v1/work-items",
        json={"name": "nightly-backup", "payload": {"source": "demo"}},
    )
    assert created.status_code == 201
    job_id = created.json()["id"]
    assert client.patch(
        f"/v1/work-items/{job_id}/state",
        json={"state": "running"},
    ).status_code == 200
    done = client.patch(
        f"/v1/work-items/{job_id}/state",
        json={"state": "succeeded"},
    )
    assert done.status_code == 200
    assert done.json()["state"] == "succeeded"



def test_legacy_work_item_route_remains_compatible(client):
    created = client.post("/v1/work-items", json={"name": "legacy-client"})
    assert created.status_code == 201
    assert created.json()["name"] == "legacy-client"

def test_invalid_job_transition_is_structured(client):
    job_id = client.post(
        "/v1/work-items",
        json={"name": "bad-transition"},
    ).json()["id"]
    response = client.patch(
        f"/v1/work-items/{job_id}/state",
        json={"state": "succeeded"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "invalid_state_transition"
    assert response.headers["X-Request-ID"] == response.json()["error"]["request_id"]


def test_missing_job_is_structured(client):
    response = client.get(
        "/v1/work-items/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "job_not_found"


def test_backup_and_restore_round_trip(client, monkeypatch):
    created = client.post(
        "/v1/work-items",
        json={"name": "recovery-drill"},
    )
    assert created.status_code == 201

    backup_main()
    backups = sorted(Path("backups").glob("foundation-*.db"))
    assert backups

    with sqlite3.connect(backups[-1]) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert (
            db.execute(
                "SELECT COUNT(*) FROM jobs WHERE name = ?",
                ("recovery-drill",),
            ).fetchone()[0]
            == 1
        )

    engine.dispose()
    Path("data/test.db").unlink()
    monkeypatch.setattr(sys, "argv", ["restore", str(backups[-1])])
    restore_main()

    with sqlite3.connect("data/test.db") as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert (
            db.execute(
                "SELECT COUNT(*) FROM jobs WHERE name = ?",
                ("recovery-drill",),
            ).fetchone()[0]
            == 1
        )
