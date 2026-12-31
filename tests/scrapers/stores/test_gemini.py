import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import respx

from price_tracker.scrapers.exceptions import ScraperNotFound, ScraperParseError
from price_tracker.scrapers.stores.gemini import GeminiScraper

URL = "https://gemini.pl/curaprox-enzycal-1450-pasta-do-zebow-z-enzymami-75-ml-0130470"
NAME = "Curaprox Enzycal 1450, pasta do zębów z enzymami, 75 ml"
BRAND = "Curaprox"
PRICE = Decimal("25.99")

FIXTURE = Path(__file__).parent.parent.parent / "fixtures" / "gemini_product.html"

PRODUCT = {"@type": "Product", "name": "X", "brand": {"name": "B"}}


def _page(product: dict[str, Any]) -> str:
    payload = {"@context": "https://schema.org", "@graph": [product]}
    return f'<script type="application/ld+json">{json.dumps(payload)}</script>'


async def test_scrape_parses_product(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(URL).respond(200, content=FIXTURE.read_bytes())

    async with GeminiScraper() as scraper:
        product = await scraper.scrape(URL)

    assert product.name == NAME
    assert product.brand == BRAND
    assert product.price == PRICE
    assert product.currency == "PLN"
    assert product.in_stock is True
    assert product.url == URL
    assert product.import_fee_due is False
    assert product.price_includes_vat is True


async def test_out_of_stock(respx_mock: respx.MockRouter) -> None:
    html = FIXTURE.read_bytes()
    assert b"schema.org/InStock" in html
    respx_mock.get(URL).respond(
        200, content=html.replace(b"schema.org/InStock", b"schema.org/OutOfStock")
    )

    async with GeminiScraper() as scraper:
        product = await scraper.scrape(URL)

    assert product.in_stock is False


async def test_page_without_json_ld_raises(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(URL).respond(200, text="<html><body>nothing here</body></html>")

    async with GeminiScraper() as scraper:
        with pytest.raises(ScraperParseError):
            await scraper.scrape(URL)


@pytest.mark.parametrize(
    "product",
    [
        pytest.param({**PRODUCT, "offers": {}}, id="empty-offers"),
        pytest.param({**PRODUCT, "offers": {"priceCurrency": "PLN"}}, id="no-price"),
    ],
)
async def test_unusable_product_data_raises(
    respx_mock: respx.MockRouter, product: dict[str, Any]
) -> None:
    respx_mock.get(URL).respond(200, text=_page(product))

    async with GeminiScraper() as scraper:
        with pytest.raises(ScraperParseError):
            await scraper.scrape(URL)


async def test_redirect_to_home_raises_not_found(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(URL).respond(301, headers={"location": "/"})
    respx_mock.get("https://gemini.pl/").respond(200)

    async with GeminiScraper() as scraper:
        with pytest.raises(ScraperNotFound):
            await scraper.scrape(URL)
