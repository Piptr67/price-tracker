from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from price_tracker.models.product import ProductData
from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.exceptions import ScraperParseError


class _ZikoBaseScraper(BaseScraper):
    headers = {**BaseScraper.headers, "Accept-Language": "pl-PL,pl;q=0.9"}
    min_delay = 2.0
    jitter = 1.0

    import_fee_due = False
    price_includes_vat = True

    async def scrape(self, url: str) -> ProductData:
        soup = await self.fetch(url)

        try:
            name_el = soup.select_one("h1[itemprop='name']")
            price_el = soup.select_one("[itemprop='price']")
            currency_el = soup.select_one("[itemprop='priceCurrency']")
            avail_el = soup.select_one("[itemprop='availability']")
            brand_el = soup.select_one(
                "[itemprop='brand'] [itemprop='name'], "
                "[data-dictionary='28'].option.active"
            )

            if not (name_el and price_el and currency_el and avail_el):
                raise ScraperParseError(url, f"Missing required microdata at {url}")

            price_raw = str(price_el.get("content") or price_el.get_text(strip=True))
            availability = str(avail_el.get("href") or avail_el.get("content") or "")
            currency = str(currency_el["content"])
            brand = (
                str(brand_el.get("content") or brand_el.get_text(strip=True))
                if brand_el
                else None
            )

            return ProductData(
                name=name_el.get_text(strip=True),
                brand=brand,
                price=Decimal(price_raw.replace(",", ".")),
                currency=currency,
                in_stock=availability.endswith("/InStock"),
                url=url,
                import_fee_due=self.import_fee_due,
                price_includes_vat=self.price_includes_vat,
            )
        except (
            KeyError,
            TypeError,
            AttributeError,
            InvalidOperation,
            ValidationError,
        ) as e:
            raise ScraperParseError(url, f"Unexpected product data at {url}") from e


class ZikoAptekaScraper(_ZikoBaseScraper):
    store = "zikoapteka"


class ZikoDermoScraper(_ZikoBaseScraper):
    store = "zikodermo"
