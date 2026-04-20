from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ApiKeyDep
from app.models import Category, Product
from app.schemas import (
    ProductCreate,
    ProductRead,
    ProductUpdate,
    StockAdjustment,
    StockAdjustmentResult,
)

router = APIRouter(prefix="/products", tags=["products"])


def _get_product_or_404(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Товар не найден")
    return product


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    _: ApiKeyDep,
    payload: ProductCreate,
    db: Annotated[Session, Depends(get_db)],
) -> Product:
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Указана несуществующая категория",
        )
    product = Product(
        sku=payload.sku,
        name=payload.name,
        description=payload.description,
        price=payload.price,
        quantity=payload.quantity,
        category_id=payload.category_id,
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Товар с таким SKU уже существует",
        ) from None
    db.refresh(product)
    return product


@router.get("", response_model=list[ProductRead])
def list_products(
    _: ApiKeyDep,
    db: Annotated[Session, Depends(get_db)],
    category_id: Annotated[int | None, Query(description="Фильтр по категории")] = None,
) -> list[Product]:
    stmt = select(Product).order_by(Product.id)
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    return list(db.scalars(stmt))


@router.get("/{product_id}", response_model=ProductRead)
def get_product(
    product_id: int,
    _: ApiKeyDep,
    db: Annotated[Session, Depends(get_db)],
) -> Product:
    return _get_product_or_404(db, product_id)


@router.put("/{product_id}", response_model=ProductRead)
def update_product(
    product_id: int,
    _: ApiKeyDep,
    payload: ProductUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> Product:
    product = _get_product_or_404(db, product_id)
    if payload.category_id is not None and db.get(Category, payload.category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Указана несуществующая категория",
        )
    data = payload.model_dump(exclude_unset=True)
    if "quantity" in data and data["quantity"] is not None and data["quantity"] < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Количество не может быть отрицательным")
    for key, value in data.items():
        setattr(product, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Товар с таким SKU уже существует",
        ) from None
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
def delete_product(
    product_id: int,
    _: ApiKeyDep,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    product = _get_product_or_404(db, product_id)
    db.delete(product)
    db.commit()
    return {"detail": "Товар удалён"}


@router.post("/{product_id}/stock-adjustment", response_model=StockAdjustmentResult)
def adjust_stock(
    product_id: int,
    _: ApiKeyDep,
    payload: StockAdjustment,
    db: Annotated[Session, Depends(get_db)],
) -> StockAdjustmentResult:
    """
    Бизнес-логика склада: нельзя уменьшить остаток ниже нуля (нельзя «продать» больше, чем есть).
    """
    product = _get_product_or_404(db, product_id)
    before = product.quantity
    new_q = before + payload.delta
    if new_q < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Недостаточно товара на складе: в наличии {before}, "
                f"нельзя списать {-payload.delta}"
            ),
        )
    product.quantity = new_q
    db.commit()
    db.refresh(product)
    return StockAdjustmentResult(
        product_id=product.id,
        quantity_before=before,
        quantity_after=product.quantity,
        delta=payload.delta,
    )
