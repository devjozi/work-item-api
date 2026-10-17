"""Database model, API schemas, and work-item operations."""
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, Enum, JSON, String, Text, select, text
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base


class WorkItemState(StrEnum):
    """States a work item can move through."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class WorkItem(Base):
    """A saved work item; this service tracks it but does not run it."""

    __tablename__ = "work_items"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    state: Mapped[WorkItemState] = mapped_column(
        Enum(WorkItemState, native_enum=False, length=16),
        nullable=False,
        default=WorkItemState.PENDING,
    )
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class WorkItemCreate(BaseModel):
    """Fields accepted when creating a work item."""

    name: str = Field(min_length=1, max_length=160)
    payload: dict[str, Any] | None = None


class WorkItemStateUpdate(BaseModel):
    """Fields accepted when changing a work item's state."""

    state: WorkItemState
    error_message: str | None = Field(default=None, max_length=2000)


class WorkItemResponse(BaseModel):
    """Fields returned by the work-item API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    state: WorkItemState
    payload: dict[str, Any] | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


ALLOWED_TRANSITIONS: dict[WorkItemState, set[WorkItemState]] = {
    WorkItemState.PENDING: {WorkItemState.RUNNING, WorkItemState.FAILED},
    WorkItemState.RUNNING: {WorkItemState.SUCCEEDED, WorkItemState.FAILED},
    WorkItemState.FAILED: {WorkItemState.PENDING},
    WorkItemState.SUCCEEDED: set(),
}


class DomainError(Exception):
    """An error that the API returns to the client."""

    status_code = 500
    code = "domain_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    status_code = 404
    code = "work_item_not_found"


class InvalidTransitionError(DomainError):
    status_code = 409
    code = "invalid_state_transition"


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


def create_work_item(db: Session, command: WorkItemCreate) -> WorkItem:
    """Save a new work item in the pending state."""
    now = utc_now()
    item = WorkItem(
        name=command.name.strip(),
        state=WorkItemState.PENDING,
        payload=command.payload,
        created_at=now,
        updated_at=now,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_work_item(db: Session, item_id: UUID) -> WorkItem:
    item = db.get(WorkItem, str(item_id))
    if item is None:
        raise NotFoundError(f"Work item {item_id} does not exist")
    return item


def list_work_items(db: Session, limit: int, offset: int) -> list[WorkItem]:
    return list(
        db.scalars(
            select(WorkItem)
            .order_by(WorkItem.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )


def update_state(db: Session, item_id: UUID, command: WorkItemStateUpdate) -> WorkItem:
    item = get_work_item(db, item_id)
    current, target = item.state, command.state
    if target != current and target not in ALLOWED_TRANSITIONS[current]:
        raise InvalidTransitionError(
            f"Cannot move {item_id} from {current.value} to {target.value}"
        )
    item.state = target
    item.error_message = (
        command.error_message if target == WorkItemState.FAILED else None
    )
    item.updated_at = utc_now()
    db.commit()
    db.refresh(item)
    return item


def check_database(db: Session) -> None:
    """Run a small query to check that the database responds."""
    db.execute(text("SELECT 1"))
