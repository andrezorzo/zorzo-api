"""F05-T31 AC1 (unit): the scope rule of a sized pre-release run (LLD "6.12 Eval run", "Short run"), over
`choose_scope` and `fingerprints`, and the retrieval sweep's comparison, over `sweep` with fake retrieval
ports."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from types import MappingProxyType, SimpleNamespace
from typing import Any

import pytest
import yaml
from rag_core.domain import load_domain
from rag_core.evals.config import EvalConfig, load_eval_config
from rag_core.evals.datasets import Case, Dataset, EvalSet, load_eval_set
from rag_core.evals.nightly import load_nightly
from rag_core.evals.optional import NO_PICKS, Pick
from rag_core.evals.runner import EVAL_RETRY_ROUNDS, RunReport, apply_sweep
from rag_core.evals.scope import Baseline, choose_scope, fingerprints, missing_cases
from rag_core.evals.sweep import SweepResult, sweep, sweep_passed
from rag_core.limits import load_limits
from rag_core.ports import ChunkSource, Fingerprints, LinkedRun, SearchHit

from tests.conftest import ROOT

EVAL_SET = load_eval_set("zorzo", load_domain("zorzo").languages)
EVALS = load_eval_config(ROOT / "config" / "evals.yaml")
BASE_SET = load_nightly("zorzo", EVAL_SET, load_domain("zorzo").languages)
CONFIG, JUDGE, TAG = "c" * 64, "openrouter/judge-one", "bge-m3:567m"
MAX_DOCUMENTS = 4
HEX_CHARS = 12  # LLD "6.12 Eval run", "Short run": the first 12 hex of the SHA-256


def _case(text: str) -> Case:
    [raw] = yaml.safe_load(text)
    return Case.model_validate(raw)


def _set(*cases: Case) -> EvalSet:
    """A one-dataset eval set of `cases`, with zorzo's judge prompts and picks."""
    return EVAL_SET.model_copy(update={"datasets": {"golden": Dataset(name="golden", cases=cases)}})


CASE = """
- id: en-one
  lang: en
  question: Where does André work?
  expect: {outcomes: [answered], sources: [faq-en]}
"""
# The same case, written another way: key order, quotes, block style and comments.
CASE_REFORMATTED = """
- # the same case
  expect:
    sources: ["faq-en"]
    outcomes:
      - answered
  question: "Where does André work?"
  lang: 'en'
  id: en-one
"""


def _cases(eval_set: EvalSet) -> Mapping[str, str]:
    return fingerprints(eval_set, EVALS).cases


def test_a_cases_fingerprint_changes_with_any_of_its_fields_and_not_with_the_files_formatting() -> None:
    plain = _cases(_set(_case(CASE)))
    assert list(plain) == ["golden/en-one"]
    assert len(plain["golden/en-one"]) == HEX_CHARS
    assert _cases(_set(_case(CASE_REFORMATTED))) == plain
    changes = [
        CASE.replace("Where does", "Where did"),  # the question
        CASE.replace("lang: en", "lang: pt"),  # the language
        CASE.replace("[faq-en]", "[faq-en, site-en]"),  # the expected sources
        CASE.replace("[answered]", "[answered, abstained]"),  # the outcomes
    ]
    for changed in changes:
        assert _cases(_set(_case(changed)))["golden/en-one"] != plain["golden/en-one"], changed
    renamed = _cases(_set(_case(CASE.replace("en-one", "en-two"))))
    assert list(renamed) == ["golden/en-two"]  # a renamed case is a new one


def test_fingerprints_cover_every_case_of_the_eval_set() -> None:
    every = {f"{name}/{case.id}" for name, dataset in EVAL_SET.datasets.items() for case in dataset.cases}
    assert set(_cases(EVAL_SET)) == every


def _ruler(eval_set: EvalSet = EVAL_SET, evals: EvalConfig = EVALS) -> str:
    return fingerprints(eval_set, evals).ruler


