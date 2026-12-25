from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from price_tracker.scrapers.exceptions import ScraperError, ScraperParseError
from price_tracker.scrapers.stores.sephora import SephoraScraper

URL = "https://www.sephora.pl/p/atobarrier365-foaming-cleanser---pianka-oczyszczajaca-i-rownowazaca-ph-783262.html"
NAME_PREFIX = "ATOBARRIER365 Foaming Cleanser"
BRAND = "AESTURA"
PRICE = Decimal("58.9")

FIXTURE = Path(__file__).parent.parent.parent / "fixtures" / "sephora_product.html"


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _patch_fetch(
    monkeypatch: pytest.MonkeyPatch, scraper: SephoraScraper, html: str
) -> None:
    async def _fake_fetch(_url: str) -> BeautifulSoup:
        return _soup(html)

    monkeypatch.setattr(scraper, "fetch", _fake_fetch)


async def test_scrape_parses_product(monkeypatch: pytest.MonkeyPatch) -> None:
    html = FIXTURE.read_text(encoding="utf-8")

    scraper = SephoraScraper()
    _patch_fetch(monkeypatch, scraper, html)
    product = await scraper.scrape(URL)

    assert product.name.startswith(NAME_PREFIX)
    assert "150 ml" in product.name
    assert product.brand == BRAND
    assert product.price == PRICE
    assert product.currency == "PLN"
    assert product.in_stock is True
    assert product.url == URL
    assert product.import_fee_due is False
    assert product.price_includes_vat is True


async def test_out_of_stock(monkeypatch: pytest.MonkeyPatch) -> None:
    html = FIXTURE.read_text(encoding="utf-8").replace(
        "https://schema.org/InStock", "https://schema.org/OutOfStock"
    )

    scraper = SephoraScraper()
    _patch_fetch(monkeypatch, scraper, html)
    product = await scraper.scrape(URL)

    assert product.in_stock is False


async def test_missing_brand_falls_back_to_unknown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    html = FIXTURE.read_text(encoding="utf-8").replace(
        'itemprop="brand"', 'itemprop="unused-brand"'
    )

    scraper = SephoraScraper()
    _patch_fetch(monkeypatch, scraper, html)
    product = await scraper.scrape(URL)

    assert product.brand == "Unknown"


async def test_page_without_product_data_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    scraper = SephoraScraper()
    _patch_fetch(monkeypatch, scraper, "<html><body>nothing here</body></html>")
    with pytest.raises(ScraperParseError):
        await scraper.scrape(URL)


@pytest.mark.parametrize(
    "html",
    [
        pytest.param(
            (
                '<html><body><div itemprop="offers">'
                '<meta itemprop="name" content="Item"/>'
                '<meta itemprop="priceCurrency" content="PLN"/>'
                "</div></body></html>"
            ),
            id="missing-price-amount",
        ),
        pytest.param(
            (
                '<html><body><div itemprop="offers">'
                '<meta itemprop="name" content="Item"/>'
                '<meta itemprop="price" content="58.9"/>'
                "</div></body></html>"
            ),
            id="missing-price-currency",
        ),
        pytest.param(
            (
                '<html><body><div itemprop="offers">'
                '<meta itemprop="name" content="Item"/>'
                '<meta itemprop="price" content="not-a-number"/>'
                '<meta itemprop="priceCurrency" content="PLN"/>'
                "</div></body></html>"
            ),
            id="invalid-price-amount",
        ),
    ],
)
async def test_unusable_price_metadata_raises(
    monkeypatch: pytest.MonkeyPatch, html: str
) -> None:
    scraper = SephoraScraper()
    _patch_fetch(monkeypatch, scraper, html)
    with pytest.raises(ScraperParseError):
        await scraper.scrape(URL)


async def test_fetch_error_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _failing_fetch(_url: str) -> BeautifulSoup:
        raise ScraperError(URL, "blocked")

    scraper = SephoraScraper()
    monkeypatch.setattr(scraper, "fetch", _failing_fetch)
    with pytest.raises(ScraperError):
        await scraper.scrape(URL)
