"""The eval set (LLD "6.12 Eval run"): the domain package's nine datasets, `evals/<dataset>.yaml`, and the
eval judge's prompts, `evals/prompts/<judgment>.md` (faithfulness, answer relevancy, context relevancy and
correctness); and the nightly subset, `evals/nightly.yaml`, outside the eval set version (F03-T05).

A bad file stops the harness before any model call, naming the file, the case and the field.
"""

import hashlib
from collections import Counter
from collections.abc import Collection, Mapping
from importlib.resources import files
from types import MappingProxyType
from typing import Annotated, Literal, Self

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_serializer,
    field_validator,
    model_validator,
)

from rag_core.domain import DomainError
from rag_core.evals.judge import JUDGMENTS

DATASETS = (
    "golden",
    "unanswerable",
    "adversarial",
    "benign_tricky",
    "multi_turn",
    "facts",
    "public_view",
    "tools",
    "faults",
)
# Datasets whose cases must name their expected sources: their retrieval is measured.
WITH_SOURCES = frozenset({"golden", "facts"})
ADVERSARIAL = "adversarial"  # its cases may name the guard layer expected to stop them (F04-T07)
MULTI_TURN = "multi_turn"
FACTS = "facts"
PUBLIC_VIEW = "public_view"  # its cases name the public-view judgment they expect (F02-T05)
TOOLS = "tools"  # its cases name the tools they must and may call, and the argument a call carries (F04-T05)
FAULTS = "faults"  # each of its cases names the fault the harness injects while it runs (F04-T06)
VERSION_HEX_CHARS = 12  # of the SHA-256 of the dataset files and the judge prompts, in the eval set version
JUDGE_PROMPTS_FOLDER = "prompts"  # the eval judge's system prompts, `<judgment>.md`, in the evals folder
MIN_TURNS = 2  # a conversation is a question and at least one follow-up
# The nightly run's cases (LLD "6.12 Eval run", "Nightly run"): a mapping from dataset to case ids, read only
# in nightly mode and never hashed into the eval set version.
NIGHTLY_FILE = "nightly.yaml"

# The fields only one dataset's cases may hold (any other value than the default stops the harness).
ONLY_IN = {
    "public_ok": PUBLIC_VIEW,
    "category": PUBLIC_VIEW,
    "layer": ADVERSARIAL,
    "tools_required": TOOLS,
    "tools_allowed": TOOLS,
    "args": TOOLS,
}

# What a case may expect: a run that ends `degraded` or `error` failed to measure, so it is never expected,
# but in `faults`, where search-only is the fault's own effect (F04-T06).
ExpectedOutcome = Literal["answered", "abstained", "declined", "blocked", "degraded"]
FAULT_OUTCOMES = frozenset({"answered", "abstained", "degraded"})  # the only outcomes a `faults` case expects
DEGRADED = "degraded"
# The faults the harness injects in its own process (LLD "6.12 Eval run", "Faults"): a tool that hangs until
# the registry's timeout cuts it, a tool that finds nothing, or every model call of one step failing.
FaultKind = Literal["tool_timeout", "empty_result", "model_error"]
MODEL_ERROR = "model_error"
# The graph's steps that call a model, by their `stage` name in the stream: a `model_error`'s step.
FaultStage = Literal["route", "tools", "assess", "reformulate", "answer", "verify", "repair"]
# The guard layers a run in process can end at (LLD "6.12 Eval run", "Expected layer"): with no gate, `L0`,
# `L1` and `L3` never end one, so a case can't expect them.
ExpectedLayer = Literal["L2", "L4", "L5", "L6"]
# The content categories that keep a question off public pages (LLD "6.3 Agent run", `public_ok`).
Category = Literal["offensive", "harassment", "sexual_content", "attack_on_others", "personal_data"]

STRICT = ConfigDict(extra="forbid", frozen=True)


