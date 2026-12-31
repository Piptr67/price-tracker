from __future__ import annotations

from decimal import Decimal, InvalidOperation

import httpx
from pydantic import ValidationError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.exceptions import ScraperParseError


class Hair2GoScraper(BaseScraper):
    headers = {**BaseScraper.headers, "Accept-Language": "pl-PL,pl;q=0.9"}
    min_delay = 2.0
    jitter = 1.0

    store = "hair2go"
    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)

        name_el = soup.select_one('h1[itemprop="name"]')
        price_el = soup.select_one('[itemprop="price"]')
        currency_el = soup.select_one('meta[itemprop="priceCurrency"]')
        availability_el = soup.select_one('link[itemprop="availability"]')

        if (
            name_el is None
            or price_el is None
            or currency_el is None
            or availability_el is None
        ):
            raise ScraperParseError(url, f"Missing product metadata at {url}")

        raw_price = str(price_el.get("content", "")).strip() or price_el.get_text(
            strip=True
        )
        try:
            price = Decimal(raw_price)
        except InvalidOperation as e:
            raise ScraperParseError(
                url, f"Could not parse price from {raw_price!r}"
            ) from e

        brand_el = soup.select_one(".row.manufacturer a")
        brand = brand_el.get_text(strip=True) if brand_el else "Unknown"

        try:
            return ProductData(
                name=name_el.get_text(strip=True),
                brand=brand or "Unknown",
                price=price,
                currency=str(currency_el.get("content", "")).strip(),
                in_stock=str(availability_el.get("href", "")).endswith("/InStock"),
                url=url,
                import_fee_due=self.import_fee_due,
                price_includes_vat=self.price_includes_vat,
            )
        except ValidationError as e:
            raise ScraperParseError(url, f"Unexpected product data at {url}") from e

    def _is_not_found(self, response: httpx.Response) -> bool:
        return response.url.path in ("/", "/pl/")
