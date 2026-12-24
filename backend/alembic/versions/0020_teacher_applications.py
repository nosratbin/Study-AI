"""teacher applications: who asked to be a teacher, what was checked, and who decided

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-24 23:30:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0020'
down_revision: str | None = '0019'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'teacher_applications',
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('status', sa.Enum('pending', 'approved', 'rejected', 'withdrawn', name='teacher_application_status', native_enum=False,
                                    create_constraint=True, length=32), nullable=False),
        sa.Column('institution', sa.String(length=200), nullable=False),
        sa.Column('position', sa.String(length=120), nullable=False),
        sa.Column('subjects', sa.JSON(), nullable=False),
        sa.Column('proof_url', sa.String(length=500), nullable=True),
        sa.Column('eiin', sa.String(length=6), nullable=True),
        sa.Column('note', sa.Text(), nullable=False),
        sa.Column('work_email', sa.String(length=320), nullable=True),
        sa.Column('work_email_verified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('code_hash', sa.String(length=64), nullable=True),
        sa.Column('code_sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('code_attempts', sa.Integer(), nullable=False),
        sa.Column('code_sends', sa.Integer(), nullable=False),
        sa.Column('checks', sa.JSON(), nullable=False),
        sa.Column('decision_note', sa.Text(), nullable=True),
        sa.Column('decided_by', sa.Uuid(), nullable=True),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_teacher_applications_decided_by_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_teacher_applications_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_teacher_applications')),
    )
    with op.batch_alter_table('teacher_applications', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_teacher_applications_user_id'), ['user_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_teacher_applications_status'), ['status'], unique=False)
    if op.get_context().dialect.name == 'postgresql':
        op.execute('ALTER TABLE teacher_applications ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table('teacher_applications')
