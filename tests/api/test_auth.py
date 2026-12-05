from httpx import ASGITransport, AsyncClient

from price_tracker.api.app import app
from price_tracker.core.config import Settings, get_settings


async def test_health_allows_unauthenticated_requests(client: AsyncClient) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as anon_client:
        response = await anon_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_protected_route_rejects_missing_api_key(client: AsyncClient) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as anon_client:
        response = await anon_client.get("/products")

    assert response.status_code == 401


async def test_protected_route_rejects_invalid_api_key(client: AsyncClient) -> None:
    response = await client.get("/products", headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 401


async def test_protected_route_rejects_when_server_key_unset(
    client: AsyncClient,
) -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql+asyncpg://unused",
        api_key=None,
    )
    response = await client.get("/products")
    assert response.status_code == 401


async def test_protected_route_accepts_valid_api_key(client: AsyncClient) -> None:
    response = await client.get("/products")
    assert response.status_code == 200
