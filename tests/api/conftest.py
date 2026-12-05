from collections.abc import AsyncIterator, Callable
from typing import Any, get_args

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from price_tracker.api.app import app
from price_tracker.api.deps import SessionDep

_get_session: Callable[..., Any] = get_args(SessionDep)[1].dependency


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def _override_session() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[_get_session] = _override_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def created_product(client: AsyncClient) -> dict[str, Any]:
    response = await client.post(
        "/products",
        json={
            "brand": "COSRX",
            "name": "Advanced Snail 96 Mucin Power Essence",
            "size_amount": "100",
            "size_unit": "ml",
        },
    )
    assert response.status_code == 201
    payload: dict[str, Any] = response.json()
    return payload
