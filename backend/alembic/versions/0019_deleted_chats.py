"""ai conversations: deleted_at, so a deleted chat's text goes but its usage still counts

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-24 22:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0019'
down_revision: str | None = '0018'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('ai_conversations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('ai_conversations', schema=None) as batch_op:
        batch_op.drop_column('deleted_at')