def test_the_ruler_changes_with_a_judge_prompt_a_metric_pick_or_a_target_and_not_with_the_budget() -> None:
    ruler = _ruler()
    assert len(ruler) == HEX_CHARS
    prompts = dict(EVAL_SET.judge_prompts)
    prompts["faithfulness"] += "\nOne more rule."
    picks = dict(EVAL_SET.metrics.picks)
    picks["tokens_per_answer"] = Pick(target=123.0)
    changed = [
        _ruler(EVAL_SET.model_copy(update={"judge_prompts": prompts})),
        _ruler(
            EVAL_SET.model_copy(update={"metrics": replace(EVAL_SET.metrics, picks=MappingProxyType(picks))})
        ),
        _ruler(evals=EVALS.model_copy(update={"targets": EVALS.targets.model_copy(update={"decline": 0.5})})),
        _ruler(evals=EVALS.model_copy(update={"foreign_language_min": 0.7})),
        _ruler(evals=EVALS.model_copy(update={"unmeasured_max": 0.1})),
    ]
    assert all(other != ruler for other in changed)
    unchanged = [
        _ruler(evals=EVALS.model_copy(update={"run_budget_usd": 9.0, "nightly_run_budget_usd": 1.0})),
        _ruler(evals=EVALS.model_copy(update={"retry_wait_s": 1.0, "short_run_max_documents": 9})),
        _ruler(evals=EVALS.model_copy(update={"judge": EVALS.judge.model_copy(update={"timeout": 5.0})})),
    ]
    assert unchanged == [ruler] * len(unchanged)


CURRENT = fingerprints(EVAL_SET, EVALS)
DOCUMENTS = {"faq-en": "h1", "faq-pt": "h2", "narrative-en": "h3", "site-design": "h4", "about-en": "h5"}


def _run(**fields: Any) -> LinkedRun:
    defaults: dict[str, Any] = {
        "id": 7,
        "corpus_version": 1,
        "passed": True,
        "judge_model": JUDGE,
        "model_config_version": CONFIG,
        "eval_set_version": EVAL_SET.version,
        "judge_agreement": None,
        "app_env": "production",
        "newer_run": None,
        "run_kind": "pre_release",
        "fingerprints": CURRENT,
        "swept_version": None,
    }
    return LinkedRun(**{**defaults, **fields})


def _baseline(**fields: Any) -> Baseline:
    defaults: dict[str, Any] = {"version": 1, "embed_model_tag": TAG, "documents": DOCUMENTS, "run": _run()}
    return Baseline(**{**defaults, **fields})


def _scope(
    candidate: Mapping[str, str] = DOCUMENTS,
    baseline: Baseline | None = None,
    *,
    tag: str = TAG,
    current: Fingerprints = CURRENT,
    config: str = CONFIG,
    judge: str = JUDGE,
    max_documents: int = MAX_DOCUMENTS,
) -> Any:
    return choose_scope(
        candidate,
        tag,
        _baseline() if baseline is None else baseline,
        EVAL_SET,
        BASE_SET,
        current,
        model_config_version=config,
        judge_model=judge,
        max_documents=max_documents,
    )


def _keys(chosen: Mapping[str, frozenset[str]]) -> set[str]:
    return {f"{name}/{case_id}" for name, ids in chosen.items() for case_id in ids}


def _expecting(*doc_keys: str) -> set[str]:
    return {
        f"{name}/{case.id}"
        for name, dataset in EVAL_SET.datasets.items()
        for case in dataset.cases
        if set(case.expect.sources) & set(doc_keys)
    }


def test_a_changed_document_chooses_the_base_set_and_the_cases_that_expect_it() -> None:
    scope = _scope({**DOCUMENTS, "faq-en": "changed"})
    assert scope.kind == "short" and scope.reasons == ()
    assert (scope.changed_documents, scope.new_documents, scope.changed_cases) == (("faq-en",), (), ())
    assert _expecting("faq-en")  # zorzo's eval set has cases on the FAQ
    assert _keys(scope.cases) == _keys(BASE_SET) | _expecting("faq-en")


