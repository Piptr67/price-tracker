import asyncio
import logging
from collections import defaultdict
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from price_tracker.db import repository
from price_tracker.db.models import Listing
from price_tracker.db.session import make_engine, make_session_factory
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.browser import BrowserScraper
from price_tracker.scrapers.exceptions import ScraperBlocked, ScraperError
from price_tracker.scrapers.registry import SCRAPERS

Scraper = BaseScraper | BrowserScraper

log = logging.getLogger(__name__)


async def check_listing(
    session: AsyncSession, scraper: Scraper, listing: Listing
) -> None:
    data = await scraper.scrape(listing.url)
    await repository.record_snapshot(session, listing.id, data)
    await session.commit()


async def check_store(
    session: AsyncSession, scraper: Scraper, listings: list[Listing]
) -> int:
    failures = 0
    for i, listing in enumerate(listings):
        try:
            await check_listing(session, scraper, listing)
        except ScraperBlocked:
            log.warning("retrying after ScraperBlocked: %s", listing.url)
            await asyncio.sleep(4)
            try:
                await check_listing(session, scraper, listing)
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
) -> int:
    try:
        async with factory() as session, SCRAPERS[store]() as scraper:
            return await check_store(session, scraper, store_listings)
    except Exception:
        log.exception("store runner failed: %s", store)
        return len(store_listings)


async def run_pass(factory: async_sessionmaker[AsyncSession]) -> int:
    async with factory() as session:
        listings = await repository.list_active_listings(session)

    by_store: defaultdict[str, list[Listing]] = defaultdict(list)
    for listing in listings:
        by_store[listing.store].append(listing)

    results = await asyncio.gather(
        *(
            _run_store(factory, store, store_listings)
            for store, store_listings in by_store.items()
        )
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
