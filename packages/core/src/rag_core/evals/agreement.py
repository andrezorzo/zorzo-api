"""The eval judge's agreement with the owner's labels (LLD "6.12 Eval run", "Judge agreement"): the domain's
judge sample, `evals/judge_sample.yaml`, and the measure.

The sample holds items of the four judgments, each with its inputs and the owner's label on every claim,
passage or verdict. It is not part of the eval set version. The measure is micro percent agreement: the share
of every label the judge matches, gated as one number against `JUDGE_AGREEMENT_MIN`, and reported per
judgment and per language.

A bad file stops the check before any model call, naming the file, the item and the field.
"""

import hashlib
from collections import Counter
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from importlib.resources import files
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rag_core.domain import DomainError
from rag_core.evals.judge import JUDGMENTS, Judge, JudgedClaim, JudgeError

SAMPLE_FILE = "judge_sample.yaml"  # in the domain package's evals folder
VERSION_HEX_CHARS = 12  # of the SHA-256 of the sample file, in its version

_STRICT = ConfigDict(extra="forbid", frozen=True)
Text = Annotated[str, Field(min_length=1)]
# The owner's label: None in Claude's draft, until he labels it (the loader refuses a null label).
Label = bool | None


class BackedClaim(BaseModel):
    """A faithfulness claim: backed by its passages or not."""

    model_config = _STRICT
    claim: Text
    passages: tuple[Text, ...] = Field(min_length=1)
    label: Label = None


class AddressingClaim(BaseModel):
    """An answer relevancy claim: addresses the question or not."""

    model_config = _STRICT
    claim: Text
    label: Label = None


class LabeledPassage(BaseModel):
    """A context relevancy passage: relevant to the question or not."""

    model_config = _STRICT
    passage: Text
    label: Label = None


class _Item(BaseModel):
    model_config = _STRICT
    id: Text
    lang: Text


class FaithfulnessItem(_Item):
    judgment: Literal["faithfulness"]
    claims: tuple[BackedClaim, ...] = Field(min_length=1)


class AnswerRelevancyItem(_Item):
    judgment: Literal["answer_relevancy"]
    question: Text
    earlier: tuple[Text, ...] = ()  # the conversation's earlier questions
    claims: tuple[AddressingClaim, ...] = Field(min_length=1)


class ContextRelevancyItem(_Item):
    judgment: Literal["context_relevancy"]
    question: Text
    passages: tuple[LabeledPassage, ...] = Field(min_length=1)


class CorrectnessItem(_Item):
    judgment: Literal["correctness"]
    question: Text
    expected: Text
    claims: tuple[Text, ...] = Field(min_length=1)
    label: Label = None  # the expected fact is stated by the claims


SampleItem = Annotated[
    FaithfulnessItem | AnswerRelevancyItem | ContextRelevancyItem | CorrectnessItem,
    Field(discriminator="judgment"),
]


class JudgeSample(BaseModel):
    model_config = _STRICT
    labeled_by_owner: bool
    items: tuple[SampleItem, ...] = Field(min_length=1)


def _where(domain: str) -> str:
    return f"domain_{domain}/evals/{SAMPLE_FILE}"


def _text(domain: str) -> str:
    try:
        return files(f"domain_{domain}").joinpath("evals", SAMPLE_FILE).read_text()
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise DomainError(f"missing judge sample {_where(domain)}") from exc


def sample_version(domain: str) -> str:
    """The sample's version, as the agreement record names it: the first 12 hex of the file's SHA-256."""
    return hashlib.sha256(_text(domain).encode()).hexdigest()[:VERSION_HEX_CHARS]


def read_judge_sample(domain: str, languages: Collection[str]) -> JudgeSample:
    """The domain's judge sample, its shape checked, labels or not (Claude's unlabeled draft reads): every
    field known, no empty list, no repeated id, every language one of the domain's, and every judgment in
    each of them. Raises `DomainError` naming the file, the item and the field."""
    where = _where(domain)
    try:
        sample = JudgeSample.model_validate(yaml.safe_load(_text(domain)))
    except (ValidationError, yaml.YAMLError) as exc:
        raise DomainError(f"invalid judge sample {where}: {exc}") from exc
    repeated = sorted(item_id for item_id, n in Counter(i.id for i in sample.items).items() if n > 1)
    if repeated:
        raise DomainError(f"invalid judge sample {where}: repeated id {repeated[0]!r}")
    for item in sample.items:
        if item.lang not in languages:
            raise DomainError(
                f"invalid judge sample {where}: item {item.id!r}: lang {item.lang!r} is not one of the"
                f" domain's {list(languages)}"
            )
    for judgment in JUDGMENTS:
        for lang in languages:
            if not any(i.judgment == judgment and i.lang == lang for i in sample.items):
                raise DomainError(f"invalid judge sample {where}: no {judgment} item in {lang}")
    return sample