def test_a_new_document_and_a_changed_case_join_the_short_run() -> None:
    old = dict(CURRENT.cases)
    changed_case = next(key for key in old if key not in _keys(BASE_SET))
    old[changed_case] = "0" * HEX_CHARS
    del old[next(key for key in reversed(list(old)) if key not in _keys(BASE_SET) and key != changed_case)]
    baseline = _baseline(run=_run(fingerprints=Fingerprints(CURRENT.ruler, old)))
    new_docs = {**DOCUMENTS, "site-design-pt": "new"}
    scope = _scope(new_docs, baseline)
    assert scope.kind == "short"
    assert scope.new_documents == ("site-design-pt",)
    missing = set(CURRENT.cases) - set(old)
    assert set(scope.changed_cases) == {changed_case, *missing}  # a case the linked run lacks is a new one
    assert _keys(scope.cases) == _keys(BASE_SET) | _expecting("site-design-pt") | {changed_case, *missing}


def test_the_short_runs_cases_keep_the_eval_sets_order() -> None:
    scope = _scope({**DOCUMENTS, "faq-en": "changed"})
    order = [f"{name}/{case.id}" for name, dataset in EVAL_SET.datasets.items() for case in dataset.cases]
    assert scope.case_keys == [key for key in order if key in _keys(scope.cases)]


def test_a_renamed_document_is_a_removed_one() -> None:
    renamed = {key: value for key, value in DOCUMENTS.items() if key != "about-en"} | {"about-me-en": "h5"}
    scope = _scope(renamed)
    assert scope.kind == "full" and scope.cases is None
    assert scope.reasons == ("documents removed: about-en",)
    assert scope.new_documents == ("about-me-en",)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"baseline": None}, "no active corpus version"),
        ({"run": None}, "active corpus version 1 has no linked eval run"),
        ({"fingerprints": None}, "the active version's linked run 7 has no fingerprints"),
        ({"config": "d" * 64}, "models config changed"),
        ({"judge": "openrouter/judge-two"}, "eval judge changed"),
        ({"ruler": "f" * HEX_CHARS}, "eval ruler changed"),
        ({"tag": "other-embedder"}, "embedding model changed"),
        ({"max_documents": 0}, "1 documents changed or new, more than SHORT_RUN_MAX_DOCUMENTS (0)"),
    ],
    ids=[
        "no active",
        "no linked run",
        "no fingerprints",
        "models",
        "judge",
        "ruler",
        "embedder",
        "threshold",
    ],
)
def test_what_the_short_run_cant_choose_needs_a_full_run_naming_why(
    change: dict[str, Any], reason: str
) -> None:
    candidate = {**DOCUMENTS, "faq-en": "changed"}
    if "baseline" in change:
        scope = choose_scope(
            candidate, TAG, None, EVAL_SET, BASE_SET, CURRENT,
            model_config_version=CONFIG, judge_model=JUDGE, max_documents=MAX_DOCUMENTS,
        )  # fmt: skip
    else:
        baseline = _baseline()
        if "run" in change:
            baseline = _baseline(run=None)
        if "fingerprints" in change:
            baseline = _baseline(run=_run(fingerprints=None))
        current = Fingerprints(change["ruler"], CURRENT.cases) if "ruler" in change else CURRENT
        scope = _scope(
            candidate,
            baseline,
            tag=change.get("tag", TAG),
            current=current,
            config=change.get("config", CONFIG),
            judge=change.get("judge", JUDGE),
            max_documents=change.get("max_documents", MAX_DOCUMENTS),
        )
    assert scope.kind == "full" and scope.cases is None
    assert scope.reasons == (reason,)


def test_an_unchanged_candidate_runs_the_base_set_alone() -> None:
    scope = _scope()
    assert scope.kind == "short"
    assert _keys(scope.cases) == _keys(BASE_SET)


def test_missing_cases_names_each_chosen_case_the_run_didnt_ask_in_the_eval_sets_order() -> None:
    scope = _scope({**DOCUMENTS, "faq-en": "changed"})
    asked = set(scope.case_keys[1:-1])
    assert missing_cases(scope, asked) == [scope.case_keys[0], scope.case_keys[-1]]
    assert missing_cases(scope, set(scope.case_keys)) == []


# -- The retrieval sweep -------------------------------------------------------------------------------------

