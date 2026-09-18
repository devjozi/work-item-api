# Operations

## Startup

make run migrates first, then starts Uvicorn. Container startup follows the same order. A migration failure prevents the service from starting.

## Health

Liveness is process-only. Readiness checks the database and returns 503 when persistence is unavailable.

## Shutdown

A normal container stop sends SIGTERM. Uvicorn finishes the FastAPI lifespan shutdown, which disposes the SQLAlchemy engine before exit.

## Backup and restore

Run make backup to create a consistent SQLite backup. Restore accepts a backup path, runs PRAGMA integrity_check, and only then replaces the configured database file.

## Failure boundaries

- Missing work: 404 work_item_not_found.
- Illegal state transition: 409 invalid_state_transition.
- Malformed request: 422 validation_error.
- Database readiness failure: 503 not_ready.
- Migration failure: startup stops instead of serving an unknown schema.

The later release system should be able to verify startup and health; the later execution system should be able to consume work-item state; the later observability system should be able to correlate request IDs and timestamps.
