from fastapi import APIRouter, HTTPException, status

from price_tracker.api.deps import SessionDep
from price_tracker.api.schemas import ProductCreate, ProductRead
from price_tracker.db import repository
from price_tracker.db.models import Product

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductRead])
async def get_products(session: SessionDep) -> list[Product]:
    return await repository.list_products(session)


@router.get("/{product_id}", response_model=ProductRead)
async def get_product(product_id: int, session: SessionDep) -> Product:
    product = await repository.get_product(session, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
    return product


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(payload: ProductCreate, session: SessionDep) -> Product:
    return await repository.add_product(
        session,
        brand=payload.brand,
        name=payload.name,
        size_amount=payload.size_amount,
        size_unit=payload.size_unit,
    )


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: int, session: SessionDep) -> None:
    deleted = await repository.delete_product(session, product_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
