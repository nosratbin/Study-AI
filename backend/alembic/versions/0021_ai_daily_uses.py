"""count AI calls per person and day in the database

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-24 14:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0021'
down_revision: str | None = '0020'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'ai_daily_uses',
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('uses', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_ai_daily_uses_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'kind', 'day', name=op.f('pk_ai_daily_uses')),
    )
    if op.get_context().dialect.name == 'postgresql':
        op.execute('ALTER TABLE ai_daily_uses ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table('ai_daily_uses')
