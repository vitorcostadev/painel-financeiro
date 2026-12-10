"""Set the default for users.created_at.

Revision ID: f0a81d2c4b67
Revises: c14d3a6f82b1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f0a81d2c4b67"
down_revision: Union[str, Sequence[str], None] = "c14d3a6f82b1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "created_at",
        existing_type=sa.DateTime(),
        existing_nullable=False,
        server_default=sa.text("CURRENT_TIMESTAMP"),
    )


def downgrade() -> None:
    op.alter_column(
        "users",
        "created_at",
        existing_type=sa.DateTime(),
        existing_nullable=False,
        server_default=None,
    )
