from decimal import Decimal
from pathlib import Path

import pytest
import respx

from price_tracker.scrapers.exceptions import ScraperParseError
from price_tracker.scrapers.stores.ziko import (
    ZikoAptekaScraper,
    ZikoDermoScraper,
    _ZikoBaseScraper,
)

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"

STORES = [
    pytest.param(
        ZikoAptekaScraper,
        "https://www.e-zikoapteka.pl/szczoteczka-do-zebow-dla-dzieci-ultra-miekka-curaprox-cs-kids-1-sztuka.html",
        FIXTURES_DIR / "e-zikoapteka_product.html",
        "Curaprox Kids Ultra Soft CS 5500",
        "CURAPROX",
        Decimal("22.29"),
        id="e-zikoapteka",
    ),
    pytest.param(
        ZikoDermoScraper,
        "https://www.zikodermo.pl/curaprox-kids-cs-5500-ultra-soft-szczoteczka-do-zebow-1-sztuka.html",
        FIXTURES_DIR / "zikodermo_product.html",
        "Curaprox Kids CS 5500 Ultra Soft",
        "CURAPROX",
        Decimal("24.99"),
        id="zikodermo",
    ),
]


def _page(
    *,
    name: str = "Product X",
    brand: str | None = "Brand B",
    price: str = "19.99",
    currency: str = "PLN",
    availability: str = "http://schema.org/InStock",
) -> str:
    brand_html = (
        f'<div itemprop="brand"><meta itemprop="name" content="{brand}"></div>'
        if brand is not None
        else ""
    )
    return (
        f'<h1 itemprop="name">{name}</h1>'
        f"{brand_html}"
        f'<span itemprop="price" content="{price}">{price} zł</span>'
        f'<meta itemprop="priceCurrency" content="{currency}">'
        f'<link itemprop="availability" href="{availability}">'
    )


@pytest.mark.parametrize(
    "scraper_cls,url,fixture,name_prefix,brand,price",
    STORES,
)
async def test_scrape_parses_product(
    respx_mock: respx.MockRouter,
    scraper_cls: type[_ZikoBaseScraper],
    url: str,
    fixture: Path,
    name_prefix: str,
    brand: str,
    price: Decimal,
) -> None:
    respx_mock.get(url).respond(200, content=fixture.read_bytes())

    async with scraper_cls() as scraper:
        product = await scraper.scrape(url)

    assert product.name.startswith(name_prefix)
    assert product.brand == brand
    assert product.price == price
    assert product.currency == "PLN"
    assert product.in_stock is True
    assert product.url == url
    assert product.import_fee_due is False
    assert product.price_includes_vat is True


@pytest.mark.parametrize(
    "scraper_cls,url,fixture,name_prefix,brand,price",
    STORES,
)
async def test_out_of_stock(
    respx_mock: respx.MockRouter,
    scraper_cls: type[_ZikoBaseScraper],
    url: str,
    fixture: Path,
    name_prefix: str,
    brand: str,
    price: Decimal,
) -> None:
    html = fixture.read_bytes()
    assert b"schema.org/InStock" in html
    respx_mock.get(url).respond(
        200, content=html.replace(b"schema.org/InStock", b"schema.org/OutOfStock")
    )

    async with scraper_cls() as scraper:
        product = await scraper.scrape(url)

    assert product.in_stock is False


async def test_page_without_microdata_raises(respx_mock: respx.MockRouter) -> None:
    url = "https://www.e-zikoapteka.pl/missing.html"
    respx_mock.get(url).respond(200, text="<html><body>nothing here</body></html>")

    async with ZikoAptekaScraper() as scraper:
        with pytest.raises(ScraperParseError):
            await scraper.scrape(url)


@pytest.mark.parametrize(
    "html",
    [
        pytest.param('<h1 itemprop="name">X</h1>', id="missing-price-and-meta"),
        pytest.param(_page(price="not-a-number"), id="invalid-price"),
        pytest.param(_page(brand=None), id="missing-brand"),
        pytest.param(
            '<h1 itemprop="name">X</h1>'
            '<div itemprop="brand"><meta itemprop="name" content="B"></div>'
            '<span itemprop="price" content="10.00"></span>'
            '<meta itemprop="priceCurrency">'
            '<link itemprop="availability" href="http://schema.org/InStock">',
            id="missing-currency-content",
        ),
    ],
)
async def test_unusable_product_data_raises(
    respx_mock: respx.MockRouter, html: str
) -> None:
    url = "https://www.zikodermo.pl/broken.html"
    respx_mock.get(url).respond(200, text=html)

    async with ZikoDermoScraper() as scraper:
        with pytest.raises(ScraperParseError):
            await scraper.scrape(url)
