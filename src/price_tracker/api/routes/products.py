from fastapi import APIRouter, HTTPException, status

from price_tracker.api.deps import SessionDep
from price_tracker.api.schemas import ProductRead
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
