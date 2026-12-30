"""rename work_items table to jobs without losing existing records"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002_rename_work_items_to_jobs"
down_revision: Union[str, Sequence[str], None] = "0001_create_work_items"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.rename_table("work_items", "jobs")


def downgrade() -> None:
    op.rename_table("jobs", "work_items")
