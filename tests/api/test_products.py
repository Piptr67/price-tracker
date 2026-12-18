from decimal import Decimal
from typing import Any

from httpx import AsyncClient


async def test_get_products_and_not_found(
    client: AsyncClient,
    created_product: dict[str, Any],
) -> None:
    assert (await client.get("/products/999999")).status_code == 404

    list_resp = await client.get("/products")
    assert list_resp.status_code == 200
    assert any(p["id"] == created_product["id"] for p in list_resp.json())

    detail_resp = await client.get(f"/products/{created_product['id']}")
    assert detail_resp.status_code == 200
    data = detail_resp.json()
    assert data["id"] == created_product["id"]
    assert data["brand"] == created_product["brand"]
    assert data["name"] == created_product["name"]
    assert data["size_unit"] == created_product["size_unit"]
    assert Decimal(data["size_amount"]) == Decimal(created_product["size_amount"])
