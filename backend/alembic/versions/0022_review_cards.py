"""bring back practice questions a student got wrong

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-24 16:00:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0022'
down_revision: str | None = '0021'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'review_cards',
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('question_id', sa.Uuid(), nullable=False),
        sa.Column('step', sa.SmallInteger(), nullable=False),
        sa.Column('due_on', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['question_id'], ['assessment_questions.id'], name=op.f('fk_review_cards_question_id_assessment_questions'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_review_cards_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'question_id', name=op.f('pk_review_cards')),
    )
    op.create_index('ix_review_cards_user_due', 'review_cards', ['user_id', 'due_on'])
    op.create_index(op.f('ix_review_cards_question_id'), 'review_cards', ['question_id'])
    if op.get_context().dialect.name == 'postgresql':
        op.execute('ALTER TABLE review_cards ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table('review_cards')
