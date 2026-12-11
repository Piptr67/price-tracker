from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from price_tracker.scrapers.exceptions import ScraperError
from price_tracker.scrapers.stores.stylevana import StylevanaScraper

URL = "https://www.stylevana.com/pl_PL/dr-althea-345-relief-cream-50ml31741.html"
NAME_PREFIX = "Dr. Althea - 345 Relief Cream"
BRAND = "Dr. Althea"
PRICE = Decimal("82.92")

FIXTURE = Path(__file__).parent.parent.parent / "fixtures" / "stylevana_product.html"


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _patch_fetch(
    monkeypatch: pytest.MonkeyPatch, scraper: StylevanaScraper, html: str
) -> None:
    async def _fake_fetch(_url: str) -> BeautifulSoup:
        return _soup(html)

    monkeypatch.setattr(scraper, "fetch", _fake_fetch)


async def test_scrape_parses_product(monkeypatch: pytest.MonkeyPatch) -> None:
    html = FIXTURE.read_text(encoding="utf-8")

    async with StylevanaScraper() as scraper:
        _patch_fetch(monkeypatch, scraper, html)
        product = await scraper.scrape(URL)

    assert product.name.startswith(NAME_PREFIX)
    assert product.brand == BRAND
    assert product.price == PRICE
    assert product.currency == "PLN"
    assert product.in_stock is True
    assert product.url == URL
    assert product.import_fee_due is False
    assert product.price_includes_vat is True


async def test_out_of_stock(monkeypatch: pytest.MonkeyPatch) -> None:
    html = FIXTURE.read_text(encoding="utf-8").replace(
        "</body>", '<div class="stock unavailable">Out of stock</div></body>'
    )

    async with StylevanaScraper() as scraper:
        _patch_fetch(monkeypatch, scraper, html)
        product = await scraper.scrape(URL)

    assert product.in_stock is False


async def test_missing_brand_falls_back_to_unknown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    html = (
        FIXTURE.read_text(encoding="utf-8")
        .replace('class="product-brand"', 'class="product-brand-unused"')
        .replace('itemprop="name"', 'itemprop="unused-name"')
    )

    async with StylevanaScraper() as scraper:
        _patch_fetch(monkeypatch, scraper, html)
        product = await scraper.scrape(URL)

    assert product.brand == "Unknown"


async def test_page_without_product_data_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with StylevanaScraper() as scraper:
        _patch_fetch(monkeypatch, scraper, "<html><body>nothing here</body></html>")
        with pytest.raises(ScraperError):
            await scraper.scrape(URL)


@pytest.mark.parametrize(
    "html",
    [
        pytest.param(
            (
                "<html><body><h1>Item</h1>"
                '<meta property="product:price:currency" content="PLN"/>'
                "</body></html>"
            ),
            id="missing-price-amount",
        ),
        pytest.param(
            (
                "<html><body><h1>Item</h1>"
                '<meta property="product:price:amount" content="82.92"/>'
                "</body></html>"
            ),
            id="missing-price-currency",
        ),
        pytest.param(
            (
                "<html><body><h1>Item</h1>"
                '<meta property="product:price:amount" content="not-a-number"/>'
                '<meta property="product:price:currency" content="PLN"/>'
                "</body></html>"
            ),
            id="invalid-price-amount",
        ),
    ],
)
async def test_unusable_price_metadata_raises(
    monkeypatch: pytest.MonkeyPatch, html: str
) -> None:
    async with StylevanaScraper() as scraper:
        _patch_fetch(monkeypatch, scraper, html)
        with pytest.raises(ScraperError):
            await scraper.scrape(URL)


async def test_fetch_error_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _failing_fetch(_url: str) -> BeautifulSoup:
        raise ScraperError(URL, "blocked")

    async with StylevanaScraper() as scraper:
        monkeypatch.setattr(scraper, "fetch", _failing_fetch)
        with pytest.raises(ScraperError):
            await scraper.scrape(URL)
