"""How figures read on the pages, with the decimal mark of the active language (F02-T01, "Costs")."""

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Any
from urllib.parse import SplitResult, urlsplit, urlunsplit

from django.utils.formats import number_format

SCORE_DECIMALS = 3
SCORE_STEP = Decimal(1).scaleb(-SCORE_DECIMALS)
COST_DECIMALS = 6  # the cost columns' scale
COST_STEP = Decimal(1).scaleb(-COST_DECIMALS)
WHOLE = Decimal(1)
TENTHS, HUNDREDTHS = 1, 2  # decimal places
ONE_DECIMAL = Decimal(1).scaleb(-TENTHS)
TWO_DECIMALS = Decimal(1).scaleb(-HUNDREDTHS)
MS_PER_S = 1000
PERCENT = 100
THOUSAND = 1_000
MILLION = 1_000_000
GROUPED_TOKENS_BELOW = 10_000  # fewer tokens show grouped (`9,876`), more in thousands (`15.3 k`)
# A passage's excerpt, as the SSE contract's `Hit.excerpt` describes it (F04-T04: the tool chunks of a trace,
# which the stored trace holds by id only); the dashboard can't import the core's (ADR 0015).
EXCERPT_CHARS = 160
EXCERPT_MARK = "..."
WEB_PORTS = {"http": 80, "https": 443}  # the web schemes, each with its default port
# The site's own host (LLD "Published data", "Links to the site's own pages", F05-T10): a link to it keeps
# only its path, so it opens on whatever origin serves the page.
SITE_HOST = "zorzo.dev.br"


@dataclass(frozen=True)
class Measure:
    """A figure and its unit, so a page can set the unit smaller (`2.1` `s`); as text, both together."""

    number: str
    unit: str = ""
    spaced: bool = True  # "2.1 s", but "94%"

    def __str__(self) -> str:
        if not self.unit:
            return self.number
        return f"{self.number} {self.unit}" if self.spaced else f"{self.number}{self.unit}"


def _number(value: int | float | Decimal, decimals: int | None = None) -> str:
    return number_format(value, decimals, use_l10n=True, force_grouping=True)


def _scaled(value: int, divisor: int, step: Decimal, decimals: int) -> str:
    """`value / divisor` rounded half up to `step`, with `decimals` places."""
    return _number(half_up(Decimal(value) / divisor, step), decimals)


def count(value: float) -> str:
    """Grouped (`1,240`); an axis tick between whole numbers keeps its decimals (`0.25`)."""
    return _number(int(value) if value == int(value) else value)


def is_number(value: Any) -> bool:
    """A stored figure that is a number; a JSON true or false isn't one."""
    return isinstance(value, int | float) and not isinstance(value, bool)


def count_or_stored(n: Any) -> str | None:
    """A stored number of cases: a number grouped (`40.0` as `40`), anything else as stored; None when not
    stored."""
    if n is None:
        return None
    if is_number(n):
        return count(n)
    return str(n)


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


def half_up(value: Decimal, step: Decimal) -> Decimal:
    """Rounded half up to `step`'s places (Decimal's default rounding is half even)."""
    return value.quantize(step, ROUND_HALF_UP)


def whole(value: Decimal) -> int:
    """A figure rounded half up to a whole number (a token count, a time in ms)."""
    return int(half_up(value, WHOLE))


def whole_ms(ms: Decimal) -> int:
    """A time in ms rounded half up to a whole ms (a step's mean, a span's start)."""
    return whole(ms)


def seconds(ms: int) -> Measure:
    """A time in seconds with one decimal, half up (`2.1 s`)."""
    return Measure(_scaled(ms, MS_PER_S, ONE_DECIMAL, TENTHS), "s")


def percent(ratio: float) -> Measure:
    """A ratio in percent with one decimal, half up, a trailing `.0` dropped (`94%`, `6.2%`)."""
    value = half_up(Decimal(repr(ratio)) * PERCENT, ONE_DECIMAL)
    decimals = 0 if value == value.to_integral_value() else TENTHS
    return Measure(_number(value, decimals), "%", spaced=False)


def uptime(percent: float) -> Measure:
    """An uptime with one decimal, rounded down and a trailing `.0` kept (`99.9%`, `100.0%`): the page never
    shows more uptime than was measured (F02-T07)."""
    shown = Decimal(repr(percent)).quantize(ONE_DECIMAL, ROUND_DOWN)
    return Measure(_number(shown, TENTHS), "%", spaced=False)


def tokens(total: int) -> Measure:
    """Grouped below 10,000 (`9,876`), then in thousands with one decimal (`15.3 k`), then in millions with
    two (`4.10 M`)."""
    if total < GROUPED_TOKENS_BELOW:
        return Measure(_number(total))
    if half_up(Decimal(total) / THOUSAND, ONE_DECIMAL) < THOUSAND:
        return Measure(_scaled(total, THOUSAND, ONE_DECIMAL, TENTHS), "k")
    return Measure(_scaled(total, MILLION, TWO_DECIMALS, HUNDREDTHS), "M")


def excerpt(text: str, cut: bool = False) -> str:
    """At most `EXCERPT_CHARS` of `text`, whitespace runs as one space; a longer text is cut at its last space
    that leaves room for `EXCERPT_MARK`, or inside its first word when that alone is too long, and ends with
    the mark (the SSE contract's `Hit.excerpt` rule). `cut` says `text` is the start of a longer text
    (F02-T34): it ends with the mark too, after the whole of `text` when that leaves room for it."""
    flat = " ".join(text.split())
    room = EXCERPT_CHARS - len(EXCERPT_MARK)
    if not cut and len(flat) <= EXCERPT_CHARS:
        return flat
    if cut and len(flat) <= room:
        return flat + EXCERPT_MARK
    space = flat.rfind(" ", 0, room + 1)
    return flat[: space if space > 0 else room] + EXCERPT_MARK


def web_link(url: str | None) -> str | None:
    """The stored URL when it is a web link, a page of the site's own as its path (`_own_page`); any other
    scheme (`javascript:`, `data:`) gets no link."""
    if url is None:
        return None
    parts = urlsplit(url)
    if parts.scheme not in WEB_PORTS:
        return None
    return _own_page(parts) or url


def _own_page(parts: SplitResult) -> str | None:
    """The path, `?query` and `#fragment` of a link to `SITE_HOST` on the scheme's default port, else None. A
    path that a browser reads as starting with `//` (`/\\` too) stays None: as a bare path it names another
    host."""
    try:
        port = parts.port
    except ValueError:  # a port that can't be read
        return None
    if parts.hostname != SITE_HOST or port not in (None, WEB_PORTS[parts.scheme]):
        return None
    path = parts.path or "/"
    if not path.startswith("/") or path[1:2] in ("/", "\\"):
        return None
    return urlunsplit(("", "", path, parts.query, parts.fragment))
