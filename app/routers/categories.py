from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ApiKeyDep
from app.models import Category, Product
from app.schemas import CategoryCreate, CategoryRead, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["categories"])


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    _: ApiKeyDep,
    payload: CategoryCreate,
    db: Annotated[Session, Depends(get_db)],
) -> Category:
    cat = Category(name=payload.name, description=payload.description)
    db.add(cat)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Категория с таким названием уже существует",
        ) from None
    db.refresh(cat)
    return cat


@router.get("", response_model=list[CategoryRead])
def list_categories(_: ApiKeyDep, db: Annotated[Session, Depends(get_db)]) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.id)))


@router.get("/{category_id}", response_model=CategoryRead)
def get_category(
    category_id: int,
    _: ApiKeyDep,
    db: Annotated[Session, Depends(get_db)],
) -> Category:
    cat = db.get(Category, category_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")
    return cat


@router.put("/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int,
    _: ApiKeyDep,
    payload: CategoryUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> Category:
    cat = db.get(Category, category_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")
    if payload.name is not None:
        cat.name = payload.name
    if payload.description is not None:
        cat.description = payload.description
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Категория с таким названием уже существует",
        ) from None
    db.refresh(cat)
    return cat


@router.delete("/{category_id}", status_code=status.HTTP_200_OK)
def delete_category(
    category_id: int,
    _: ApiKeyDep,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    cat = db.get(Category, category_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")
    count = db.scalar(
        select(func.count()).select_from(Product).where(Product.category_id == category_id)
    )
    if count and count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить категорию, пока к ней привязаны товары",
        )
    db.delete(cat)
    db.commit()
    return {"detail": "Категория удалена"}
