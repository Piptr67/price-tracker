from __future__ import annotations

import asyncio
import logging
import multiprocessing
import os
import shutil
import sys
from abc import ABC, abstractmethod
from contextlib import nullcontext
from typing import Any, Literal, Self, cast

from bs4 import BeautifulSoup
from playwright.async_api import Browser, Page, Route
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.base import DEFAULT_COOLDOWN
from price_tracker.scrapers.exceptions import (
    ScraperBlocked,
    ScraperError,
    ScraperNotFound,
    ScraperRateLimit,
    ScraperServerError,
    ScraperTimeout,
)
from price_tracker.scrapers.rate_limiter import RateLimiter

log = logging.getLogger(__name__)

NAVIGATION_TIMEOUT_MS = 30_000
READY_TIMEOUT_S = 25
TURNSTILE_CLICK_AFTER_S = (3, 7, 11, 17)
TURNSTILE_CHECKBOX_OFFSET_X = 30
TAILSCALE_SOCKS_PROXY = os.getenv("TAILSCALE_SOCKS_PROXY", "socks5://127.0.0.1:1055")
PROXY_ENABLED = bool(os.getenv("TS_AUTHKEY") or os.getenv("TAILSCALE_SOCKS_PROXY"))
BLOCKED_RESOURCE_TYPES = frozenset({"image", "media", "font"})


async def _block_heavy_assets(route: Route) -> None:
    if route.request.resource_type in BLOCKED_RESOURCE_TYPES:
        await route.abort()
    else:
        await route.continue_()


class BrowserScraper(ABC):
    """Base for JS/anti-bot-protected sites rendered via Camoufox."""

    min_delay: float = 2.0
    jitter: float = 1.0
    import_fee_due: bool | None = None
    price_includes_vat: bool | None = None
    ready_selector: str | None = None
    use_proxy: bool = False
    block_heavy_assets: bool = True

    @property
    @abstractmethod
    def store(self) -> str: ...

    def __init__(self) -> None:
        self._limiter = RateLimiter(self.min_delay, self.jitter)
        self._cm: Any = None
        self._browser: Browser | None = None
        self._page_lock = asyncio.Lock()

    async def __aenter__(self) -> Self:
        os.environ.setdefault("CAMOUFOX_VIRTUAL_DISPLAY_SIZE", "1280x800x24")
        if sys.platform == "linux":
            multiprocessing.Lock = cast(Any, nullcontext)

        from camoufox.async_api import AsyncCamoufox

        headless: bool | Literal["virtual"] = (
            "virtual" if sys.platform == "linux" and shutil.which("Xvfb") else False
        )
        kwargs: dict[str, Any] = {
            "headless": headless,
            "os": "linux",
            "humanize": True,
            "disable_coop": True,
            "i_know_what_im_doing": True,
            "window": (1280, 800),
        }
        if self.use_proxy and PROXY_ENABLED:
            kwargs["proxy"] = {"server": TAILSCALE_SOCKS_PROXY}

        camoufox_cls = cast(Any, AsyncCamoufox)
        self._cm = camoufox_cls(**kwargs)
        self._browser = await self._cm.__aenter__()
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._cm is not None:
            await self._cm.__aexit__(*exc)
            self._cm = None
            self._browser = None

    async def fetch(self, url: str) -> BeautifulSoup:
        if self._browser is None:
            raise RuntimeError(
                f"Scraper must be used as an async context manager. Cannot fetch {url}."
            )

        async with self._page_lock, self._limiter.slot(url):
            page = await self._browser.new_page()
            try:
                if self.block_heavy_assets:
                    await page.route("**/*", _block_heavy_assets)
                try:
                    response = await page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=NAVIGATION_TIMEOUT_MS,
                    )
                except PlaywrightTimeoutError as e:
                    raise ScraperTimeout(url) from e
                except PlaywrightError as e:
                    raise ScraperError(url, f"Navigation failed at {url}: {e}") from e

                if response is not None:
                    status = response.status
                    if status in (404, 410):
                        raise ScraperNotFound(url)
                    if status == 429:
                        self._limiter.delay_next(DEFAULT_COOLDOWN)
                        raise ScraperRateLimit(url)
                    if status >= 500:
                        raise ScraperServerError(url)

                html = await self._wait_for_html(page, url)
                return BeautifulSoup(html, "lxml")
            finally:
                await page.close()

    async def _wait_for_html(self, page: Page, url: str) -> str:
        if self.ready_selector is None:
            return await page.content()

        loop = asyncio.get_running_loop()
        start = loop.time()
        deadline = start + READY_TIMEOUT_S
        click_times = list(TURNSTILE_CLICK_AFTER_S)

        while loop.time() < deadline:
            try:
                if await page.query_selector(self.ready_selector):
                    return await page.content()

                if click_times and loop.time() - start >= click_times[0]:
                    click_times.pop(0)
                    await self._click_turnstile(page)
            except PlaywrightError as e:
                if "Execution context was destroyed" not in str(e):
                    raise

            await asyncio.sleep(1)

        try:
            title = await page.title()
        except PlaywrightError:
            title = "<unavailable>"
        log.warning(
            "ScraperBlocked at %s (final_url=%r, title=%r)", url, page.url, title
        )
        self._limiter.delay_next(DEFAULT_COOLDOWN)
        raise ScraperBlocked(url)

    @staticmethod
    async def _click_turnstile(page: Page) -> None:
        for frame in page.frames:
            if "challenges.cloudflare.com" in frame.url:
                el = await frame.frame_element()
                box = await el.bounding_box()
                if box and box["width"] > 0 and box["height"] > 0:
                    await page.mouse.click(
                        box["x"] + TURNSTILE_CHECKBOX_OFFSET_X,
                        box["y"] + box["height"] / 2,
                    )
                    return

    @abstractmethod
    async def scrape(self, url: str) -> ProductData: ...