LIMITS = load_limits(ROOT / "config" / "limits.yaml")
SWEEP_CASES = """
- id: en-faq
  lang: en
  question: q-faq
  expect: {outcomes: [answered], sources: [faq-en]}
- id: en-new
  lang: en
  question: q-new
  expect: {outcomes: [answered], sources: [brand-new]}
- id: pt-story
  lang: pt
  question: q-story
  expect: {outcomes: [answered], sources: [narrativa-pt]}
- id: en-levels
  lang: en
  question: q-levels
  expect: {outcomes: [answered], sources: [faq-en]}
"""


@dataclass
class _Side:
    """What one version's retrieval finds for each question: the `doc_key`s in rank order."""

    found: Mapping[str, Sequence[str]]
    documents: set[str]


@dataclass
class _Ports:
    """Fake retrieval ports: a search per version, a store that names each hit's document, two local rerank
    levels whose first fails for the questions in `fallback[version]`, and, with `remote`, the gateway's
    `rerank` stage, answered by the entry `remote[version]` names (F05-T33)."""

    sides: Mapping[int, _Side]
    fallback: Mapping[int, set[str]] = field(default_factory=dict)
    fails: int | None = None  # how many times the first level fails a `fallback` question; None: always
    retry_wait_s: float = 0.0  # `EVAL_RETRY_WAIT`; the tests never wait
    stop_after: int | None = None  # the budget stops the run after this many rerank calls; None: never
    failed: dict[str, int] = field(default_factory=dict)  # each `fallback` question's failures so far
    reranks: int = 0
    remote: Mapping[int, str] | None = None
    limits: Any = LIMITS
    calls: list[tuple[int, str]] = field(default_factory=list)  # each search, (version, question)
    keys: dict[int, str] = field(default_factory=dict)  # each hit's document, by chunk id
    versions: dict[int, int] = field(default_factory=dict)  # each hit's version, by chunk id

    def __post_init__(self) -> None:
        self.embedder = _Embedder()
        self.vectors = _Vectors(self)
        self.store = _Store(self)
        self.rerankers = [_Level(self, "first-level"), _Level(self, "second-level")]
        self.gateway = None if self.remote is None else _Gateway(self)
        self.budget_reached = self.rerankers[0].budget_reached


class _Embedder:
    tag = "fake"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.0] for _ in texts]


class _Vectors:
    def __init__(self, ports: _Ports) -> None:
        self.ports = ports

    async def search(self, vector: Any, query: str, k: int, version: int, *rest: Any) -> list[SearchHit]:
        self.ports.calls.append((version, query))
        hits = []
        for key in self.ports.sides[version].found.get(query, []):
            chunk_id = len(self.ports.keys) + 1
            self.ports.keys[chunk_id] = key
            self.ports.versions[chunk_id] = version
            hits.append(SearchHit(chunk_id, key, f"{version}:{query}", 0.0, 1))  # the version, for `_Gateway`
        return hits


class _Store:
    def __init__(self, ports: _Ports) -> None:
        self.ports = ports

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        return {i: ChunkSource(self.ports.keys[i], "en", "") for i in chunk_ids}

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        return {key: "en" for key in doc_keys if key in self.ports.sides[version].documents}


class _Level:
    def __init__(self, ports: _Ports, name: str) -> None:
        self.ports, self.name = ports, name

    async def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        version = self.ports.versions[hits[0].id]
        if self.name == "first-level":
            self.ports.reranks += 1
        if self.name == "first-level" and query in self.ports.fallback.get(version, set()):
            failures = self.ports.failed.get(query, 0)
            if self.ports.fails is None or failures < self.ports.fails:
                self.ports.failed[query] = failures + 1
                raise RuntimeError("the first level failed")
        return list(hits)

    def budget_reached(self) -> str | None:
        stop = self.ports.stop_after
        return "EVAL_RUN_BUDGET_USD" if stop is not None and self.ports.reranks >= stop else None


@dataclass(frozen=True)
class _Reranked:
    scores: list[float]
    model: str
    provider: str = "openrouter"
    cost_usd: float = 0.0
    fallback_reason: str | None = None


