# FieldDesk

Offline-first field-service management and proof-of-service for small technical service businesses.

**Repository:** `devjozi/work-item-api` — the existing Work Item API backend foundation. The repository name and commit history are intentionally retained.

It stores work; it does not execute it. There is no worker, scheduler, or queue in this repo.


## Product context: FieldDesk

**FieldDesk** is the approved project/product name for an offline-first Field Service Management and proof-of-service product for small technical service businesses. The initial customer-segment hypothesis is small CCTV, networking and low-voltage installation/maintenance operators in Accra, Ghana. The name is approved for project and portfolio use; this does not imply trademark, company-name, domain or other public brand clearance.

This repository remains `devjozi/work-item-api` and preserves its commit history. It contains the existing Work Item API backend foundation—not the complete FieldDesk product. The canonical product charter and PRD are maintained in the project requirements workspace. Requirements discovery and system design come before feature expansion.

The intended FieldDesk workflow connects customer requests, work orders, technician assignment, field execution, proof of completed work, customer acknowledgement and basic equipment/service history. Offline technician capture and reliable synchronization are central design requirements, not shipped capabilities.

**The FieldDesk product workflows are not implemented in this repository today.** The current code remains the small Work Item API described below: it stores generic work-item records and validates their state transitions. It does not currently provide customer or asset records, technician/mobile workflows, offline capture or synchronization, proof-of-service reports, customer acknowledgement, authentication/tenant isolation, AI-assisted intake, or a FieldDesk production deployment. These are future product/engineering gates, not shipped features.

**Build boundary:** no FieldDesk-specific product features should be added until customer/workflow discovery and the product/system-design gate have produced approved requirements, state models, API contracts, permissions, privacy boundaries and an offline-sync design.


## What it covers

- Create, list, and inspect work items through an HTTP API.
- Allow only defined state changes. Invalid transitions return HTTP 409.
- Keep process liveness separate from database readiness.
- Apply schema changes with Alembic.
- Return consistent API errors with a request ID.
- Run in Docker Compose with the application port published on `127.0.0.1`.
- Back up SQLite using its online backup API and check integrity before restore.
- Run tests, check migrations, build the container, and smoke-test it in GitHub Actions.

## Run locally

Requires Python 3.13 or later.

```sh
make install
make migrate
make run
```

The API listens on [http://127.0.0.1:8000](http://127.0.0.1:8000). `make run` applies migrations before starting the server. The local database is `data/foundation.db`.

Run the checks separately:

```sh
make test
make check
```

`make check` compiles the Python files. It is a syntax check, not a style linter.

## Try the API

Liveness only confirms that the process responds. Readiness also checks the database.

```sh
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
```

Create a work item:

```sh
curl -X POST http://127.0.0.1:8000/v1/work-items \
  -H 'content-type: application/json' \
  -d '{"name":"nightly-backup","payload":{"source":"demo"}}'
```

A new item starts as `pending`. The API accepts these state changes:

| Current state | Allowed next states |
| --- | --- |
| `pending` | `running`, `failed` |
| `running` | `succeeded`, `failed` |
| `failed` | `pending` |
| `succeeded` | None |

A successful item cannot be moved back into work. A failed item can be reset to `pending` for another attempt, but this service does not perform the retry itself.

## Run in a container

```sh
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8000/health/ready
docker compose down
```

Compose keeps the published application port on the local machine. It does not publish a database administration port.

## Backup and restore

For the local database:

```sh
make backup
BACKUP_PATH=backups/foundation-<timestamp>.db make restore
```

Replace the placeholder with the path printed by `make backup`. Restore runs SQLite's `PRAGMA integrity_check` before copying the backup over the configured database file. Stop the service before restoring so it cannot write to the database during the copy.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health/live` | Check the process |
| GET | `/health/ready` | Check database access |
| POST | `/v1/work-items` | Create a work item |
| GET | `/v1/work-items` | List work items |
| GET | `/v1/work-items/{id}` | Get one work item |
| PATCH | `/v1/work-items/{id}/state` | Change its state |

## What's not here

There is no worker, queue, scheduler, authentication layer, or production monitoring setup. The API saves work and enforces its state rules; it does not claim that a job has run just because a record exists.
