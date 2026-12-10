"""Add per-user access token versioning.

Revision ID: c14d3a6f82b1
Revises: 11dafa3a6ed2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c14d3a6f82b1"
down_revision: Union[str, Sequence[str], None] = "11dafa3a6ed2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "token_version")
