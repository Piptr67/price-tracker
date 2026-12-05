from decimal import Decimal

from httpx import AsyncClient


async def test_product_crud_lifecycle(client: AsyncClient) -> None:
    create_resp = await client.post(
        "/products",
        json={
            "brand": "Beauty of Joseon",
            "name": "Relief Sun: Rice + Probiotics",
            "size_amount": "50",
            "size_unit": "ml",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    product_id = created["id"]
    assert created["brand"] == "Beauty of Joseon"
    assert Decimal(created["size_amount"]) == Decimal("50")

    minimal_resp = await client.post(
        "/products",
        json={"brand": "Skin1004", "name": "Madagascar Centella Ampoule"},
    )
    assert minimal_resp.status_code == 201
    assert minimal_resp.json()["size_amount"] is None

    get_resp = await client.get(f"/products/{product_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == product_id

    list_resp = await client.get("/products")
    assert list_resp.status_code == 200
    assert any(p["id"] == product_id for p in list_resp.json())

    del_resp = await client.delete(f"/products/{product_id}")
    assert del_resp.status_code == 204
    assert (await client.get(f"/products/{product_id}")).status_code == 404
    assert (await client.delete(f"/products/{product_id}")).status_code == 404


async def test_product_partial_size_returns_422(client: AsyncClient) -> None:
    response = await client.post(
        "/products",
        json={"brand": "COSRX", "name": "BHA Liquid", "size_amount": "100"},
    )
    assert response.status_code == 422
