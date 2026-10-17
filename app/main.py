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
    WorkItemCreate,
    WorkItemResponse,
    WorkItemStateUpdate,
    check_database,
    create_work_item,
    get_work_item,
    list_work_items,
    update_state,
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
        "A small API for saving work items and tracking their state. "
        "It checks database readiness and supports SQLite backup and restore; "
        "it does not execute jobs."
    ),
    version="0.1.0",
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


@app.post("/v1/work-items", response_model=WorkItemResponse, status_code=201)
def create_item(
    command: WorkItemCreate,
    db: Session = Depends(get_db),
) -> WorkItemResponse:
    return create_work_item(db, command)


@app.get("/v1/work-items", response_model=list[WorkItemResponse])
def list_items(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[WorkItemResponse]:
    return list_work_items(db, limit=limit, offset=offset)


@app.get("/v1/work-items/{item_id}", response_model=WorkItemResponse)
def get_item(
    item_id: UUID,
    db: Session = Depends(get_db),
) -> WorkItemResponse:
    return get_work_item(db, item_id)


@app.patch("/v1/work-items/{item_id}/state", response_model=WorkItemResponse)
def change_state(
    item_id: UUID,
    command: WorkItemStateUpdate,
    db: Session = Depends(get_db),
) -> WorkItemResponse:
    return update_state(db, item_id, command)
