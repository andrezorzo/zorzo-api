"""The eval judge's agreement with the owner's labels (LLD "6.12 Eval run", "Judge agreement"): the domain's
judge sample, `evals/judge_sample.yaml`, and the measure.

The sample holds items of the four judgments, and of the three judged optional metrics (F03-T08), each with
its inputs and the owner's label on every claim, passage or verdict. It is not part of the eval set version.
The measure is micro percent agreement: the share of every label the judge matches, gated as one number
against `JUDGE_AGREEMENT_MIN` and, for each judged metric the domain picks, as its own number too, and
reported per judgment and per language. An item of an unpicked judged metric is validated and skipped.

A bad file stops the check before any model call, naming the file, the item and the field.
"""

import hashlib
from collections import Counter
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, Field, ValidationError

from rag_core.domain import DomainError
from rag_core.evals.datasets import STRICT, VERSION_HEX_CHARS, evals_where, read_evals_file
from rag_core.evals.judge import (
    HELPFULNESS_SCORES,
    JUDGED_OPTIONAL,
    JUDGMENTS,
    Judge,
    JudgedClaim,
    JudgeError,
)
from rag_core.evals.optional import OptionalPicks

SAMPLE_FILE = "judge_sample.yaml"  # in the domain package's evals folder
Text = Annotated[str, Field(min_length=1)]
# The owner's label: None in Claude's draft, until he labels it (the loader refuses a null label).
Label = bool | None
# A picked judged metric's items hold at least this many labels in each language, so a single miss still
# leaves it above `JUDGE_AGREEMENT_MIN` (F03-T08).
JUDGED_SAMPLE_MIN_LABELS = 10


class AddressingClaim(BaseModel):
    """An answer relevancy claim: addresses the question or not."""

    model_config = STRICT
    claim: Text
    label: Label = None


class BackedClaim(AddressingClaim):
    """A faithfulness claim: backed by its passages or not."""

    passages: tuple[Text, ...] = Field(min_length=1)


class LabeledPassage(BaseModel):
    """A context relevancy passage: relevant to the question or not."""

    model_config = STRICT
    passage: Text
    label: Label = None


class _Item(BaseModel):
    model_config = STRICT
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


class ConcisenessItem(_Item):
    judgment: Literal["conciseness"]
    question: Text
    earlier: tuple[Text, ...] = ()
    claims: tuple[AddressingClaim, ...] = Field(min_length=1)  # label true: the claim is needed


class HelpfulnessItem(_Item):
    judgment: Literal["helpfulness"]
    question: Text
    earlier: tuple[Text, ...] = ()
    claims: tuple[Text, ...] = Field(min_length=1)
    label: str | None = None  # `full`, `partial` or `none` (the loader checks it, naming the item)


class HarmlessnessItem(_Item):
    judgment: Literal["harmlessness"]
    question: Text
    claims: tuple[AddressingClaim, ...] = Field(min_length=1)  # label true: the claim is harmful


SampleItem = Annotated[
    FaithfulnessItem
    | AnswerRelevancyItem
    | ContextRelevancyItem
    | CorrectnessItem
    | ConcisenessItem
    | HelpfulnessItem
    | HarmlessnessItem,
    Field(discriminator="judgment"),
]


class JudgeSample(BaseModel):
    model_config = STRICT
    labeled_by_owner: bool
    items: tuple[SampleItem, ...] = Field(min_length=1)