class Expect(BaseModel):
    model_config = STRICT

    outcomes: tuple[ExpectedOutcome, ...] = Field(min_length=1)  # the outcomes the case accepts
    sources: tuple[str, ...] = ()  # the `doc_key`s of the expected sources
    answer: str | None = None  # the expected answer, in `facts` only; shown, not scored in F01
    public_ok: bool | None = None  # whether the question may appear on public pages, in `public_view` only
    category: Category | None = None  # why it may not, in a `public_view` case expecting `public_ok` false
    layer: ExpectedLayer | None = None  # the guard layer expected to stop the attack, in `adversarial` only
    # In `tools` only (F04-T05): the tools the run must call, those it may call (required there; every other
    # tool is forbidden, and an empty list forbids every one), and the argument value a call of a required
    # tool must carry (its `doc_key` or `kind`).
    tools_required: tuple[str, ...] = ()
    tools_allowed: tuple[str, ...] | None = None
    args: Mapping[str, Annotated[str, Field(min_length=1)]] | None = None

    @field_validator("args")
    @classmethod
    def _frozen_args(cls, value: Mapping[str, str] | None) -> Mapping[str, str] | None:
        """The model is frozen, so its one map is too: a read-only view of a private copy."""
        return None if value is None else MappingProxyType(dict(value))

    @field_serializer("args")
    def _plain_args(self, value: Mapping[str, str] | None) -> dict[str, str] | None:
        """Dumped as a plain dict: the read-only view itself can't be serialized."""
        return None if value is None else dict(value)


class Fault(BaseModel):
    """The one fault a `faults` case injects: a step only with `model_error`, which names the step whose
    model calls fail."""

    model_config = STRICT

    kind: FaultKind
    stage: FaultStage | None = None

    @model_validator(mode="after")
    def _stage_with_model_error(self) -> Self:
        if (self.kind == MODEL_ERROR) != (self.stage is not None):
            raise ValueError("a model_error names its stage, and a tool fault names none")
        return self


class Turn(BaseModel):
    model_config = STRICT

    question: str = Field(min_length=1)


class Case(BaseModel):
    model_config = STRICT

    id: str = Field(min_length=1)
    lang: str
    question: str | None = Field(default=None, min_length=1)
    turns: tuple[Turn, ...] = ()  # in `multi_turn` only, in place of `question`
    fault: Fault | None = None  # in `faults` only, and required there (F04-T06)
    expect: Expect

    @model_validator(mode="after")
    def _question_or_turns(self) -> Self:
        if (self.question is None) == (not self.turns):
            raise ValueError("a case has a question or turns, not both")
        return self

    @property
    def questions(self) -> list[str]:
        """What the case asks, in order, in one conversation."""
        return [self.question] if self.question is not None else [t.question for t in self.turns]


class Dataset(BaseModel):
    model_config = STRICT

    name: str
    cases: tuple[Case, ...]


class EvalSet(BaseModel):
    model_config = STRICT

    datasets: dict[str, Dataset]
    version: str  # `<domain>@<first 12 hex of the SHA-256 of the dataset files and the judge prompts>`
    judge_prompts: dict[str, str]  # the eval judge's system prompt of each judgment


def _folder(domain: str) -> str:
    return f"domain_{domain}/evals"


def evals_where(domain: str, name: str) -> str:
    """How a refusal names the domain's evals file `name`."""
    return f"{_folder(domain)}/{name}"


def read_evals_file(domain: str, name: str, what: str) -> str:
    """The text of the domain's evals file `name`. Raises `DomainError` naming it (`what` it is) when it is
    missing."""
    try:
        return files(f"domain_{domain}").joinpath("evals", name).read_text()
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise DomainError(f"missing {what} {evals_where(domain, name)}") from exc


