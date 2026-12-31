import json
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from bs4 import BeautifulSoup
from pydantic import ValidationError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.exceptions import ScraperParseError


class DozScraper(BaseScraper):
    headers = {**BaseScraper.headers, "Accept-Language": "pl-PL,pl;q=0.9"}
    min_delay = 2.0
    jitter = 1.0

    store = "doz"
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
        return "p" not in response.url.path.split("/")

    @staticmethod
    def _product_json(soup: BeautifulSoup, url: str) -> dict[str, Any]:
        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                raw = json.loads(tag.get_text(), strict=False)
            except json.JSONDecodeError:
                continue

            items = raw if isinstance(raw, list) else [raw]
            for data in items:
                if not isinstance(data, dict):
                    continue
                if data.get("@type") == "Product":
                    return data
                if data.get("@type") == "ProductGroup":
                    variants = data.get("hasVariant", [])
                    product_id = url.rstrip("/").rsplit("-", 1)[-1]
                    for variant in variants:
                        if not isinstance(variant, dict):
                            continue
                        if str(variant.get("sku", "")) == product_id or url in str(
                            variant.get("url", "")
                        ):
                            return {
                                **variant,
                                "brand": variant.get("brand") or data.get("brand"),
                                "name": variant.get("name") or data.get("name"),
                            }
        raise ScraperParseError(url, f"No Product JSON-LD found at {url}")
