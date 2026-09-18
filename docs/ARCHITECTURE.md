# Architecture

HTTP client → FastAPI → domain operations → SQLAlchemy session → SQLite

/health/live checks only the process. /health/ready crosses the persistence boundary with SELECT 1. Application routes read and write the durable work_items table.

The service lifecycle is owned at two levels. Requests own a database session and close it after each request. The FastAPI lifespan owns process startup/shutdown: startup checks persistence; shutdown disposes the engine.

The work-item lifecycle is an invariant, not an arbitrary string:

    pending → running → succeeded
        ↓        ↓
      failed ←───┘
        ↓
      pending

Illegal transitions return HTTP 409. This gives a future worker a stable state contract without making this repository a job runner.

Inside the container the app listens on 0.0.0.0, but Compose publishes 127.0.0.1:8000:8000. There is no exposed database administration port.

SQLite is the baseline because the first workload needs a self-contained local path. SQLAlchemy and FOUNDATION_DATABASE_URL keep the storage choice behind an interface so a later repository can change the backend without changing the HTTP contract.
