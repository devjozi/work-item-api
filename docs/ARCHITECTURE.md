# FieldDesk backend architecture

> **Scope:** This document describes the implementation in this repository today. It is not a design specification for the complete FieldDesk product.

## Request path

An HTTP request reaches FastAPI, which calls a domain function. The function reads or writes through a SQLAlchemy session; the configured default database is SQLite.

```text
Client → FastAPI route → domain function → SQLAlchemy → SQLite
```

The domain functions handle job creation, lookup, listing, and state changes. The API layer turns expected errors into HTTP responses with an error code, message, and request ID.

This service records job state only. It does not claim, execute, schedule, or retry work.

## Work-item states

A job has an ID, name, state, optional JSON payload, optional error message, and created/updated timestamps.

| Current state | Allowed next states |
| --- | --- |
| `pending` | `running`, `failed` |
| `running` | `succeeded`, `failed` |
| `failed` | `pending` |
| `succeeded` | None |

The rules live in `ALLOWED_TRANSITIONS`. The API rejects an invalid change with HTTP 409 rather than storing an arbitrary state. Repeating the current state is accepted; an actual change must follow the table.

## API compatibility

The canonical API route family is `/v1/jobs`. The former `/v1/work-items` routes remain available as deprecated aliases, excluded from the generated OpenAPI schema. New clients should use `/v1/jobs`.

## Database migration

Alembic revision `0002_rename_work_items_to_jobs` renames the original `work_items` table to `jobs` without dropping or recreating records. The initial revision remains unchanged.

## Health and process lifecycle

- `/health/live` returns whether the process can answer.
- `/health/ready` runs `SELECT 1` against the database and returns HTTP 503 if that check fails.
- Startup checks database access before serving requests.
- Shutdown disposes the SQLAlchemy engine.

The two health endpoints answer different questions. A live process may still be unable to use its database.

## Container boundary

Inside the container, Uvicorn listens on `0.0.0.0:8000`. Compose publishes it as `127.0.0.1:8000:8000`, so it is available from the host without being published on every network interface. The database has no separate published port.

## Storage choice

The default database is `data/foundation.db`. Set `FOUNDATION_DATABASE_URL` to configure another SQLAlchemy database URL. A different database also needs the appropriate driver and a check that the migrations work with it; this repository currently demonstrates the SQLite path.

The existing `FOUNDATION_` configuration prefix and `foundation.db` filename are retained implementation identifiers. They have not been renamed as part of the public FieldDesk repositioning.
