from fastapi import APIRouter, HTTPException, status
from pydantic import AwareDatetime
from sqlalchemy.exc import IntegrityError

from price_tracker.api.deps import SessionDep
from price_tracker.api.schemas import ListingCreate, ListingRead, PriceSnapshotRead
from price_tracker.db import repository
from price_tracker.db.models import Listing, PriceSnapshot

router = APIRouter(tags=["listings"])


@router.post(
    "/products/{product_id}/listings",
    response_model=ListingRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_listing(
    product_id: int, payload: ListingCreate, session: SessionDep
) -> Listing:
    if await repository.get_product(session, product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
    try:
        async with session.begin_nested():
            return await repository.add_listing(
                session,
                product_id=product_id,
                store=payload.store,
                url=str(payload.url),
            )
    except IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Listing with this URL already exists",
        ) from exc


@router.get("/products/{product_id}/listings", response_model=list[ListingRead])
async def get_product_listings(product_id: int, session: SessionDep) -> list[Listing]:
    if await repository.get_product(session, product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
    return await repository.list_product_listings(session, product_id)


@router.delete("/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_listing(listing_id: int, session: SessionDep) -> None:
    if not await repository.delete_listing(session, listing_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Listing {listing_id} not found",
        )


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
