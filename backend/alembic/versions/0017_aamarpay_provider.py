"""payment provider: aamarpay replaces sslcommerz

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-24 12:00:00
"""
from collections.abc import Sequence

from alembic import op


revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAME = "ck_payments_payment_provider"


def _allow(*providers: str) -> None:
    op.drop_constraint(op.f(NAME), "payments", type_="check")
    op.create_check_constraint(op.f(NAME), "payments", f"provider IN ({', '.join(repr(p) for p in providers)})")


def upgrade() -> None:
    # Fails, on purpose, if a real SSLCommerz payment exists: its history must not be rewritten.
    _allow("test", "aamarpay")


def downgrade() -> None:
    _allow("test", "sslcommerz")
