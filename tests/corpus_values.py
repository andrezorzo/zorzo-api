"""What the corpus tests that hold a document's stated values to their owner share: the row (`Stated`), the
writers that turn an owner's value into the words a document uses, and the check (`assert_stated`). A test
module declares only its rows: `tests/ingest/test_corpus_values.py` for the site documents' rule values and
`tests/dashboard/test_post_values.py` for the dashboard's own constants."""

import functools
import importlib
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from tests.conftest import ROOT

CORPUS = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "corpus"
SECONDS_PER_MINUTE = 60
SECONDS_PER_DAY = 86_400
PERCENT = 100
DECIMALS = 2  # the documents write ratios and dollars with two decimals
EXACT = 1e-9  # float noise allowed when a value is converted to the unit the documents use
ALL = 1.0  # a rate met by every case
EVERY = {"en": "every", "pt": "todas as"}  # how the documents write a rate of `ALL`
NONE = {"en": "no", "pt": "nenhum"}  # how the documents write a count of zero
# How the documents write a small count in words; a value outside the table can't be stated as written. From
# three on, the Portuguese word has no gender, so the sentence around it never needs another form.
NUMBER_WORDS = {
    3: {"en": "three", "pt": "três"}, 4: {"en": "four", "pt": "quatro"}, 5: {"en": "five", "pt": "cinco"},
    6: {"en": "six", "pt": "seis"}, 7: {"en": "seven", "pt": "sete"}, 8: {"en": "eight", "pt": "oito"},
    9: {"en": "nine", "pt": "nove"}, 10: {"en": "ten", "pt": "dez"},
}  # fmt: skip
# How often, in words.
TIMES_WORDS = {1: {"en": "once", "pt": "uma vez"}, 2: {"en": "twice", "pt": "duas vezes"}}


def _whole(number: float) -> int:
    """The number as the documents write it, whole; a value they can't state exactly fails rather than
    rounding into a sentence that still matches."""
    whole = round(number)
    assert abs(number - whole) < EXACT, f"{number} is not whole, so no document can state it as written"
    return whole


def as_count(value: Any, lang: str) -> str:
    return str(_whole(float(value)))


def as_minutes(value: Any, lang: str) -> str:
    return str(_whole(float(value) / SECONDS_PER_MINUTE))


def as_days(value: Any, lang: str) -> str:
    return str(_whole(float(value) / SECONDS_PER_DAY))


def as_decimal(value: Any, lang: str) -> str:
    text = f"{float(value):.{DECIMALS}f}"
    assert float(text) == float(value), f"{value} needs more than {DECIMALS} decimals"
    return text.replace(".", ",") if lang == "pt" else text


def as_percent(value: Any, lang: str) -> str:
    return str(_whole(float(value) * PERCENT))


def as_word(value: Any, lang: str) -> str:
    """A count the documents write as a word ("six", "seis")."""
    number = _whole(float(value))
    assert number in NUMBER_WORDS, f"{number} has no word in NUMBER_WORDS: no document states it as written"
    return NUMBER_WORDS[number][lang]


def as_times(value: Any, lang: str) -> str:
    """How many times, as the documents write it ("once", "uma vez")."""
    number = _whole(float(value))
    assert number in TIMES_WORDS, f"{number} has no word in TIMES_WORDS: no document states it as written"
    return TIMES_WORDS[number][lang]


def as_every(value: Any, lang: str) -> str:
    """A rate the documents state as "every": only a target of one is written that way."""
    assert float(value) == ALL, f"{value} is not {ALL}, so no document can state it as every one"
    return EVERY[lang]


def as_none(value: Any, lang: str) -> str:
    """A count the documents state as "no": only a target of zero is written that way."""
    assert float(value) == 0, f"{value} is not 0, so no document can state it as none"
    return NONE[lang]


@dataclass(frozen=True)
class LazyModule:
    """A module that owns values, imported when a row is checked: the dashboard's modules need Django set up,
    which only a test's fixture does, while the rows are built when the file is collected."""

    name: str


@dataclass(frozen=True)
class Stated:
    """A value a site document states: its document (without the language), its owner (a config model, or the
    module that defines the value, as a `LazyModule` when importing it needs a fixture), its keys there (all
    equal), how the owner's value is written, and the sentence in each language with `{}` where the value
    goes."""

    doc: str
    owner: object
    keys: tuple[str, ...]
    written: Callable[[Any, str], str]
    en: str
    pt: str


@functools.cache
def document(doc: str, lang: str) -> str:
    """The document's text with its line breaks and runs of spaces read as one space."""
    return re.sub(r"\s+", " ", (CORPUS / f"{doc}-{lang}.md").read_text())


def assert_stated(stated: Stated, lang: str) -> None:
    """The document in `lang` holds the row's sentence with its owner's value written in."""
    owner = (
        importlib.import_module(stated.owner.name) if isinstance(stated.owner, LazyModule) else stated.owner
    )
    values = {getattr(owner, key) for key in stated.keys}
    assert len(values) == 1, (
        f"{stated.doc}-{lang}.md states {', '.join(stated.keys)} as one value, but they hold {sorted(values)}"
    )
    [value] = values
    sentence = getattr(stated, lang).format(stated.written(value, lang))
    assert sentence in document(stated.doc, lang), (
        f"{stated.doc}-{lang}.md doesn't say {sentence!r} ({', '.join(stated.keys)} = {value})"
    )
