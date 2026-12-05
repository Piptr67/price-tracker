from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from price_tracker.db.models import PriceSnapshot


async def test_listing_crud_lifecycle(
    client: AsyncClient, created_product: dict[str, Any]
) -> None:
    product_id = created_product["id"]
    url = "https://cosibella.pl/product-pol-12345-cosrx-snail.html"

    create_resp = await client.post(
        f"/products/{product_id}/listings",
        json={"store": "cosibella", "url": url},
    )
    assert create_resp.status_code == 201
    listing_id = create_resp.json()["id"]
    assert create_resp.json()["active"] is True

    list_resp = await client.get(f"/products/{product_id}/listings")
    assert list_resp.status_code == 200
    assert [item["id"] for item in list_resp.json()] == [listing_id]

    del_resp = await client.delete(f"/listings/{listing_id}")
    assert del_resp.status_code == 204
    assert (await client.delete(f"/listings/{listing_id}")).status_code == 404


async def test_listing_error_cases(
    client: AsyncClient, created_product: dict[str, Any]
) -> None:
    product_id = created_product["id"]
    url = "https://global.oliveyoung.com/product/detail?prdtNo=GA210012345"

    assert (
        await client.post(
            "/products/999999/listings",
            json={"store": "oliveyoung", "url": url},
        )
    ).status_code == 404
    assert (await client.get("/products/999999/listings")).status_code == 404

    assert (
        await client.post(
            f"/products/{product_id}/listings",
            json={"store": "oliveyoung", "url": url},
        )
    ).status_code == 201
    assert (
        await client.post(
            f"/products/{product_id}/listings",
            json={"store": "oliveyoung", "url": url},
        )
    ).status_code == 409
    assert (
        await client.post(
            f"/products/{product_id}/listings",
            json={"store": "oliveyoung", "url": "not-a-valid-url"},
        )
    ).status_code == 422


async def test_listing_price_history(
    client: AsyncClient,
    session: AsyncSession,
    created_product: dict[str, Any],
) -> None:
    assert (await client.get("/listings/999999/prices")).status_code == 404

    create_resp = await client.post(
        f"/products/{created_product['id']}/listings",
        json={
            "store": "cosibella",
            "url": "https://cosibella.pl/product-pol-99999-test.html",
        },
    )
    listing_id = create_resp.json()["id"]

    t1 = datetime.now(UTC) - timedelta(days=2)
    t2 = datetime.now(UTC)
    session.add_all(
        [
            PriceSnapshot(
                listing_id=listing_id,
                price=Decimal("69.90"),
                currency="PLN",
                in_stock=True,
                checked_at=t1,
            ),
            PriceSnapshot(
                listing_id=listing_id,
                price=Decimal("54.90"),
                currency="PLN",
                in_stock=True,
                checked_at=t2,
            ),
        ]
    )
    await session.flush()

    all_resp = await client.get(f"/listings/{listing_id}/prices")
    assert all_resp.status_code == 200
    assert [row["price"] for row in all_resp.json()] == ["69.90", "54.90"]

    filtered_resp = await client.get(
        f"/listings/{listing_id}/prices",
        params={"since": (t1 + timedelta(hours=1)).isoformat()},
    )
    assert filtered_resp.status_code == 200
    assert [row["price"] for row in filtered_resp.json()] == ["54.90"]
