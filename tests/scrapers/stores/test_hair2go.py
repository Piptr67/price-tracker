from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
import respx

from price_tracker.scrapers.exceptions import ScraperNotFound, ScraperParseError
from price_tracker.scrapers.stores.hair2go import Hair2GoScraper

URL = "https://hair2go.pl/pl/p/Oribe-Eternal-Curls-Shaping-Mousse-pianka-modelujaca-do-lokow-i-fal/5383"
NAME = "Oribe Eternal Curls Shaping Mousse - pianka modelująca do loków i fal"
BRAND = "Oribe"
PRICE = Decimal("199.00")

FIXTURE = Path(__file__).parent.parent.parent / "fixtures" / "hair2go_product.html"


async def test_scrape_parses_product(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(URL).respond(200, content=FIXTURE.read_bytes())

    async with Hair2GoScraper() as scraper:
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

    async with Hair2GoScraper() as scraper:
        product = await scraper.scrape(URL)

    assert product.in_stock is False


async def test_missing_brand_falls_back_to_unknown(
    respx_mock: respx.MockRouter,
) -> None:
    html = FIXTURE.read_bytes().replace(b"row manufacturer", b"row manufacturer-unused")
    respx_mock.get(URL).respond(200, content=html)

    async with Hair2GoScraper() as scraper:
        product = await scraper.scrape(URL)

    assert product.brand == "Unknown"


async def test_page_without_product_data_raises(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(URL).respond(200, text="<html><body>nothing here</body></html>")

    async with Hair2GoScraper() as scraper:
        with pytest.raises(ScraperParseError):
            await scraper.scrape(URL)


@pytest.mark.parametrize(
    "html",
    [
        pytest.param(
            (
                '<html><body><h1 itemprop="name">Item</h1>'
                '<meta itemprop="priceCurrency" content="PLN"/>'
                '<link itemprop="availability" href="https://schema.org/InStock"/>'
                "</body></html>"
            ),
            id="missing-price",
        ),
        pytest.param(
            (
                '<html><body><h1 itemprop="name">Item</h1>'
                '<span itemprop="price">199.00</span>'
                '<link itemprop="availability" href="https://schema.org/InStock"/>'
                "</body></html>"
            ),
            id="missing-currency",
        ),
        pytest.param(
            (
                '<html><body><h1 itemprop="name">Item</h1>'
                '<span itemprop="price">not-a-number</span>'
                '<meta itemprop="priceCurrency" content="PLN"/>'
                '<link itemprop="availability" href="https://schema.org/InStock"/>'
                "</body></html>"
            ),
            id="invalid-price",
        ),
    ],
)
async def test_unusable_product_data_raises(
    respx_mock: respx.MockRouter, html: str
) -> None:
    respx_mock.get(URL).respond(200, text=html)

    async with Hair2GoScraper() as scraper:
        with pytest.raises(ScraperParseError):
            await scraper.scrape(URL)


async def test_redirect_to_home_raises_not_found(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(URL).respond(301, headers={"location": "/"})
    respx_mock.get("https://hair2go.pl/").respond(200)

    async with Hair2GoScraper() as scraper:
        with pytest.raises(ScraperNotFound):
            await scraper.scrape(URL)
