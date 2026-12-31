import asyncio
import logging
from collections import defaultdict
from decimal import Decimal
from typing import Any

from playwright.async_api import Browser
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from price_tracker.db import repository
from price_tracker.db.models import Listing
from price_tracker.db.session import make_engine, make_session_factory
from price_tracker.pricing import fetch_rates, price_to_pay_pln
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.browser import BrowserScraper, open_browser
from price_tracker.scrapers.exceptions import ScraperBlocked, ScraperError
from price_tracker.scrapers.registry import SCRAPERS

Scraper = BaseScraper | BrowserScraper

log = logging.getLogger(__name__)


async def check_listing(
    session: AsyncSession,
    scraper: Scraper,
    listing: Listing,
    rates: dict[str, Decimal],
) -> None:
    data = await scraper.scrape(listing.url)

    code = data.currency.upper()
    if code not in rates or "EUR" not in rates:
        rates.update(await fetch_rates({code}))

    pln = price_to_pay_pln(
        data.price,
        data.currency,
        rates,
        import_fee_due=data.import_fee_due,
        price_includes_vat=data.price_includes_vat,
    )
    await repository.record_snapshot(session, listing.id, data, price_pln=pln)
    await session.commit()


async def check_store(
    session: AsyncSession,
    scraper: Scraper,
    listings: list[Listing],
    rates: dict[str, Decimal],
) -> int:
    failures = 0
    for i, listing in enumerate(listings):
        try:
            await check_listing(session, scraper, listing, rates)
        except ScraperBlocked:
            log.warning("retrying after ScraperBlocked: %s", listing.url)
            await asyncio.sleep(4)
            try:
                await check_listing(session, scraper, listing, rates)
            except ScraperError as e:
                log.warning("%s (%s): %s", type(e).__name__, e, listing.url)
                failures += len(listings) - i
                break
            else:
                log.info("ok: %s", listing.url)
        except ScraperError as e:
            log.warning("%s (%s): %s", type(e).__name__, e, listing.url)
            failures += 1
        else:
            log.info("ok: %s", listing.url)
    return failures


async def _run_store(
    factory: async_sessionmaker[AsyncSession],
    store: str,
    store_listings: list[Listing],
    rates: dict[str, Decimal],
    browser: Browser | None = None,
) -> int:
    try:
        scraper_cls = SCRAPERS[store]
        if issubclass(scraper_cls, BrowserScraper):
            async with factory() as session, scraper_cls(browser=browser) as scraper:
                return await check_store(session, scraper, store_listings, rates)
        async with factory() as session, scraper_cls() as scraper:
            return await check_store(session, scraper, store_listings, rates)
    except Exception:
        log.exception("store runner failed: %s", store)
        return len(store_listings)


async def _run_browser_stores(
    factory: async_sessionmaker[AsyncSession],
    browser_stores: list[tuple[str, list[Listing]]],
    rates: dict[str, Decimal],
) -> int:
    if not browser_stores:
        return 0

    failures = 0
    entered = False
    try:
        async with open_browser(use_proxy=True) as browser:
            entered = True
            for store, store_listings in browser_stores:
                failures += await _run_store(
                    factory, store, store_listings, rates, browser=browser
                )
    except Exception:
        if not entered:
            log.exception("browser launch failed")
            return sum(len(items) for _, items in browser_stores)
        log.exception("browser shutdown failed")
    return failures


async def run_pass(factory: async_sessionmaker[AsyncSession]) -> int:
    async with factory() as session:
        listings = await repository.list_active_listings(session)

    rates = await fetch_rates({"EUR", "USD", "GBP", "KRW"})

    by_store: defaultdict[str, list[Listing]] = defaultdict(list)
    for listing in listings:
        by_store[listing.store].append(listing)

    http_stores: list[tuple[str, list[Listing]]] = []
    browser_stores: list[tuple[str, list[Listing]]] = []

    for store, store_listings in by_store.items():
        scraper_cls = SCRAPERS.get(store)
        if scraper_cls is not None and issubclass(scraper_cls, BrowserScraper):
            browser_stores.append((store, store_listings))
        else:
            http_stores.append((store, store_listings))

    results = await asyncio.gather(
        *(
            _run_store(factory, store, store_listings, rates)
            for store, store_listings in http_stores
        ),
        _run_browser_stores(factory, browser_stores, rates),
    )
    failures = sum(results)

    log.info("checked %d listings, %d failed", len(listings), failures)
    return failures


async def _run() -> int:
    engine = make_engine()
    try:
        return await run_pass(make_session_factory(engine))
    finally:
        await engine.dispose()


def handler(event: dict[str, Any], context: Any) -> dict[str, int]:
    logging.getLogger("price_tracker").setLevel(logging.INFO)
    failures = asyncio.run(_run())
    return {"failures": failures}


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    if asyncio.run(_run()):
        raise SystemExit(1)
