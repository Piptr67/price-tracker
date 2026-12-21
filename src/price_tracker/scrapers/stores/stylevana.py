from __future__ import annotations

from decimal import Decimal, InvalidOperation

from price_tracker.models.product import ProductData
from price_tracker.scrapers.browser import BrowserScraper
from price_tracker.scrapers.exceptions import ScraperParseError

READY_SELECTOR = '.price-box, [data-price-type="finalPrice"], .product-info-price'
BRAND_SELECTOR = (
    '.product-brand-wrapper .product-brand, [itemprop="brand"] [itemprop="name"]'
)


class StylevanaScraper(BrowserScraper):
    use_proxy = True
    ready_selector = READY_SELECTOR
    block_heavy_assets: bool = False

    store = "stylevana"
    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)

        name_el = soup.select_one("h1")
        amount_el = soup.select_one(
            'meta[property="product:price:amount"], meta[itemprop="price"]'
        )
        currency_el = soup.select_one(
            'meta[property="product:price:currency"], meta[itemprop="priceCurrency"]'
        )

        if name_el is None or amount_el is None or currency_el is None:
            raise ScraperParseError(url, f"Name or price metadata not found on {url}")

        raw_amount = str(amount_el.get("content", "")).strip()
        try:
            price = Decimal(raw_amount)
        except InvalidOperation as e:
            raise ScraperParseError(
                url, f"Could not parse price from {raw_amount!r}"
            ) from e

        brand_el = soup.select_one(BRAND_SELECTOR)
        brand = (
            (brand_el.get_text(strip=True) or str(brand_el.get("content", "")).strip())
            if brand_el
            else "Unknown"
        )

        return ProductData(
            url=url,
            brand=brand or "Unknown",
            name=name_el.get_text(strip=True),
            price=price,
            currency=str(currency_el.get("content", "")).strip(),
            in_stock=soup.select_one(".stock.unavailable") is None,
            import_fee_due=self.import_fee_due,
            price_includes_vat=self.price_includes_vat,
        )