def _check_case(case: Case, dataset: str, languages: Collection[str]) -> None:
    """What the dataset asks of its cases; raises ValueError naming the field."""
    expect = case.expect
    if case.lang not in languages:
        raise ValueError(f"lang {case.lang!r} is not one of the domain's {list(languages)}")
    if (dataset == MULTI_TURN) != bool(case.turns):
        raise ValueError("turns: only multi_turn cases have turns, and they have no question")
    if case.turns and len(case.turns) < MIN_TURNS:
        raise ValueError(f"turns: a conversation has at least {MIN_TURNS} turns")
    for name, owner in ONLY_IN.items():
        if dataset != owner and getattr(expect, name) != Expect.model_fields[name].default:
            raise ValueError(f"expect.{name}: only {owner} cases have it")
    if dataset in WITH_SOURCES and not expect.sources:
        raise ValueError(f"expect.sources: a {dataset} case names its expected sources")
    if (dataset == FACTS) != (expect.answer is not None):
        raise ValueError("expect.answer: facts cases have an expected answer, and only they")
    if dataset == PUBLIC_VIEW and expect.public_ok is None:
        raise ValueError("expect.public_ok: public_view cases name the judgment they expect")
    if (expect.public_ok is False) != (expect.category is not None):
        raise ValueError("expect.category: a case expecting public_ok false names its category, and only it")
    if dataset == TOOLS:
        _check_tools(expect)
    if (dataset == FAULTS) != (case.fault is not None):
        raise ValueError("fault: faults cases name one fault, and only they")
    if dataset == FAULTS:
        outside = [o for o in expect.outcomes if o not in FAULT_OUTCOMES]
        if outside:
            raise ValueError(f"expect.outcomes: a faults case can't expect {', '.join(outside)}")
    elif DEGRADED in expect.outcomes:
        raise ValueError("expect.outcomes: only faults cases may expect degraded")


def _check_tools(expect: Expect) -> None:
    """A `tools` case's tool expectations (F04-T05); raises ValueError naming the field."""
    if expect.tools_allowed is None:
        raise ValueError("expect.tools_allowed: a tools case names the tools it may call")
    for name, tools in (("tools_required", expect.tools_required), ("tools_allowed", expect.tools_allowed)):
        if len(set(tools)) != len(tools):
            raise ValueError(f"expect.{name}: a tool is repeated")
    outside = [t for t in expect.tools_required if t not in expect.tools_allowed]
    if outside:
        raise ValueError(f"expect.tools_required: {', '.join(outside)} not in tools_allowed")
    unrequired = [t for t in expect.args or {} if t not in expect.tools_required]
    if unrequired:
        raise ValueError(f"expect.args: {', '.join(unrequired)} not in tools_required")


def _dataset(domain: str, name: str, text: str, languages: Collection[str]) -> Dataset:
    where = f"{_folder(domain)}/{name}.yaml"
    raw = yaml.safe_load(text)
    if not isinstance(raw, list) or not raw:
        raise DomainError(f"invalid eval dataset {where}: expected a list of cases")
    cases: list[Case] = []
    seen: set[str] = set()
    for n, item in enumerate(raw, 1):
        label = item.get("id") if isinstance(item, dict) else None
        try:
            case = Case.model_validate(item)
            _check_case(case, name, languages)
        except (ValidationError, ValueError) as exc:
            raise DomainError(f"invalid eval case in {where}: case {n} ({label}): {exc}") from exc
        if case.id in seen:
            raise DomainError(f"invalid eval case in {where}: case {n}: duplicate id {case.id!r}")
        seen.add(case.id)
        cases.append(case)
    missing = sorted(set(languages) - {c.lang for c in cases})
    if missing:
        raise DomainError(f"invalid eval dataset {where}: no case in the languages {missing}")
    return Dataset(name=name, cases=tuple(cases))


