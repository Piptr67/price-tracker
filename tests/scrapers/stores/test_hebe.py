from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from bs4 import BeautifulSoup

from price_tracker.scrapers.exceptions import ScraperError, ScraperParseError
from price_tracker.scrapers.stores.hebe import HebeScraper

URL = "https://www.hebe.pl/curaprox-pasta-do-zebow-75ml-000000000000304611.html"
NAME = "Curaprox ENZYCAL ZERO"
BRAND = "Curaprox"
PRICE = Decimal("20.69")

FIXTURE = Path(__file__).parent.parent.parent / "fixtures" / "hebe_product.html"

PRODUCT = {"@type": "Product", "name": "X", "brand": [{"name": "B"}]}


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _page(product: dict[str, Any]) -> str:
    return f'<script type="application/ld+json">{json.dumps(product)}</script>'


def _patch_fetch(
    monkeypatch: pytest.MonkeyPatch, scraper: HebeScraper, html: str
) -> None:
    async def _fake_fetch(_url: str) -> BeautifulSoup:
        return _soup(html)

    monkeypatch.setattr(scraper, "fetch", _fake_fetch)


async def test_scrape_parses_product(monkeypatch: pytest.MonkeyPatch) -> None:
    html = FIXTURE.read_text(encoding="utf-8")

    scraper = HebeScraper()
    _patch_fetch(monkeypatch, scraper, html)
    product = await scraper.scrape(URL)

    assert product.name == NAME
    assert product.brand == BRAND
    assert product.price == PRICE
    assert product.currency == "PLN"
    assert product.in_stock is True
    assert product.url == URL
    assert product.import_fee_due is False
    assert product.price_includes_vat is True


async def test_out_of_stock(monkeypatch: pytest.MonkeyPatch) -> None:
    html = FIXTURE.read_text(encoding="utf-8")
    assert "schema.org/InStock" in html
    html = html.replace("schema.org/InStock", "schema.org/OutOfStock")

    scraper = HebeScraper()
    _patch_fetch(monkeypatch, scraper, html)
    product = await scraper.scrape(URL)

    assert product.in_stock is False


async def test_page_without_json_ld_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    scraper = HebeScraper()
    _patch_fetch(monkeypatch, scraper, "<html><body>nothing here</body></html>")
    with pytest.raises(ScraperParseError):
        await scraper.scrape(URL)


@pytest.mark.parametrize(
    "product",
    [
        pytest.param({**PRODUCT, "offers": {}}, id="empty-offers"),
        pytest.param({**PRODUCT, "offers": {"priceCurrency": "PLN"}}, id="no-price"),
        pytest.param(
            {
                **PRODUCT,
                "brand": [],
                "offers": {
                    "price": 10,
                    "priceCurrency": "PLN",
                    "availability": "http://schema.org/InStock",
                },
            },
            id="empty-brand-list",
        ),
    ],
)
async def test_unusable_product_data_raises(
    monkeypatch: pytest.MonkeyPatch, product: dict[str, Any]
) -> None:
    scraper = HebeScraper()
    _patch_fetch(monkeypatch, scraper, _page(product))
    with pytest.raises(ScraperParseError):
        await scraper.scrape(URL)


async def test_fetch_error_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _failing_fetch(_url: str) -> BeautifulSoup:
        raise ScraperError(URL, "blocked")

    scraper = HebeScraper()
    monkeypatch.setattr(scraper, "fetch", _failing_fetch)
    with pytest.raises(ScraperError):
        await scraper.scrape(URL)


async def test_falls_back_to_json_ld_price_without_sale_dom(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    html = FIXTURE.read_text(encoding="utf-8").replace(
        "price-product__sales", "price-product__sales-unused"
    )

    scraper = HebeScraper()
    _patch_fetch(monkeypatch, scraper, html)
    product = await scraper.scrape(URL)

    assert product.price == Decimal("25.99")
