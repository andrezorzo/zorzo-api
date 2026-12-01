"""How figures read on the pages, with the decimal mark of the active language (F02-T01, "Costs")."""

from decimal import ROUND_HALF_UP, Decimal

from django.utils.formats import number_format

SCORE_DECIMALS = 3
SCORE_STEP = Decimal(1).scaleb(-SCORE_DECIMALS)


def _number(value: int | float | Decimal, decimals: int | None = None) -> str:
    return number_format(value, decimals, use_l10n=True, force_grouping=True)


def count(value: int) -> str:
    return _number(value)


def milliseconds(value: int) -> str:
    return f"{_number(value)} ms"


def cost(value: Decimal) -> str:
    """Zero is a cost too ("US$ 0"); anything else keeps its six decimals, trailing zeros dropped."""
    if value == 0:
        return "US$ 0"
    return f"US$ {_number(value.normalize())}"


def score(value: float) -> str:
    """Rounded half up first: Django's number format cuts the extra decimals instead of rounding them."""
    rounded = Decimal(repr(value)).quantize(SCORE_STEP, ROUND_HALF_UP)
    return _number(rounded, SCORE_DECIMALS)
