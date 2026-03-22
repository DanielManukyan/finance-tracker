from decimal import Decimal, InvalidOperation


def parse_amount(text: str) -> Decimal | None:
    raw = text.strip().replace(" ", "").replace(",", ".")
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return None
    if value <= 0:
        return None
    return value.quantize(Decimal("0.01"))


def fmt_money(value: Decimal) -> str:
    q = value.quantize(Decimal("0.01"))
    s = f"{q:,.2f}"
    return s.replace(",", " ")
