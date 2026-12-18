from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    func,
    true,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Product(Base):
    """Real-world product"""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint(
            "(size_amount IS NULL) = (size_unit IS NULL)", name="size_pair"
        ),
        CheckConstraint("size_amount > 0", name="size_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    brand: Mapped[str]
    name: Mapped[str]
    size_amount: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    size_unit: Mapped[str | None]


class Listing(Base):
    """Product on store's page"""

    __tablename__ = "listings"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    store: Mapped[str]
    url: Mapped[str] = mapped_column(unique=True)
    active: Mapped[bool] = mapped_column(server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PriceSnapshot(Base):
    """Price check for a listing"""

    __tablename__ = "price_history"
    __table_args__ = (
        Index("ix_price_history_listing_checked", "listing_id", "checked_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE")
    )
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3))
    in_stock: Mapped[bool]
    import_fee_due: Mapped[bool | None]
    price_includes_vat: Mapped[bool | None]
    price_pln: Mapped[Decimal | None]
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
