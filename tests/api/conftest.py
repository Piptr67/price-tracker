from collections.abc import AsyncIterator, Callable
from decimal import Decimal
from typing import Any, get_args

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from price_tracker.api.app import app
from price_tracker.api.deps import SessionDep
from price_tracker.core.config import Settings, get_settings
from price_tracker.db import repository

_get_session: Callable[..., Any] = get_args(SessionDep)[1].dependency


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def _override_session() -> AsyncIterator[AsyncSession]:
        yield session

    def _override_settings() -> Settings:
        return Settings(
            database_url="postgresql+asyncpg://unused",
        )

    app.dependency_overrides[_get_session] = _override_session
    app.dependency_overrides[get_settings] = _override_settings
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def created_product(session: AsyncSession) -> dict[str, Any]:
    product = await repository.add_product(
        session,
        brand="COSRX",
        name="Advanced Snail 96 Mucin Power Essence",
        size_amount=Decimal("100"),
        size_unit="ml",
    )
    return {
        "id": product.id,
        "brand": product.brand,
        "name": product.name,
        "size_amount": str(product.size_amount),
        "size_unit": product.size_unit,
    }
