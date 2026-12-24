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


def _fold(text: str) -> str:
    """Lowercase, accents dropped: "Inglês" and "ingles" are one word."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _stop_words(name: str) -> frozenset[str]:
    """Snowball's stop word list for `name`, folded; empty when it has none. A word is at the start of a line,
    and anything after `|` (or a line starting with a space) is a comment."""
    path = _STOPWORDS / f"{name}.txt"
    if not path.is_file():
        return frozenset()
    words = (line.split("|")[0].strip() for line in path.read_text(encoding="utf-8").splitlines())
    # Tokens are letters only, so "doesn't" arrives as "doesn" and "t": each piece is a stop word too.
    return frozenset(piece for w in words if w for piece in _WORD.findall(_fold(w)))


class _Language:
    """One language's stemmer and the words it never marks."""

    def __init__(self, stemmer: SnowballStemmer, stop: frozenset[str], own_terms: Iterable[str]) -> None:
        self._stemmer = stemmer
        self._stop = stop
        # Each term as its run of stems, longest first: "Alert Logic" is exempt as a name, while "logic" alone
        # is still checked, and "cached answers" matches "cached answer".
        runs = {tuple(stem for _, stem in self._words(term)) for term in own_terms}
        self._own = sorted(runs - {()}, key=len, reverse=True)

    def _words(self, text: str) -> list[tuple[str, str]]:
        """Each word of the text, folded, with its folded stem. The stem is taken before the accents are
        folded: Snowball's Portuguese suffixes carry them ("integração" and "integrações" both stem to
        `integr`, folded first they don't); folding the stem still makes "inglês" and "ingles" one word."""
        words = _WORD.findall(unicodedata.normalize("NFC", text.lower()))
        return [(_fold(w), _fold(self._stemmer.stem_word(w))) for w in words]

    def stems(self, text: str) -> set[str]:
        """The text's stems, stop words left out."""
        return {stem for word, stem in self._words(text) if word not in self._stop}

    def checked(self, text: str) -> set[str]:
        """The stems of a question or claim that the check reads: stop words and the domain's own terms left
        out."""
        pairs = self._words(text)
        stems = [stem for _, stem in pairs]
        kept: set[str] = set()
        i = 0
        while i < len(pairs):
            run = next((r for r in self._own if tuple(stems[i : i + len(r)]) == r), None)
            if run is not None:
                i += len(run)
                continue
            if pairs[i][0] not in self._stop:
                kept.add(stems[i])
            i += 1
        return kept

    def content(self, question: str) -> set[str]:
        """The question's stems that may mark a claim word: not a stop word, not an own term, long enough."""
        return {s for s in self.checked(question) if len(s) >= MIN_QUESTION_STEM}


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
            self._languages[code] = _Language(stemmer, _stop_words(name), terms)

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
        stated = set().union(*(lang.stems(p) for p in passages))
        asked = lang.content(question) - stated
        return sum(
            1 for word in lang.checked(claim) - stated if any(word == q or word.startswith(q) for q in asked)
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
