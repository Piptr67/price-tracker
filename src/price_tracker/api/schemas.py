from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator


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
