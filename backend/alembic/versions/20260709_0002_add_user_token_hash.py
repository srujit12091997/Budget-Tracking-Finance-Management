"""add user token_hash

Revision ID: 20260709_0002
Revises: 20260305_0001
Create Date: 2026-07-09 12:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260709_0002"
down_revision: Union[str, None] = "20260305_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("token_hash", sa.String(length=64), nullable=True))
    op.create_index("ix_users_token_hash", "users", ["token_hash"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_users_token_hash", table_name="users")
    op.drop_column("users", "token_hash")
