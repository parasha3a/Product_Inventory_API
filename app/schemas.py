from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ErrorResponse(BaseModel):
    """Единый формат ошибки в теле ответа."""

    detail: str


# --- Category ---


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str | None = Field(None, max_length=2000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        s = v.strip()
        if not s:
            msg = "Название категории не может быть пустым"
            raise ValueError(msg)
        return s


class CategoryUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    description: str | None = Field(None, max_length=2000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        if not s:
            msg = "Название категории не может быть пустым"
            raise ValueError(msg)
        return s


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime


# --- Product ---


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    price: Decimal = Field(..., gt=0, decimal_places=2)
    quantity: int = Field(..., ge=0)
    category_id: int = Field(..., gt=0)

    @field_validator("sku", "name")
    @classmethod
    def strip_required(cls, v: str) -> str:
        s = v.strip()
        if not s:
            msg = "Поле не может быть пустым или состоять из пробелов"
            raise ValueError(msg)
        return s


class ProductUpdate(BaseModel):
    sku: str | None = Field(None, min_length=1, max_length=64)
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    price: Decimal | None = Field(None, gt=0, decimal_places=2)
    quantity: int | None = Field(None, ge=0)
    category_id: int | None = Field(None, gt=0)

    @field_validator("sku", "name")
    @classmethod
    def strip_optional(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        if not s:
            msg = "Поле не может быть пустым или состоять из пробелов"
            raise ValueError(msg)
        return s


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    description: str | None
    price: Decimal
    quantity: int
    category_id: int
    created_at: datetime


class StockAdjustment(BaseModel):
    """Изменение остатка: отрицательное — отгрузка/продажа, положительное — приход."""

    delta: int = Field(..., description="Изменение количества (может быть < 0)")

    @field_validator("delta")
    @classmethod
    def delta_not_zero(cls, v: int) -> int:
        if v == 0:
            msg = "delta не может быть 0"
            raise ValueError(msg)
        return v


class StockAdjustmentResult(BaseModel):
    product_id: int
    quantity_before: int
    quantity_after: int
    delta: int
