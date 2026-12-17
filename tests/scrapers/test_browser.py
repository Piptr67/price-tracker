from __future__ import annotations

import asyncio
import sys
import types
from dataclasses import dataclass, field
from typing import Any

import pytest

from price_tracker.models.product import ProductData
from price_tracker.scrapers import browser as browser_mod
from price_tracker.scrapers.base import DEFAULT_COOLDOWN
from price_tracker.scrapers.browser import BrowserScraper, _block_heavy_assets
from price_tracker.scrapers.exceptions import (
    ScraperBlocked,
    ScraperError,
    ScraperNotFound,
    ScraperRateLimit,
    ScraperServerError,
    ScraperTimeout,
)

URL = "https://shop.example/product"


class _PwErr(Exception):
    pass


class _PwTimeout(Exception):
    pass


@dataclass
class _Page:
    url: str = URL
    status: int = 200
    exc: BaseException | None = None
    html: str = "<html><title>Shop</title><div class='ready'/></html>"
    clicks: list[tuple[float, float]] = field(default_factory=list)
    frames: list[Any] = field(default_factory=list)
    routes: list[tuple[str, Any]] = field(default_factory=list)
    ready_after: int = 0
    _q: int = 0
    closed: bool = False

    async def route(self, url: str, handler: Any) -> None:
        self.routes.append((url, handler))

    async def goto(self, _u: str, **_kw: Any) -> Any:
        if self.exc:
            raise self.exc
        return type("R", (), {"status": self.status})()

    async def query_selector(self, _s: str) -> object | None:
        self._q += 1
        return object() if self._q > self.ready_after else None

    async def title(self) -> str:
        return "Shop"

    async def content(self) -> str:
        return self.html

    async def close(self) -> None:
        self.closed = True

    @property
    def mouse(self) -> Any:
        clicks = self.clicks

        class _Mouse:
            async def click(self, x: float, y: float) -> None:
                clicks.append((x, y))

        return _Mouse()


class _Scraper(BrowserScraper):
    min_delay = 0.0
    jitter = 0.0
    ready_selector = ".ready"

    @property
    def store(self) -> str:
        return "dummy"

    async def scrape(self, url: str) -> ProductData:
        raise NotImplementedError


@pytest.fixture
def page(monkeypatch: pytest.MonkeyPatch) -> _Page:
    p = _Page()

    class _Browser:
        async def new_page(self) -> _Page:
            return p

    class _CM:
        async def __aenter__(self) -> _Browser:
            return _Browser()

        async def __aexit__(self, *_e: object) -> None:
            pass

    mod = types.ModuleType("camoufox.async_api")
    mod.AsyncCamoufox = lambda **_kw: _CM()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "camoufox.async_api", mod)
    monkeypatch.setattr(browser_mod, "PlaywrightError", _PwErr)
    monkeypatch.setattr(browser_mod, "PlaywrightTimeoutError", _PwTimeout)
    return p


async def test_fetch_ok_and_closes_page(page: _Page) -> None:
    async with _Scraper() as s:
        soup = await s.fetch(URL)
    assert soup.title and soup.title.string == "Shop"
    assert page.closed is True
    assert page.routes == [("**/*", _block_heavy_assets)]


async def test_outside_context_raises() -> None:
    with pytest.raises(RuntimeError):
        await _Scraper().fetch(URL)


@pytest.mark.parametrize(
    ("resource_type", "expected"),
    [
        ("image", "abort"),
        ("media", "abort"),
        ("font", "abort"),
        ("document", "continue"),
        ("script", "continue"),
    ],
)
async def test_block_heavy_assets(resource_type: str, expected: str) -> None:
    action = ""

    class _Route:
        request = type("Req", (), {"resource_type": resource_type})()

        async def abort(self) -> None:
            nonlocal action
            action = "abort"

        async def continue_(self) -> None:
            nonlocal action
            action = "continue"

    await _block_heavy_assets(_Route())  # type: ignore[arg-type]
    assert action == expected


@pytest.mark.parametrize(
    ("status", "exc"),
    [
        (404, ScraperNotFound),
        (410, ScraperNotFound),
        (429, ScraperRateLimit),
        (500, ScraperServerError),
    ],
)
async def test_status_codes(page: _Page, status: int, exc: type[ScraperError]) -> None:
    page.status = status
    async with _Scraper() as s:
        with pytest.raises(exc):
            await s.fetch(URL)


@pytest.mark.parametrize(
    ("err", "exc"), [(_PwTimeout(), ScraperTimeout), (_PwErr(), ScraperError)]
)
async def test_nav_errors(
    page: _Page, err: BaseException, exc: type[ScraperError]
) -> None:
    page.exc = err
    async with _Scraper() as s:
        with pytest.raises(exc):
            await s.fetch(URL)


async def test_turnstile_click_and_blocked_cooldown(
    page: _Page, monkeypatch: pytest.MonkeyPatch, sleeps: list[float]
) -> None:
    class _El:
        async def bounding_box(self) -> dict[str, float]:
            return {"x": 10.0, "y": 20.0, "width": 100.0, "height": 40.0}

    class _Frame:
        url = "https://challenges.cloudflare.com/turnstile"

        async def frame_element(self) -> _El:
            return _El()

    page.frames = [_Frame()]
    page.ready_after = 999

    t = 0.0
    monkeypatch.setattr(
        asyncio, "get_running_loop", lambda: type("L", (), {"time": lambda self: t})()
    )

    async def _sleep(s: float) -> None:
        nonlocal t
        t += s

    monkeypatch.setattr(
        asyncio, "get_running_loop", lambda: type("L", (), {"time": lambda self: t})()
    )
    monkeypatch.setattr(asyncio, "sleep", _sleep)

    async with _Scraper() as s:
        with pytest.raises(ScraperBlocked):
            await s.fetch(URL)
        page.ready_after = 0
        await s.fetch(URL)

    assert page.clicks == [(40.0, 40.0)] * 4
    assert sleeps[0] == DEFAULT_COOLDOWN
