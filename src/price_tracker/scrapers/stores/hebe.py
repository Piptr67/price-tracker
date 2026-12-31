from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from typing import Any

from bs4 import BeautifulSoup
from pydantic import ValidationError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.browser import BrowserScraper
from price_tracker.scrapers.exceptions import ScraperParseError

READY_SELECTOR = 'script[type="application/ld+json"]'
SALE_WHOLE_SELECTOR = ".price-product__sales .price-product__whole"
SALE_DECIMAL_SELECTOR = ".price-product__sales .price-product__decimal"


class HebeScraper(BrowserScraper):
    ready_selector = READY_SELECTOR

    store = "hebe"
    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)
        product = self._product_json(soup, url)

        try:
            offer = product["offers"]
            brand = product["brand"]
            brand_name = brand[0]["name"] if isinstance(brand, list) else brand["name"]
            price = self._extract_price(soup, offer)
            return ProductData(
                url=url,
                brand=brand_name,
                name=product["name"],
                price=price,
                currency=offer["priceCurrency"],
                in_stock=offer["availability"].endswith("/InStock"),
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

    @staticmethod
    def _extract_price(soup: BeautifulSoup, offer: dict[str, Any]) -> Decimal:
        whole_el = soup.select_one(SALE_WHOLE_SELECTOR)
        decimal_el = soup.select_one(SALE_DECIMAL_SELECTOR)
        if whole_el is not None and decimal_el is not None:
            whole = whole_el.get_text(strip=True).replace("\xa0", "").replace(" ", "")
            decimal = decimal_el.get_text(strip=True)
            return Decimal(f"{whole}.{decimal}")
        return Decimal(str(offer["price"]))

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
