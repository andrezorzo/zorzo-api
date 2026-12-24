"""Question words: a claim may not hold a word of the question its cited passages don't state (LLD "6.4 Answer
contract and verification", "Question words").

A check in code, not a model's: the answer model and the judge each sample, and both passed such words
(F05-T34's diagnostic run). Words are lowercased, stemmed by the answer language's Snowball stemmer, then
accents folded; a claim word is marked when its stem equals, or grows from, the stem of a question content
word and neither stem is in the cited passages. Stop words (Snowball's lists, vendored in `stopwords/`)
and the domain's `own_terms` are never marked.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from importlib.resources import files

from py_rust_stemmers import SnowballStemmer

from rag_core.domain import DomainConfig
from rag_core.services.verification import CheckedClaim, CitedClaim

MIN_QUESTION_STEM = 3  # letters; a shorter stem is too common to mark a word that grows from it
_STOPWORDS = files("rag_core.services").joinpath("stopwords")
_WORD = re.compile(r"[^\W\d_]+")  # letters only: digits and punctuation split words
# Apostrophes as typed: typographic, the acute accent of Brazilian keyboards, the backtick, the full-width one
_APOSTROPHE = re.compile("[\u2018\u2019\u02bc\u00b4`\uff07]")


def _lower(text: str) -> str:
    """Lowercase, accents composed: a word typed with combining marks stems as the one typed without."""
    return unicodedata.normalize("NFC", text.lower())


def _fold(text: str) -> str:
    """Lowercase, accents dropped: "Inglês" and "ingles" are one word."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _stop_words(name: str) -> tuple[frozenset[str], re.Pattern[str] | None]:
    """Snowball's stop word list for `name`, folded, and its contractions ("doesn't") as a pattern that takes
    them out of a text before it splits into words; empty when it has none. A word is at the start of a line,
    and anything after `|` (or a line starting with a space) is a comment."""
    path = _STOPWORDS / f"{name}.txt"
    if not path.is_file():
        return frozenset(), None
    lines = (line.split("|")[0].strip() for line in path.read_text(encoding="utf-8").splitlines())
    words = [_fold(w) for w in lines if w]
    contractions = sorted((w for w in words if "'" in w), key=len, reverse=True)
    pattern = rf"(?<!\w)(?:{'|'.join(map(re.escape, contractions))})(?!\w)" if contractions else None
    return frozenset(w for w in words if "'" not in w), re.compile(pattern) if pattern else None


@dataclass(frozen=True)
class _Word:
    """A word as the check reads it: folded, and the forms its stem may take."""

    text: str
    forms: frozenset[str]


class _Language:
    """One language's stemmer and the words it never marks."""

    def __init__(self, stemmer: SnowballStemmer, stop_words: str, own_terms: Iterable[str]) -> None:
        self._stemmer = stemmer
        self._stop, self._contractions = _stop_words(stop_words)
        # Each term as its run of stems, longest first: "Alert Logic" is exempt as a name, while "logic" alone
        # is still checked.
        runs = {tuple(w.forms for w in self._words(term)) for term in own_terms}
        self._own = sorted(runs - {()}, key=len, reverse=True)

    def _stem(self, word: str) -> str:
        """The stem taken before the accents are folded: Snowball's Portuguese suffixes carry them
        ("integração" and "integrações" both stem to `integr`, folded first they don't), and the folded stem
        still makes "inglês" and "ingles" one word."""
        return _fold(self._stemmer.stem_word(word))

    def _words(self, text: str) -> list[_Word]:
        """The text's words. A word typed without its accents ("integracoes") stems as its folded spelling,
        so each word holds both forms: its stem, and the stem of its folded spelling."""
        lowered = _lower(text)
        if self._contractions is not None:
            lowered = self._contractions.sub(" ", _APOSTROPHE.sub("'", lowered))
        return [
            _Word(_fold(w), frozenset({self._stem(w), self._stemmer.stem_word(_fold(w))}))
            for w in _WORD.findall(lowered)
        ]

    def stated(self, passages: Iterable[str]) -> set[str]:
        """Every form of every word the passages state, stop words left out."""
        return {f for p in passages for w in self._words(p) if w.text not in self._stop for f in w.forms}

    def checked(self, text: str) -> set[frozenset[str]]:
        """The words of a question or claim that the check reads, as their forms: stop words and the domain's
        own terms left out."""
        words = self._words(text)
        kept: set[frozenset[str]] = set()
        i = 0
        while i < len(words):
            run = next((r for r in self._own if self._starts(words[i:], r)), None)
            if run is not None:
                i += len(run)
                continue
            if words[i].text not in self._stop:
                kept.add(words[i].forms)
            i += 1
        return kept

    @staticmethod
    def _starts(words: Sequence[_Word], run: tuple[frozenset[str], ...]) -> bool:
        return len(words) >= len(run) and all(forms & w.forms for forms, w in zip(run, words, strict=False))


