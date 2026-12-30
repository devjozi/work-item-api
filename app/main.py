"""HTTP routes and application startup/shutdown."""
import logging
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal, engine, get_db
from app.domain import (
    DomainError,
    JobCreate,
    JobResponse,
    JobStateUpdate,
    check_database,
    create_job,
    get_job,
    list_jobs,
    update_job_state,
)

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Check the database on startup and close the engine on shutdown."""
    logger.info("starting service environment=%s", settings.environment)
    with SessionLocal() as db:
        check_database(db)
    logger.info("startup readiness check passed")
    yield
    logger.info("stopping service")
    engine.dispose()
    logger.info("service stopped")


app = FastAPI(
    title=settings.app_name,
    description=(
        "A small API for saving job records and tracking their state. "
        "It checks database readiness and supports SQLite backup and restore; "
        "it does not execute jobs."
    ),
    version="0.2.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    _: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "request_id": getattr(request.state, "request_id", "unknown"),
            }
        },
    )


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "request_id": getattr(request.state, "request_id", "unknown"),
            }
        },
    )


@app.get("/health/live")
def live() -> dict[str, str]:
    """Report whether the process responds."""
    return {"status": "live"}


@app.get("/health/ready", response_model=None)
def ready():
    """Check database access, not just the process."""
    try:
        with SessionLocal() as db:
            check_database(db)
    except Exception as exc:  # noqa: BLE001 - readiness must become an explicit 503
        logger.warning("readiness check failed: %s", exc)
        return JSONResponse(status_code=503, content={"status": "not_ready"})
    return {"status": "ready"}


@app.post("/v1/jobs", response_model=JobResponse, status_code=201)
@app.post(\n    "/v1/work-items", response_model=JobResponse, status_code=201,\n    include_in_schema=False, deprecated=True,\n)
def create_job_route(
    command: JobCreate,
    db: Session = Depends(get_db),
) -> JobResponse:
    return create_job(db, command)


@app.get("/v1/jobs", response_model=list[JobResponse])
@app.get(\n    "/v1/work-items", response_model=list[JobResponse],\n    include_in_schema=False, deprecated=True,\n)
def list_job_records(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[JobResponse]:
    return list_jobs(db, limit=limit, offset=offset)


@app.get("/v1/jobs/{job_id}", response_model=JobResponse)
@app.get(\n    "/v1/work-items/{job_id}", response_model=JobResponse,\n    include_in_schema=False, deprecated=True,\n)
def get_job_record(
    job_id: UUID,
    db: Session = Depends(get_db),
) -> JobResponse:
    return get_job(db, job_id)


@app.patch("/v1/jobs/{job_id}/state", response_model=JobResponse)
@app.patch(\n    "/v1/work-items/{job_id}/state", response_model=JobResponse,\n    include_in_schema=False, deprecated=True,\n)
def change_job_state(
    job_id: UUID,
    command: JobStateUpdate,
    db: Session = Depends(get_db),
) -> JobResponse:
    return update_job_state(db, job_id, command)
