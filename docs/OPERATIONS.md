# Running and recovery

## Local setup

Python 3.13 or later is required.

```sh
make install
make migrate
make run
```

`make migrate` creates the local `data/` directory and applies the Alembic migrations. Existing databases are upgraded from `work_items` to `jobs` by revision `0002_rename_work_items_to_jobs`. `make run` runs the migrations before starting Uvicorn. If a migration fails, the server does not start.

Run the test suite and syntax check with:

```sh
make test
make check
```

The check target runs Python's `compileall`; it does not run a style linter.

## Container

```sh
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8000/health/ready
docker compose logs service
docker compose down
```

The database and backups are kept in named Docker volumes. Compose publishes the application port on the host's loopback address only.

## Health checks

`/health/live` checks the process. `/health/ready` checks database access and returns HTTP 503 when that query fails. A live process is not necessarily ready to serve requests that need the database.

## Backup and restore

For a local database, create a backup with:

```sh
make backup
```

The command prints the backup path. To restore one:

```sh
BACKUP_PATH=backups/foundation-<timestamp>.db make restore
```

Use the actual path from the backup command, and stop the service before restoring. The restore script runs SQLite's `PRAGMA integrity_check` before copying the file over the configured database. It does not stop the service for you or verify that the backup is the newest one.

These Makefile commands use the local database configuration. For a container deployment, run the backup or restore script against the database in the same volume and configuration used by the service.

## Errors worth knowing

| Situation | HTTP status | Error code |
| --- | --- | --- |
| Work item not found | 404 | `job_not_found` |
| Invalid state change | 409 | `invalid_state_transition` |
| Request validation failed | 422 | `validation_error` |
| Database readiness check failed | 503 | `not_ready` |

API errors include a request ID. The middleware also returns that ID in the `X-Request-ID` response header.