def load_judge_sample(domain: str, languages: Collection[str]) -> JudgeSample:
    """The judge sample as the agreement check reads it: `read_judge_sample`'s checks, and the owner's
    labels, every one set and `labeled_by_owner` true, so nobody measures a draft's guesses as his labels.
    Raises `DomainError`."""
    sample = read_judge_sample(domain, languages)
    where = _where(domain)
    if sample.labeled_by_owner is not True:
        raise DomainError(f"invalid judge sample {where}: labeled_by_owner is not true")
    for item in sample.items:
        missing = next((path for path, label in _labels(item) if label is None), None)
        if missing is not None:
            raise DomainError(f"invalid judge sample {where}: item {item.id!r}: {missing} has no label")
    return sample


def _labels(item: SampleItem) -> list[tuple[str, Label]]:
    """Each of the item's labels, with where it sits (`claims[0].label`)."""
    if isinstance(item, FaithfulnessItem):
        return [(f"claims[{n}].label", claim.label) for n, claim in enumerate(item.claims)]
    if isinstance(item, AnswerRelevancyItem):
        return [(f"claims[{n}].label", claim.label) for n, claim in enumerate(item.claims)]
    if isinstance(item, ContextRelevancyItem):
        return [(f"passages[{n}].label", passage.label) for n, passage in enumerate(item.passages)]
    return [("label", item.label)]


@dataclass(frozen=True)
class ItemResult:
    """One item's outcome: the labels the judge matched, of `n`, or why it gave no verdict."""

    id: str
    lang: str
    judgment: str
    matched: int = 0
    n: int = 0
    failed: str | None = None  # the judge's failure, naming the judgment, never the item's text


@dataclass(frozen=True)
class Share:
    """The agreement over a group of labels: None with none judged."""

    matched: int
    n: int

    @property
    def value(self) -> float | None:
        return self.matched / self.n if self.n else None


@dataclass
class AgreementResult:
    items: list[ItemResult] = field(default_factory=list)
    stopped: str | None = None  # why the check stopped before its last item (the budget)

    def _share(self, judgment: str | None = None, lang: str | None = None) -> Share:
        """The judged items' labels, of one judgment or language, or all of them."""
        judged = [
            i
            for i in self.items
            if i.failed is None and judgment in (None, i.judgment) and lang in (None, i.lang)
        ]
        return Share(sum(i.matched for i in judged), sum(i.n for i in judged))

    @property
    def overall(self) -> Share:
        return self._share()

    def by_judgment(self) -> dict[str, Share]:
        return {judgment: self._share(judgment=judgment) for judgment in JUDGMENTS}

    def by_language(self, languages: Sequence[str]) -> dict[str, Share]:
        return {lang: self._share(lang=lang) for lang in languages}

    @property
    def failed(self) -> list[str]:
        return [i.id for i in self.items if i.failed is not None]


async def _verdicts(judge: Judge, item: SampleItem) -> list[bool]:
    """The judge's verdicts on the item, in its labels' order. Raises `JudgeError`."""
    if isinstance(item, FaithfulnessItem):
        return await judge.faithfulness([JudgedClaim(c.claim, c.passages) for c in item.claims])
    if isinstance(item, AnswerRelevancyItem):
        return await judge.answer_relevancy(item.question, item.earlier, [c.claim for c in item.claims])
    if isinstance(item, ContextRelevancyItem):
        return await judge.context_relevancy(item.question, [p.passage for p in item.passages])
    return [await judge.correctness(item.question, item.expected, item.claims)]


async def measure(
    judge: Judge, sample: JudgeSample, *, stopped: Callable[[], str | None] = lambda: None
) -> AgreementResult:
    """One judge call per item, in the sample's order, each verdict compared with the owner's label. A call
    that fails or doesn't validate fails its item; `stopped` (the budget's reason, once a reservation didn't
    fit) ends the check after the current item."""
    result = AgreementResult()
    for item in sample.items:
        labels = [label for _, label in _labels(item)]
        try:
            verdicts = await _verdicts(judge, item)
        except JudgeError as exc:
            result.items.append(ItemResult(item.id, item.lang, item.judgment, failed=str(exc)))
        else:
            matched = sum(v == label for v, label in zip(verdicts, labels, strict=True))
            result.items.append(ItemResult(item.id, item.lang, item.judgment, matched, len(labels)))
        reason = stopped()
        if reason is not None:
            result.stopped = reason
            break
    return result
