from decimal import Decimal

import httpx
import pytest
import respx

from price_tracker.pricing import fetch_rates, price_to_pay_pln

RATES = {"PLN": Decimal("1"), "USD": Decimal("4.00"), "EUR": Decimal("4.30")}


async def test_fetch_rates(respx_mock: respx.MockRouter) -> None:
    respx_mock.get(
        "https://api.nbp.pl/api/exchangerates/rates/a/usd/?format=json"
    ).mock(return_value=httpx.Response(200, json={"rates": [{"mid": 4.0125}]}))
    respx_mock.get(
        "https://api.nbp.pl/api/exchangerates/rates/a/eur/?format=json"
    ).mock(return_value=httpx.Response(200, json={"rates": [{"mid": 4.285}]}))

    rates = await fetch_rates({"usd", "PLN"})

    assert rates == {
        "PLN": Decimal("1"),
        "USD": Decimal("4.0125"),
        "EUR": Decimal("4.285"),
    }


@pytest.mark.parametrize(
    ("price", "currency", "import_fee_due", "price_includes_vat", "expected"),
    [
        (Decimal("89.99"), "PLN", False, True, Decimal("89.99")),
        (Decimal("25.00"), "USD", False, False, Decimal("123.00")),
        (Decimal("25.00"), "USD", True, False, Decimal("144.50")),
        (Decimal("25.00"), "USD", None, None, Decimal("100.00")),
    ],
)
def test_price_to_pay_pln(
    price: Decimal,
    currency: str,
    import_fee_due: bool | None,
    price_includes_vat: bool | None,
    expected: Decimal,
) -> None:
    assert (
        price_to_pay_pln(
            price,
            currency,
            RATES,
            import_fee_due=import_fee_due,
            price_includes_vat=price_includes_vat,
        )
        == expected
    )
