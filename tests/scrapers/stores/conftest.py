from __future__ import annotations

import sys
import types

import pytest


class _DummyBrowser:
    async def close(self) -> None:
        pass


class _DummyCamoufox:
    def __init__(self, **_kwargs: object) -> None:
        pass

    async def __aenter__(self) -> _DummyBrowser:
        return _DummyBrowser()

    async def __aexit__(self, *_exc: object) -> None:
        pass


@pytest.fixture(autouse=True)
def _mock_camoufox(monkeypatch: pytest.MonkeyPatch) -> None:
    mod = types.ModuleType("camoufox.async_api")
    mod.AsyncCamoufox = _DummyCamoufox  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "camoufox.async_api", mod)
