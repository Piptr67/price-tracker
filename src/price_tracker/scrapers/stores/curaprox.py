import json
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from bs4 import BeautifulSoup
from pydantic import ValidationError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.exceptions import ScraperParseError


class CuraproxScraper(BaseScraper):
    headers = {**BaseScraper.headers, "Accept-Language": "pl-PL,pl;q=0.9"}
    min_delay = 2.0
    jitter = 1.0

    store = "curaprox"
    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)
        product = self._product_json(soup, url)

        try:
            offer = product["offers"]
            return ProductData(
                name=product["name"],
                brand=product["brand"]["name"],
                price=Decimal(str(offer["price"])),
                currency=offer["priceCurrency"],
                in_stock=offer["availability"].endswith("/InStock"),
                url=url,
                import_fee_due=self.import_fee_due,
                price_includes_vat=self.price_includes_vat,
            )
        except (
            KeyError,
            TypeError,
            InvalidOperation,
            ValidationError,
        ) as e:
            raise ScraperParseError(url, f"Unexpected product data at {url}") from e

    def _is_not_found(self, response: httpx.Response) -> bool:
        return response.url.path == "/"

    @staticmethod
    def _product_json(soup: BeautifulSoup, url: str) -> dict[str, Any]:
        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(tag.get_text(), strict=False)
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            if data.get("@type") == "Product":
                return data
            graph = data.get("@graph")
            if isinstance(graph, list):
                for item in graph:
                    if isinstance(item, dict) and item.get("@type") == "Product":
                        return item
        raise ScraperParseError(url, f"No Product JSON-LD found at {url}")
