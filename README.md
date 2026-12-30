# FieldDesk

**Field service management for small technical service teams.**

FieldDesk is a product direction for helping technical service businesses manage service requests, work orders, technician assignments, and evidence that work was completed. The longer-term direction includes dependable field workflows when connectivity is unreliable. Offline capture and synchronization are not implemented yet.

**Repository:** `devjozi/work-item-api`. This repository contains an early FieldDesk backend foundation, not the complete FieldDesk product. Its existing repository name and commit history are retained.

## What this repository implements

The current service is a small FastAPI API for job records. It can:

- Create, list, and retrieve job records.
- Validate job state changes and reject invalid transitions with HTTP 409.
- Distinguish process liveness from database readiness.
- Persist data with SQLAlchemy and SQLite, with schema migrations managed by Alembic.
- Create and restore SQLite backups using the provided scripts.
- Run tests, check migrations, build a container, and perform a container smoke test in GitHub Actions.

A job's state is stored data. The API does not execute the underlying work, schedule it, or retry it. A record marked `running` or `succeeded` does not mean this service performed a job.

## Product direction and current limits

FieldDesk uses distinct domain terms: a **Service Request** is what the customer asks for; a **Work Order** is the authorised service engagement; a **Job** is the piece of work being tracked; and a **Task** is an individual activity within a job. The current API implements only the generic Job record and its state. It does not yet implement the other domain entities or their workflows.

The intended FieldDesk workflow is to connect service requests and work orders with technician coordination, job progress, and proof of completed work.

The following product capabilities are not implemented in this repository:

- Customer, site, and equipment records.
- Technician assignment, dispatch, or a mobile field application.
- Offline work capture and synchronization.
- Proof-of-service reports or customer acknowledgement.
- User authentication or organisation-level data isolation.
- A background worker, queue, or scheduler.

The current code should therefore be assessed as a small backend foundation, not as a working field-service management application.

## Architecture

The current request path is:

```text
HTTP client → FastAPI route → domain function → SQLAlchemy session → SQLite
```

The API layer handles HTTP validation and error responses. Domain functions implement job operations and state-transition rules.

See [Architecture](docs/ARCHITECTURE.md), [Engineering decisions](docs/ENGINEERING-DECISIONS.md), and [Operations](docs/OPERATIONS.md) for details about the implementation that exists today.

## Run locally

Requires Python 3.13 or later.

```sh
make install
make migrate
make run
```

The API listens on [http://127.0.0.1:8000](http://127.0.0.1:8000). The local database defaults to `data/foundation.db`.

Run the existing checks:

```sh
make test
make check
```

`make check` compiles the Python files. It is a syntax check, not a style linter.

## Try the API

Liveness checks whether the process responds. Readiness also checks database access.

```sh
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
```

Create a job record:

```sh
curl -X POST http://127.0.0.1:8000/v1/jobs \
  -H 'content-type: application/json' \
  -d '{"name":"nightly-backup","payload":{"source":"demo"}}'
```

A new job starts as `pending`. The API permits these transitions:

| Current state | Allowed next states |
| --- | --- |
| `pending` | `running`, `failed` |
| `running` | `succeeded`, `failed` |
| `failed` | `pending` |
| `succeeded` | None |

A successful job cannot be moved back into work. A failed job can be reset to `pending`, but the service does not perform a retry.

## Run in a container

```sh
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8000/health/ready
docker compose down
```

Compose publishes the application port on the host's loopback address. It does not publish a database administration port.

For backup and restore instructions, including the restore safety procedure, see [Operations](docs/OPERATIONS.md).

## API reference

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health/live` | Check the process |
| GET | `/health/ready` | Check database access |
| POST | `/v1/jobs` | Create a job |
| GET | `/v1/jobs` | List job records |
| GET | `/v1/jobs/{id}` | Get one job |
| PATCH | `/v1/jobs/{id}/state` | Change its state |

The former `/v1/work-items` route family remains available as a hidden, deprecated compatibility alias. New clients should use `/v1/jobs`.

## Project status

This repository demonstrates a runnable API foundation and its supporting tests, migrations, container setup, and recovery scripts. The broader FieldDesk workflows described above remain product direction; they should not be mistaken for shipped functionality.