class _Gateway:
    """The gateway's `rerank` stage: the entry `remote[version]` answers, keeping the search's order."""

    def __init__(self, ports: _Ports) -> None:
        self.ports = ports
        self.config = SimpleNamespace(stage=lambda name: SimpleNamespace(chain=["paid", "free"]))

    async def rerank(self, query: str, documents: list[str], **kwargs: Any) -> _Reranked:
        version = int(documents[0].split(":", 1)[0])
        assert self.ports.remote is not None
        return _Reranked([float(-n) for n in range(len(documents))], self.ports.remote[version])


ACTIVE, CANDIDATE = 1, 2
DOCS = {"faq-en", "narrativa-pt", "site-en"}


def _sweep_set() -> EvalSet:
    [*raw] = yaml.safe_load(SWEEP_CASES)
    return _set(*(Case.model_validate(item) for item in raw))


async def _sweep(ports: _Ports) -> Any:
    fakes: Any = ports  # the fake ports hold what the sweep reads, not the ports' full types
    return await sweep(_sweep_set(), ACTIVE, CANDIDATE, fakes, ("en", "pt"), retry_rounds=EVAL_RETRY_ROUNDS)


async def test_the_sweep_compares_only_cases_whose_sources_are_in_both_versions() -> None:
    found = {"q-faq": ["faq-en", "site-en"], "q-story": ["site-en", "narrativa-pt"], "q-levels": ["faq-en"]}
    ports = _Ports({ACTIVE: _Side(found, DOCS), CANDIDATE: _Side(found, DOCS | {"brand-new"})})
    result = await _sweep(ports)
    assert {query for _, query in ports.calls} == {"q-faq", "q-story", "q-levels"}  # never `en-new`'s
    assert result.active_version == ACTIVE
    assert result.languages == {
        "en": {"mrr_active": 1.0, "mrr_candidate": 1.0, "n": 2},
        "pt": {"mrr_active": 0.5, "mrr_candidate": 0.5, "n": 1},
    }
    assert (result.lost, result.unmeasured) == ([], [])
    assert sweep_passed(result, EVALS.sweep_mrr_drop_max)


async def test_a_case_reranked_at_two_levels_is_unmeasured() -> None:
    found = {"q-faq": ["faq-en"], "q-story": ["narrativa-pt"], "q-levels": ["site-en", "faq-en"]}
    worse = {**found, "q-levels": ["site-en", "narrativa-pt", "faq-en"]}
    ports = _Ports(
        {ACTIVE: _Side(found, DOCS), CANDIDATE: _Side(worse, DOCS)}, fallback={CANDIDATE: {"q-levels"}}
    )
    result = await _sweep(ports)
    assert result.unmeasured == ["golden/en-levels"]
    assert result.languages["en"] == {"mrr_active": 1.0, "mrr_candidate": 1.0, "n": 1}  # left out of both
    assert sweep_passed(result, EVALS.sweep_mrr_drop_max)  # its unmeasured count is the run's to judge


@pytest.mark.parametrize(
    ("entries", "unmeasured"),
    [
        (
            {ACTIVE: "paid/rerank", CANDIDATE: "free/rerank"},
            ["golden/en-faq", "golden/en-levels", "golden/pt-story"],
        ),
        ({ACTIVE: "paid/rerank", CANDIDATE: "paid/rerank"}, []),
    ],
    ids=["paid against free", "paid on both"],
)
async def test_two_entries_of_the_remote_rerank_stage_are_two_levels(
    entries: dict[int, str], unmeasured: list[str]
) -> None:
    """F05-T31 on F05-T33: the level is the entry that ranked, read from its `model` event, so the paid
    reranker on one side and a free one on the other are not compared."""
    found = {"q-faq": ["faq-en"], "q-story": ["narrativa-pt"], "q-levels": ["faq-en"]}
    ports = _Ports({ACTIVE: _Side(found, DOCS), CANDIDATE: _Side(found, DOCS)}, remote=entries)
    result = await _sweep(ports)
    assert sorted(result.unmeasured) == unmeasured


