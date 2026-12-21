import json
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from bs4 import BeautifulSoup
from pydantic import ValidationError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.exceptions import ScraperParseError


class YesStyleScraper(BaseScraper):
    headers = {**BaseScraper.headers, "Accept-Language": "en-US,en;q=0.9"}
    min_delay = 6.0
    jitter = 1.5

    store = "yesstyle"
    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)
        product = self._product_json(soup, url)

        try:
            offer = self._extract_offer(product["offers"])
            brand = product["brand"]
            brand_name = brand["name"] if isinstance(brand, dict) else str(brand)

            return ProductData(
                name=product["name"],
                brand=brand_name,
                price=Decimal(str(offer["price"])),
                currency=offer["priceCurrency"],
                in_stock=str(offer.get("availability", "")).endswith("/InStock"),
                url=url,
                import_fee_due=self.import_fee_due,
                price_includes_vat=self.price_includes_vat,
            )
        except (
            KeyError,
            IndexError,
            TypeError,
            InvalidOperation,
            ValidationError,
        ) as e:
            raise ScraperParseError(url, f"Unexpected product data at {url}") from e

    def _is_not_found(self, response: httpx.Response) -> bool:
        return "pid." not in response.url.path

    @staticmethod
    def _extract_offer(offers: Any) -> dict[str, Any]:
        if isinstance(offers, list):
            if not offers:
                raise IndexError("Empty offers list")
            if isinstance(offers[0], dict):
                return offers[0]
            raise TypeError(f"Unsupported offer element type: {type(offers[0])}")
        if isinstance(offers, dict):
            return offers
        raise TypeError(f"Unsupported offers type: {type(offers)}")

    @staticmethod
    def _product_json(soup: BeautifulSoup, url: str) -> dict[str, Any]:
        for tag in soup.find_all("script", type="application/ld+json"):
            raw = tag.string or tag.get_text()
            if not raw:
                continue
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue

            candidates = (
                data
                if isinstance(data, list)
                else data.get("@graph", [data])
                if isinstance(data, dict)
                else []
            )
            for item in candidates:
                if isinstance(item, dict) and item.get("@type") == "Product":
                    return item

        raise ScraperParseError(url, f"No Product JSON-LD found at {url}")
