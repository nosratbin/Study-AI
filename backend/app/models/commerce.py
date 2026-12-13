"""Business & Revenue phase 5: learning academies, one-off products and the entitlements they grant.

A product is sold once (no billing cycle). What a student may use is decided by `services/commerce.has_access`:
an entitlement they bought, or a plan that includes the product (`included_in_plans`).
"""

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TimestampMixin
from app.models.enums import ProductKind, str_enum


class Academy(IdMixin, TimestampMixin, Base):
    """A guided path through catalogue courses, ordered Understand -> Apply -> Create. Defined in app/academies.py."""

    __tablename__ = "academies"

    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(String(300), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    course_slugs: Mapped[list[str]] = mapped_column(JSON, default=list)  # in learning order
    capstone_slug: Mapped[str | None] = mapped_column(String(200))  # a project_challenges slug
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class Product(IdMixin, TimestampMixin, Base):
    __tablename__ = "products"

    slug: Mapped[str] = mapped_column(String(80), unique=True)
    kind: Mapped[ProductKind] = mapped_column(str_enum(ProductKind, "product_kind"))
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(300), default="")
    price: Mapped[int] = mapped_column(Integer)  # BDT, one-off
    currency: Mapped[str] = mapped_column(String(3), default="BDT")
    academy_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("academies.id", ondelete="CASCADE"), unique=True)
    included_in_plans: Mapped[list[str]] = mapped_column(JSON, default=list)  # plan slugs that include it, e.g. ["pro"]
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    academy: Mapped[Academy | None] = relationship(lazy="joined")


class Entitlement(IdMixin, TimestampMixin, Base):
    """A bought right to use a product. `target` names what it applies to when the product is per item: the course id
    for a verified certificate, the project id for an evaluation, "" for an academy."""

    __tablename__ = "entitlements"
    __table_args__ = (UniqueConstraint("user_id", "product_id", "target", name="uq_entitlements_user_product_target"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    target: Mapped[str] = mapped_column(String(36), default="")
    payment_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("payments.id", ondelete="SET NULL"))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # project evaluation: when the review was done

    product: Mapped[Product] = relationship(lazy="joined")
