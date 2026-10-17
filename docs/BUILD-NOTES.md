# Decisions and limits

## Keep liveness separate from readiness

A process can answer HTTP while its database is down. `/health/live` checks only the process; `/health/ready` makes a small query against the database. Keeping them separate makes the failure clearer.

## Treat state changes as rules

The allowed work-item transitions are defined in code. An invalid change returns HTTP 409 instead of leaving a record in a state the API does not understand. A failed item can return to `pending`, but the service does not retry it on its own.

## Apply migrations before serving traffic

Both the local run command and the container startup command apply Alembic migrations before starting Uvicorn. A migration error should stop startup rather than leave the service running against an unknown schema.

## Make recovery testable

The backup script uses SQLite's online backup API. The restore script checks `PRAGMA integrity_check` before replacing the configured database file. The test suite exercises a backup and restore round trip.

The scripts do not stop the service before restore, select the newest backup, or check that a backup matches the current schema. Those steps still belong in an operational procedure.

## Deliberate limits

This is a small runnable service, not a background-job platform. It has no worker, scheduler, queue, authentication, distributed locking, or production monitoring. The API stores work and enforces its state changes; it does not execute the work.

## Useful next tests

- Make the database unavailable and verify that readiness returns HTTP 503.
- Test recovery from a backup while the service is stopped.
- Add request-ID logging and check that it can be used to trace a failed request.
