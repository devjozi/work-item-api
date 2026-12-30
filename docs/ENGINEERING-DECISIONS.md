# Engineering decisions

This document records the reasoning behind the implementation choices in the current FieldDesk backend foundation.

## Keep the FieldDesk terms distinct

A Service Request captures what a customer asks for. A Work Order represents an authorised service engagement. A Job is the piece of work tracked by this API, while a Task is a smaller activity within a job. The current implementation only provides the generic Job record; the other concepts are product-domain direction, not shipped entities.

## Preserve data when renaming the table

The original `work_items` table is renamed to `jobs` through a new Alembic revision. The initial migration remains unchanged. A migration test upgrades a database containing an existing record and verifies the record survives. The previous `/v1/work-items` routes remain deprecated compatibility aliases.

## Keep liveness separate from readiness

A process can answer HTTP while its database is unavailable. `/health/live` checks only that the process responds; `/health/ready` makes a small query against the database. Keeping them separate makes the failure condition clearer to an operator.

## Enforce job state transitions

The allowed job transitions are defined in code. An invalid change returns HTTP 409 instead of storing a state the API does not permit. A failed job can return to `pending`, but the service does not initiate a retry.

## Apply migrations before serving traffic

The local run command and container startup command apply Alembic migrations before starting Uvicorn. A migration failure stops startup rather than leaving the service running against an unknown schema.

## Make SQLite recovery testable

The backup script uses SQLite's online backup API. The restore script checks `PRAGMA integrity_check` before replacing the configured database file. The test suite exercises a backup-and-restore round trip.

The scripts do not stop the service before restore, select the newest backup, or verify that a backup matches the current schema. The operator must stop the service and select the intended backup before running a restore.

## Keep the service boundary explicit

This repository implements a small API that stores generic job records and enforces their state changes. It does not provide a worker, scheduler, queue, authentication, distributed locking, or production monitoring. A stored state is not evidence that this service executed a job.

These limits describe the current implementation; they are not claims about the full FieldDesk product.
