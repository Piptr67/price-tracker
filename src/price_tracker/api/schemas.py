from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, HttpUrl, model_validator


class ProductCreate(BaseModel):
    brand: str
    name: str
    size_amount: Decimal | None = None
    size_unit: str | None = None

    @model_validator(mode="after")
    def validate_size_pair(self) -> Self:
        if (self.size_amount is None) != (self.size_unit is None):
            msg = "size_amount and size_unit must both be provided or both omitted"
            raise ValueError(msg)
        return self


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brand: str
    name: str
    size_amount: Decimal | None
    size_unit: str | None


class ListingCreate(BaseModel):
    store: str
    url: HttpUrl


class ListingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    store: str
    url: str
    active: bool
    created_at: datetime


class PriceSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    listing_id: int
    price: Decimal
    currency: str
    in_stock: bool
    import_fee_due: bool | None
    price_includes_vat: bool | None
    price_pln: Decimal | None
    checked_at: datetime
