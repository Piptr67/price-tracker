from fastapi import APIRouter, HTTPException, status
from pydantic import AwareDatetime

from price_tracker.api.deps import SessionDep
from price_tracker.api.schemas import ListingRead, PriceSnapshotRead
from price_tracker.db import repository
from price_tracker.db.models import Listing, PriceSnapshot

router = APIRouter(tags=["listings"])


@router.get("/products/{product_id}/listings", response_model=list[ListingRead])
async def get_product_listings(product_id: int, session: SessionDep) -> list[Listing]:
    if await repository.get_product(session, product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
    return await repository.list_product_listings(session, product_id)


@router.get(
    "/listings/{listing_id}/prices",
    response_model=list[PriceSnapshotRead],
)
async def get_listing_prices(
    listing_id: int,
    session: SessionDep,
    since: AwareDatetime | None = None,
) -> list[PriceSnapshot]:
    if await repository.get_listing(session, listing_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Listing {listing_id} not found",
        )
    return await repository.price_history(session, listing_id, since=since)
