from __future__ import annotations

import sys
import types

import pytest


class _DummyBrowser:
    async def close(self) -> None:
        pass


class _DummyCamoucat:
    def __init__(self, **_kwargs: object) -> None:
        pass

    async def __aenter__(self) -> _DummyBrowser:
        return _DummyBrowser()

    async def __aexit__(self, *_exc: object) -> None:
        pass


@pytest.fixture(autouse=True)
def _mock_camoucat(monkeypatch: pytest.MonkeyPatch) -> None:
    mod = types.ModuleType("camoucat")
    mod.AsyncCamoucat = _DummyCamoucat  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "camoucat", mod)