@pytest.mark.parametrize(
    ("fails", "unmeasured"),
    [(1, []), (EVAL_RETRY_ROUNDS, []), (EVAL_RETRY_ROUNDS + 1, ["golden/en-levels"])],
    ids=["measured on the first retry", "measured on the last retry", "unmeasured after every round"],
)
async def test_a_case_ranked_at_two_levels_is_asked_again_like_a_runs_case(
    fails: int, unmeasured: list[str]
) -> None:
    """F05-T31 (owner's decision, 2026-12-24): a case whose sides ranked at two levels is swept again, both
    sides, up to `EVAL_RETRY_ROUNDS` rounds; only one still unmeasured after them counts."""
    found = {"q-faq": ["faq-en"], "q-story": ["narrativa-pt"], "q-levels": ["faq-en"]}
    ports = _Ports(
        {ACTIVE: _Side(found, DOCS), CANDIDATE: _Side(found, DOCS)},
        fallback={CANDIDATE: {"q-levels"}},
        fails=fails,
    )
    result = await _sweep(ports)
    assert result.unmeasured == unmeasured
    measured = 1 if unmeasured else 2
    assert result.languages["en"] == {"mrr_active": 1.0, "mrr_candidate": 1.0, "n": measured}
    asked = [query for _, query in ports.calls if query == "q-levels"]
    assert len(asked) == 2 * (1 + min(fails, EVAL_RETRY_ROUNDS))  # both sides, each round


async def test_a_budget_stop_ends_the_sweeps_retries() -> None:
    found = {"q-faq": ["faq-en"], "q-story": ["narrativa-pt"], "q-levels": ["faq-en"]}
    ports = _Ports(
        {ACTIVE: _Side(found, DOCS), CANDIDATE: _Side(found, DOCS)},
        fallback={CANDIDATE: {"q-levels"}},
        stop_after=6,  # the budget is reached by the main pass's last case
    )
    result = await _sweep(ports)
    assert result.unmeasured == ["golden/en-levels"]
    assert len([query for _, query in ports.calls if query == "q-levels"]) == 2  # no retry round


async def test_a_case_that_loses_an_expected_source_fails_the_sweep() -> None:
    top_n = LIMITS.rerank_top_n
    others = [f"other-{n}" for n in range(top_n)]
    found = {"q-faq": ["faq-en", *others], "q-story": ["narrativa-pt"], "q-levels": ["faq-en"]}
    pushed = {**found, "q-faq": [*others, "faq-en"]}  # out of the top RERANK_TOP_N
    every = DOCS | set(others)
    result = await _sweep(_Ports({ACTIVE: _Side(found, every), CANDIDATE: _Side(pushed, every)}))
    assert result.lost == [{"case": "golden/en-faq", "sources": ["faq-en"]}]
    assert not sweep_passed(result, EVALS.sweep_mrr_drop_max)


async def test_a_reciprocal_rank_drop_above_the_limit_fails_the_sweep() -> None:
    found = {"q-faq": ["faq-en"], "q-story": ["narrativa-pt"], "q-levels": ["faq-en"]}
    lower = {**found, "q-story": ["site-en", "narrativa-pt"]}  # still in the top N, at rank 2
    result = await _sweep(_Ports({ACTIVE: _Side(found, DOCS), CANDIDATE: _Side(lower, DOCS)}))
    assert result.lost == []
    assert result.languages["pt"] == {"mrr_active": 1.0, "mrr_candidate": 0.5, "n": 1}
    assert not sweep_passed(result, EVALS.sweep_mrr_drop_max)
    assert sweep_passed(result, 0.5)  # a drop of exactly the limit passes


@pytest.mark.parametrize(
    ("failed", "swept_unmeasured", "passed"),
    [
        (["golden/a"], ["golden/a"], True),  # one case, unmeasured in both: counted once
        (["golden/a"], ["golden/b"], False),  # two cases, over the one allowed
    ],
    ids=["same case", "two cases"],
)
def test_a_case_unmeasured_in_the_run_and_the_sweep_counts_once(
    failed: list[str], swept_unmeasured: list[str], passed: bool
) -> None:
    report = RunReport("zorzo@abc", 2, partial=False, picks=NO_PICKS, run_kind="short", passed=True)
    report.metrics = {"failed_to_measure": failed, "unmeasured_allowed": 1}

    apply_sweep(report, SweepResult(1, {}, [], swept_unmeasured), EVALS.sweep_mrr_drop_max)

    assert report.passed is passed