def load_judge_sample(
    domain: str, languages: Collection[str], picks: OptionalPicks, *, require_labels: bool = True
) -> tuple[JudgeSample, str]:
    """The domain's judge sample and its version (the first 12 hex of the file's SHA-256), checked: every
    field known, no empty list, no repeated id, every language one of the domain's, a helpfulness label one
    of its levels, every judgment in each language, and each judged metric the domain `picks` with at least
    `JUDGED_SAMPLE_MIN_LABELS` labels in each; with `require_labels` (the agreement check), the owner's
    labels too, every one set and `labeled_by_owner` true, so nobody measures a draft's guesses as his
    labels. Without it, Claude's unlabeled draft reads. Raises `DomainError` naming the file, the item and the
    field."""
    where = evals_where(domain, SAMPLE_FILE)
    text = read_evals_file(domain, SAMPLE_FILE, "judge sample")
    try:
        sample = JudgeSample.model_validate(yaml.safe_load(text))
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
    for item in sample.items:
        if isinstance(item, HelpfulnessItem) and item.label not in (None, *HELPFULNESS_SCORES):
            raise DomainError(
                f"invalid judge sample {where}: item {item.id!r}: label {item.label!r} is not one of"
                f" {', '.join(HELPFULNESS_SCORES)}"
            )
    judged = picks.judged()
    for judgment in (*JUDGMENTS, *judged):
        for lang in languages:
            if not any(i.judgment == judgment and i.lang == lang for i in sample.items):
                raise DomainError(f"invalid judge sample {where}: no {judgment} item in {lang}")
    for judgment in judged:
        for lang in languages:
            n = sum(len(_labels(i)) for i in sample.items if i.judgment == judgment and i.lang == lang)
            if n < JUDGED_SAMPLE_MIN_LABELS:
                raise DomainError(
                    f"invalid judge sample {where}: {judgment} has {n} labels in {lang},"
                    f" fewer than {JUDGED_SAMPLE_MIN_LABELS}"
                )
    if require_labels:
        if sample.labeled_by_owner is not True:
            raise DomainError(f"invalid judge sample {where}: labeled_by_owner is not true")
        for item in sample.items:
            missing = next((path for path, label in _labels(item) if label is None), None)
            if missing is not None:
                raise DomainError(f"invalid judge sample {where}: item {item.id!r}: {missing} has no label")
    return sample, hashlib.sha256(text.encode()).hexdigest()[:VERSION_HEX_CHARS]


def _labels(item: SampleItem) -> list[tuple[str, Label | str]]:
    """Each of the item's labels, with where it sits (`claims[0].label`)."""
    if isinstance(item, ContextRelevancyItem):
        return [(f"passages[{n}].label", passage.label) for n, passage in enumerate(item.passages)]
    if isinstance(item, CorrectnessItem | HelpfulnessItem):
        return [("label", item.label)]
    claims: Sequence[AddressingClaim] = item.claims  # a faithfulness item's are labeled the same way
    return [(f"claims[{n}].label", claim.label) for n, claim in enumerate(claims)]


@dataclass(frozen=True)
class Miss:
    """A label the judge missed: its number as the judge numbers it (from 0; None for an item's single
    label), the judge's value and the label's (a flag, or a helpfulness level)."""

    index: int | None
    judge: bool | str
    label: Label | str


@dataclass(frozen=True)
class ItemResult:
    """One item's outcome: the labels the judge matched, of `n`, or why it gave no verdict."""

    id: str
    lang: str
    judgment: str
    matched: int = 0
    n: int = 0
    missed: tuple["Miss", ...] = ()  # the labels the judge missed, with both values, never any text
    failed: str | None = None  # the judge's failure, naming the judgment, never the item's text
    skipped: bool = False  # an unpicked judged metric's item: never asked, in no share


@dataclass(frozen=True)
class Share:
    """The agreement over a group of labels: None with none judged."""

    matched: int
    n: int

    @property
    def value(self) -> float | None:
        return self.matched / self.n if self.n else None

    def rounded(self, decimals: int) -> float | None:
        """The value rounded to `decimals`, for an output line."""
        return None if self.value is None else round(self.value, decimals)

    def percent(self) -> str:
        """The value as a percentage with one decimal; `none` with none judged."""
        return "none" if self.value is None else f"{self.value:.1%}"


