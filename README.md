# Service Operating Foundation

A deliberately small service whose value is in the engineering boundaries around the application rather than in application complexity.

It demonstrates process lifecycle, HTTP boundaries, durable persistence, schema migrations, environment-driven configuration, structured errors, liveness/readiness, container packaging, backup/restore, tests and CI.

## Local

Requires Python 3.13+.

    python -m pip install -r requirements-dev.txt
    make migrate
    make test
    make run

The service listens on http://127.0.0.1:8000.

Health:

    curl http://127.0.0.1:8000/health/live
    curl http://127.0.0.1:8000/health/ready

Create work:

    curl -X POST http://127.0.0.1:8000/v1/work-items -H 'content-type: application/json' -d '{"name":"nightly-backup","payload":{"source":"demo"}}'

State transitions are explicit: pending → running → succeeded|failed, with failed → pending allowed for retry. Successful items are terminal.

## Container

    docker compose up --build -d
    docker compose ps
    curl http://127.0.0.1:8000/health/ready
    docker compose down

The host port is published only on loopback. No database administration port is exposed.

## Recovery

    make backup
    BACKUP_PATH=backups/foundation-<timestamp>.db make restore

Backups use SQLite's online backup API. Restore validates SQLite integrity before replacing the configured database.

## Architecture and operations

See docs/ARCHITECTURE.md, docs/OPERATIONS.md and docs/BUILD-NOTES.md.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health/live | Process liveness |
| GET | /health/ready | Persistence readiness |
| POST | /v1/work-items | Create durable work |
| GET | /v1/work-items | List work |
| GET | /v1/work-items/{id} | Inspect work |
| PATCH | /v1/work-items/{id}/state | Advance state |

## Boundary

The service owns durable work state; it does not execute the work itself. That makes this workload a stable target for later release verification, bounded execution and observability systems.