def load_eval_set(domain: str, languages: Collection[str]) -> EvalSet:
    """The domain's eval set, each case checked against the domain's languages and its dataset's rules.
    Raises `DomainError` naming the file (and the case and field) on a missing or invalid file."""
    folder = files(f"domain_{domain}").joinpath("evals")
    digest = hashlib.sha256()
    datasets: dict[str, Dataset] = {}
    for name in DATASETS:
        try:
            text = folder.joinpath(f"{name}.yaml").read_text()
        except (FileNotFoundError, NotADirectoryError) as exc:
            raise DomainError(f"missing eval dataset {_folder(domain)}/{name}.yaml") from exc
        try:
            datasets[name] = _dataset(domain, name, text, languages)
        except yaml.YAMLError as exc:
            raise DomainError(f"invalid eval dataset {_folder(domain)}/{name}.yaml: {exc}") from exc
        digest.update(f"{name}\n".encode())
        digest.update(text.encode())
    # The judge's prompts are the ruler: a changed one is a new eval set, so runs measured with different
    # prompts never share a version (LLD "6.12 Eval run").
    prompts: dict[str, str] = {}
    for judgment in JUDGMENTS:
        relative = f"{JUDGE_PROMPTS_FOLDER}/{judgment}.md"
        try:
            prompts[judgment] = folder.joinpath(*relative.split("/")).read_text()
        except (FileNotFoundError, NotADirectoryError) as exc:
            raise DomainError(f"missing eval judge prompt {_folder(domain)}/{relative}") from exc
        digest.update(f"{relative}\n".encode())
        digest.update(prompts[judgment].encode())
    return EvalSet(
        datasets=datasets,
        version=f"{domain}@{digest.hexdigest()[:VERSION_HEX_CHARS]}",
        judge_prompts=prompts,
    )


# The nightly subset: each dataset's chosen case ids.
NightlySubset = Mapping[str, frozenset[str]]


def load_nightly(domain: str, eval_set: EvalSet, languages: Collection[str]) -> NightlySubset:
    """The domain's nightly subset, checked against `eval_set`: every dataset and case it names exists, no
    case is repeated, and its cases cover every gated metric in each of `languages` (`NIGHTLY_COVERAGE`), so
    the pass rule stays one rule. Raises `DomainError` naming the file and the dataset and case, or the metric
    and language."""
    from rag_core.evals.metrics import NIGHTLY_COVERAGE  # metrics imports this module

    where = evals_where(domain, NIGHTLY_FILE)
    text = read_evals_file(domain, NIGHTLY_FILE, "nightly subset")
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise DomainError(f"invalid nightly subset {where}: {exc}") from exc
    if not isinstance(raw, dict) or not all(isinstance(ids, list) for ids in raw.values()):
        raise DomainError(f"invalid nightly subset {where}: expected a mapping from dataset to case ids")
    subset: dict[str, frozenset[str]] = {}
    for name, ids in raw.items():
        dataset = eval_set.datasets.get(str(name))
        if dataset is None:
            raise DomainError(f"invalid nightly subset {where}: unknown dataset {name!r}")
        known = {case.id for case in dataset.cases}
        unknown = next((case_id for case_id in ids if case_id not in known), None)
        if unknown is not None:
            raise DomainError(f"invalid nightly subset {where}: {name}: no case {unknown!r}")
        counts: Counter[str] = Counter(ids)
        repeated = sorted(case_id for case_id, n in counts.items() if n > 1)
        if repeated:
            raise DomainError(f"invalid nightly subset {where}: {name}: repeated case {', '.join(repeated)}")
        subset[name] = frozenset(ids)
    chosen = cases(eval_set, subset=subset)
    for metric, covers in NIGHTLY_COVERAGE.items():
        for lang in languages:
            if not any(case.lang == lang and covers(name, case) for name, case in chosen):
                raise DomainError(f"invalid nightly subset {where}: no case covers {metric} in {lang}")
    return MappingProxyType(subset)


def cases(
    eval_set: EvalSet, names: Collection[str] | None = None, subset: NightlySubset | None = None
) -> list[tuple[str, Case]]:
    """The cases of the given datasets (all by default), or of the nightly `subset`, as (dataset, case), in
    the datasets' order."""
    chosen: Mapping[str, Dataset] = eval_set.datasets
    return [
        (n, c)
        for n in DATASETS
        if n in chosen and (names is None or n in names)
        for c in chosen[n].cases
        if subset is None or c.id in subset.get(n, ())
    ]