class QuestionWords:
    """The check, built once per domain: `languages` maps each answer language's code to its name, which is
    Snowball's for the languages it stems (the domain's text search configurations: `english`,
    `portuguese`); a language without a stemmer is never checked."""

    def __init__(self, languages: Mapping[str, str], own_terms: Iterable[str] = ()) -> None:
        terms = tuple(own_terms)
        self._languages: dict[str, _Language] = {}
        for code, name in languages.items():
            try:
                stemmer = SnowballStemmer(name)
            except ValueError:  # no Snowball stemmer for it (`simple`, say)
                continue
            self._languages[code] = _Language(stemmer, name, terms)

    @classmethod
    def for_domain(cls, domain: DomainConfig) -> "QuestionWords":
        """The check for a domain's languages and own terms: what the API and the eval run both apply."""
        return cls(domain.languages, domain.own_terms)

    def marked(self, question: str, claim: str, passages: Sequence[str], language: str) -> int:
        """How many of the claim's words are marked: words whose stem equals, or starts with, a question
        content word's stem, when neither stem is in the passages. 0 for a language that isn't checked."""
        lang = self._languages.get(language)
        if lang is None:
            return 0
        stated = lang.stated(passages)
        asked = {
            f
            for forms in lang.checked(question)
            if not forms & stated
            for f in forms
            if len(f) >= MIN_QUESTION_STEM
        }
        return sum(
            1
            for forms in lang.checked(claim)
            if not forms & stated and any(f == q or f.startswith(q) for f in forms for q in asked)
        )


@dataclass(frozen=True)
class Marked:
    """A claim the check made `unsupported`: its place in the answer and how many words it marked."""

    i: int
    words: int


def hold_to_question(
    checked: Sequence[CheckedClaim],
    cited: Sequence[CitedClaim],
    question: str,
    words: QuestionWords,
    read: Callable[[str], str | None],
    language: str,
) -> tuple[list[CheckedClaim], list[Marked]]:
    """The claims held to the question's words: a `supported` claim, or a `partial` one's kept part, with a
    marked word goes back to its own text, `unsupported`. A claim is checked only when one of its cited
    passages `read` (the local detector) reads in `language`: a faithful translation repeats the question's
    words, which a passage in another language doesn't hold. Never checked: an `unsupported` claim and the
    gap. Returns the claims and those marked."""
    result: list[CheckedClaim] = []
    marks: list[Marked] = []
    for i, (claim, drafted) in enumerate(zip(checked, cited, strict=False)):
        texts = [p.content for p in drafted.passages]
        if claim.verdict in ("supported", "partial") and any(read(t) == language for t in texts):
            count = words.marked(question, claim.text, texts, language)
            if count:
                result.append(replace(claim, text=drafted.text, verdict="unsupported"))
                marks.append(Marked(i, count))
                continue
        result.append(claim)
    result += checked[len(cited) :]  # the gap, after the claims: never checked
    return result, marks
