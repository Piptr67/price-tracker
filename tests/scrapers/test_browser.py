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
from price_tracker.scrapers.browser import BrowserScraper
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


class _PwTimeout(_PwErr):
    pass


@dataclass
class _Page:
    url: str = URL
    status: int = 200
    exc: BaseException | None = None
    content_exc: BaseException | None = None
    query_errors: list[BaseException] = field(default_factory=list)
    html: str = "<html><title>Shop</title><div class='ready'/></html>"
    clicks: list[tuple[float, float]] = field(default_factory=list)
    frames: list[Any] = field(default_factory=list)
    ready_after: int = 0
    _q: int = 0
    closed: bool = False

    async def goto(self, _u: str, **_kw: Any) -> Any:
        if self.exc:
            raise self.exc
        return type("R", (), {"status": self.status})()

    async def query_selector(self, _s: str) -> object | None:
        if self.query_errors:
            raise self.query_errors.pop(0)
        self._q += 1
        return object() if self._q > self.ready_after else None

    async def title(self) -> str:
        return "Shop"

    async def content(self) -> str:
        if self.content_exc:
            raise self.content_exc
        return self.html

    async def route(self, pattern: str, handler: Any) -> None:
        pass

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
    import_fee_due = False
    price_includes_vat = False
    store = "dummy"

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

    mod = types.ModuleType("camoucat")
    mod.AsyncCamoucat = lambda **_kw: _CM()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "camoucat", mod)
    monkeypatch.setattr(browser_mod, "PlaywrightError", _PwErr)
    monkeypatch.setattr(browser_mod, "PlaywrightTimeoutError", _PwTimeout)
    return p


async def test_fetch_ok_and_closes_page(page: _Page) -> None:
    async with _Scraper() as s:
        soup = await s.fetch(URL)
    assert soup.title and soup.title.string == "Shop"
    assert page.closed is True


async def test_outside_context_raises() -> None:
    with pytest.raises(RuntimeError):
        await _Scraper().fetch(URL)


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
        with pytest.raises(ScraperError) as exc_info:
            await s.fetch(URL)
    assert type(exc_info.value) is exc
    assert page.closed is True


async def test_403_waits_for_ready_selector(page: _Page) -> None:
    page.status = 403
    async with _Scraper() as s:
        soup = await s.fetch(URL)
    assert soup.title and soup.title.string == "Shop"
    assert page.closed is True


async def test_429_delays_next_request(page: _Page, sleeps: list[float]) -> None:
    page.status = 429
    async with _Scraper() as s:
        with pytest.raises(ScraperRateLimit):
            await s.fetch(URL)
        page.status = 200
        await s.fetch(URL)

    assert sleeps == [DEFAULT_COOLDOWN]
    assert page.closed is True


@pytest.mark.parametrize(
    ("err", "exc"), [(_PwTimeout(), ScraperTimeout), (_PwErr(), ScraperError)]
)
async def test_nav_errors(
    page: _Page, err: BaseException, exc: type[ScraperError]
) -> None:
    page.exc = err
    async with _Scraper() as s:
        with pytest.raises(ScraperError) as exc_info:
            await s.fetch(URL)
    assert type(exc_info.value) is exc
    assert page.closed is True


@pytest.mark.parametrize("fail_in", ["content", "query"])
async def test_wait_for_html_error_wraps_in_scraper_error(
    page: _Page, fail_in: str
) -> None:
    if fail_in == "content":
        page.content_exc = _PwErr("boom")
    else:
        page.query_errors = [_PwErr("Target crashed")]

    async with _Scraper() as s:
        with pytest.raises(ScraperError) as exc_info:
            await s.fetch(URL)

    assert type(exc_info.value) is ScraperError
    assert page.closed is True


async def test_execution_context_destroyed_retries(
    page: _Page, monkeypatch: pytest.MonkeyPatch
) -> None:
    page.query_errors = [_PwErr("Execution context was destroyed")]

    async def _sleep(_s: float) -> None:
        pass

    monkeypatch.setattr(asyncio, "sleep", _sleep)

    async with _Scraper() as s:
        soup = await s.fetch(URL)

    assert soup.title and soup.title.string == "Shop"
    assert page.closed is True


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
        assert page.closed is True
        page.ready_after = 0
        await s.fetch(URL)

    assert page.clicks == [(40.0, 40.0)] * 4
    assert sleeps == [DEFAULT_COOLDOWN]
