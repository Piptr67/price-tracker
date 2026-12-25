from __future__ import annotations

from decimal import Decimal, InvalidOperation

from price_tracker.models.product import ProductData
from price_tracker.scrapers.browser import BrowserScraper
from price_tracker.scrapers.exceptions import ScraperParseError

READY_SELECTOR = 'div[itemprop="offers"] meta[itemprop="price"]'


class SephoraScraper(BrowserScraper):
    use_proxy = False
    ready_selector = READY_SELECTOR

    store = "sephora"
    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)

        offer = soup.select_one('div[itemprop="offers"]')
        if offer is None:
            raise ScraperParseError(url, f"Offer metadata not found on {url}")

        name_el = offer.select_one('meta[itemprop="name"]') or soup.select_one("h1")
        amount_el = offer.select_one('meta[itemprop="price"]')
        currency_el = offer.select_one('meta[itemprop="priceCurrency"]')

        if name_el is None or amount_el is None or currency_el is None:
            raise ScraperParseError(url, f"Name or price metadata not found on {url}")

        raw_amount = str(amount_el.get("content", "")).strip()
        try:
            price = Decimal(raw_amount)
        except InvalidOperation as e:
            raise ScraperParseError(
                url, f"Could not parse price from {raw_amount!r}"
            ) from e

        brand_el = soup.select_one(
            '[itemprop="brand"] [itemprop="name"], [itemprop="brand"]'
        )
        brand = (
            (brand_el.get_text(strip=True) or str(brand_el.get("content", "")).strip())
            if brand_el
            else "Unknown"
        )

        raw_name = (
            str(name_el.get("content", ""))
            if name_el.name == "meta"
            else name_el.get_text(" ", strip=True)
        )
        name = " ".join(raw_name.split())

        availability_el = offer.select_one('meta[itemprop="availability"]')
        in_stock = (
            "InStock" in str(availability_el.get("content", ""))
            if availability_el
            else False
        )

        return ProductData(
            url=url,
            brand=brand or "Unknown",
            name=name,
            price=price,
            currency=str(currency_el.get("content", "")).strip(),
            in_stock=in_stock,
            import_fee_due=self.import_fee_due,
            price_includes_vat=self.price_includes_vat,
        )
