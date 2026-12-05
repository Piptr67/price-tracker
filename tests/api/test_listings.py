from typing import Any

from httpx import AsyncClient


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
