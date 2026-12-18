from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from price_tracker.db import repository
from price_tracker.db.models import PriceSnapshot


async def test_listing_price_history(
    client: AsyncClient,
    session: AsyncSession,
    created_product: dict[str, Any],
) -> None:
    assert (await client.get("/listings/999999/prices")).status_code == 404

    listing = await repository.add_listing(
        session,
        product_id=created_product["id"],
        store="cosibella",
        url="https://cosibella.pl/product-pol-99999-test.html",
    )

    t1 = datetime.now(UTC) - timedelta(days=2)
    t2 = datetime.now(UTC)
    session.add_all(
        [
            PriceSnapshot(
                listing_id=listing.id,
                price=Decimal("69.90"),
                currency="PLN",
                in_stock=True,
                checked_at=t1,
            ),
            PriceSnapshot(
                listing_id=listing.id,
                price=Decimal("54.90"),
                currency="PLN",
                in_stock=True,
                checked_at=t2,
            ),
        ]
    )
    await session.flush()

    all_resp = await client.get(f"/listings/{listing.id}/prices")
    assert all_resp.status_code == 200
    assert [row["price"] for row in all_resp.json()] == ["69.90", "54.90"]

    filtered_resp = await client.get(
        f"/listings/{listing.id}/prices",
        params={"since": (t1 + timedelta(hours=1)).isoformat()},
    )
    assert filtered_resp.status_code == 200
    assert [row["price"] for row in filtered_resp.json()] == ["54.90"]
