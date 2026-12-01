from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal

import httpx

NBP_URL = "https://api.nbp.pl/api/exchangerates/rates/a/{currency}/?format=json"
VAT_MULTIPLIER = Decimal("1.23")
IMPORT_FEE_EUR = Decimal("5")


async def fetch_rates(currencies: set[str]) -> dict[str, Decimal]:
    rates: dict[str, Decimal] = {"PLN": Decimal("1")}
    needed = ({c.upper() for c in currencies} | {"EUR"}) - {"PLN"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        for code in needed:
            response = await client.get(NBP_URL.format(currency=code.lower()))
            response.raise_for_status()
            mid = response.json()["rates"][0]["mid"]
            rates[code] = Decimal(str(mid))

    return rates


def price_to_pay_pln(
    price: Decimal,
    currency: str,
    rates: Mapping[str, Decimal],
    *,
    import_fee_due: bool | None,
    price_includes_vat: bool | None,
) -> Decimal:
    pln = price * rates[currency.upper()]
    if price_includes_vat is False:
        pln *= VAT_MULTIPLIER
    if import_fee_due:
        pln += IMPORT_FEE_EUR * rates["EUR"]
    return pln.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