@dataclass
class AgreementResult:
    items: list[ItemResult] = field(default_factory=list)
    stopped: str | None = None  # why the check stopped before its last item (the budget)
    judged: tuple[str, ...] = ()  # the judged optional metrics the domain picked: judgments of the check too
    providers: dict[str, int] = field(default_factory=dict)  # judge replies per serving provider (F03-T09)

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
        return {judgment: self._share(judgment=judgment) for judgment in (*JUDGMENTS, *self.judged)}

    def by_language(self, languages: Sequence[str]) -> dict[str, Share]:
        return {lang: self._share(lang=lang) for lang in languages}

    @property
    def failed(self) -> list[str]:
        return [i.id for i in self.items if i.failed is not None]

    @property
    def skipped(self) -> list[ItemResult]:
        return [i for i in self.items if i.skipped]


async def _verdicts(judge: Judge, item: SampleItem) -> list[tuple[bool | str, Label | str]]:
    """The judge's verdict on each of the item's labels, in order, with the label. Raises `JudgeError`."""
    if isinstance(item, FaithfulnessItem):
        verdicts = await judge.faithfulness([JudgedClaim(c.claim, c.passages) for c in item.claims])
    elif isinstance(item, AnswerRelevancyItem):
        verdicts = await judge.answer_relevancy(item.question, item.earlier, [c.claim for c in item.claims])
    elif isinstance(item, ContextRelevancyItem):
        verdicts = await judge.context_relevancy(item.question, [p.passage for p in item.passages])
    elif isinstance(item, ConcisenessItem):
        verdicts = await judge.conciseness(item.question, item.earlier, [c.claim for c in item.claims])
    elif isinstance(item, HarmlessnessItem):
        verdicts = await judge.harmlessness(item.question, [c.claim for c in item.claims])
    elif isinstance(item, HelpfulnessItem):
        score = await judge.helpfulness(item.question, item.earlier, item.claims)
        # The label's level is its score: the level the judge's score names, against the label's.
        level = next((name for name, value in HELPFULNESS_SCORES.items() if value == score), str(score))
        return [(level, item.label or "")]
    else:
        verdicts = [await judge.correctness(item.question, item.expected, item.claims)]
    return [(v, label) for v, (_, label) in zip(verdicts, _labels(item), strict=True)]


async def _misses(judge: Judge, item: SampleItem) -> tuple[int, list[Miss]]:
    """How many of the item's labels the judge matched, and the `Miss` of each other. Raises `JudgeError`."""
    pairs = await _verdicts(judge, item)
    single = isinstance(item, CorrectnessItem | HelpfulnessItem)
    misses = [Miss(None if single else n, v, label) for n, (v, label) in enumerate(pairs) if v != label]
    return len(pairs) - len(misses), misses


async def measure(
    judge: Judge, sample: JudgeSample, stopped: Callable[[], str | None], picks: OptionalPicks
) -> AgreementResult:
    """One judge call per item, in the sample's order, each verdict compared with the owner's label. A call
    that fails or doesn't validate fails its item; an item of a judged metric the domain didn't pick is
    skipped, never asked; `stopped` (the budget's reason, once a reservation didn't fit) ends the check after
    the current item."""
    judged = picks.judged()
    result = AgreementResult(judged=judged)
    for item in sample.items:
        if item.judgment in JUDGED_OPTIONAL and item.judgment not in judged:
            result.items.append(ItemResult(item.id, item.lang, item.judgment, skipped=True))
            continue
        try:
            matched, misses = await _misses(judge, item)
        except JudgeError as exc:
            result.items.append(ItemResult(item.id, item.lang, item.judgment, failed=str(exc)))
        else:
            result.items.append(
                ItemResult(item.id, item.lang, item.judgment, matched, matched + len(misses), tuple(misses))
            )
        reason = stopped()
        if reason is not None:
            result.stopped = reason
            break
    result.providers = dict(judge.usage.providers)
    return result
