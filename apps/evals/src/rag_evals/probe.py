"""The probe command (LLD "Configuration", production chains; F02-T14).

    python -m rag_evals.probe --version N --stage STAGE --entry PROVIDER/MODEL [--repeat N] [--models FILE]

Pins the stage to the entry alone and asks the probe's eval cases (`PROBE_CASES`: a golden and a multi-turn
case per language) through the run wiring the eval command builds, on corpus version N for the passages, and
asks on its own, through the graph's steps, every call of the stage's schema the cases didn't reach
(`STAGE_CALLS`). Prints one line per call to the entry and a verdict: passed when every call of the stage
answered valid at least once in every language and at most `PROBE_FAILURE_MAX` of the entry's calls failed.
Exits 0 when it passed, 1 otherwise.
It stores nothing.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Awaitable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import structlog
from rag_core.adapters.factory import ConfigError
from rag_core.agent.context import AgentContext
from rag_core.agent.graph import NODES
from rag_core.agent.nodes import ANSWER_CONTRACT_CALL, AgentRuntime, answer_prompt
from rag_core.agent.state import AgentState
from rag_core.domain import DomainError
from rag_core.evals.datasets import Case, Dataset, EvalSet
from rag_core.evals.runner import (
    CollectingSink,
    EvalWiring,
    Layer,
    MissingSourcesError,
    check_sources,
    run_eval,
)
from rag_core.evals.stage import (
    CANDIDATE_STAGES,
    SECONDS_DECIMALS,
    STAGE_DATASETS,
    CandidateStage,
    ProbeCall,
    ProbeResult,
    parse_candidate,
    probe_entry,
)
from rag_core.models_config import pinned_entry_id
from rag_core.services.gateway import OK, CallRecord, CallStats, ModelGateway, wait_out_cooldown
from rag_core.services.verification import AnswerContract

from rag_evals.wiring import (
    Run,
    RunConfig,
    Started,
    VersionRefusedError,
    finish,
    open_run,
    positive,
    start,
)

log = structlog.get_logger()

# The domain's eval cases the probe asks, as (dataset, id): a golden case runs route, assess (unless its
# passages score past `ASSESS_SKIP_SCORE`), the streamed answer and verify; a multi-turn case runs route with
# its history. One of each per language.
PROBE_CASES: tuple[tuple[str, str], ...] = (
    ("golden", "en-first-job"),
    ("golden", "pt-customer-console"),
    ("multi_turn", "en-longest-employer"),
    ("multi_turn", "pt-first-job-then"),
)
PROBE_DATASETS = tuple(dict.fromkeys(name for name, _ in PROBE_CASES))
PROBE_LAYERS: tuple[Layer, ...] = (
    "end_to_end",
)  # the agent's calls only: no retrieval-only pass, no eval judge
# A router that picks another free model per call is probed several times (LLD "Configuration").
ROUTER_PROVIDER, ROUTER_MODEL = "openrouter", "openrouter/free"
ROUTER_REPEAT = 3
# The probe's tolerance (LLD "Configuration", production chains): the share of the calls to the entry that may
# fail, whatever the kind, and how many times a call still not answered valid in a language is forced.
PROBE_FAILURE_MAX = 0.20
PROBE_FORCE_ATTEMPTS = 3
# Every forced try waits out the entry's cooldown first (a 429's `Retry-After`, else `BREAKER_COOLDOWN`; a 401
# or 404 cooldown too, on each try), up to this long; a longer one (a day's quota) ends the attempts. The cap
# is checked before the gateway adds its 1 s margin, so a wait runs up to 121 s, on top of `--pause`.
PROBE_COOLDOWN_WAIT_MAX_S = 120
PROG = "rag-evals probe"  # how its refusals start
ANSWERED = frozenset({OK, "schema_miss"})  # the model wrote text, valid or not
# Every call of each stage's schema, which the probe asks in every language (LLD "Configuration").
STAGE_CALLS: dict[CandidateStage, tuple[str, ...]] = {
    "route": ("route", "assess", "reformulate"),
    "answer": ("answer", "answer_contract"),
    "judge": ("verify",),
}
# The graph's steps that ask a call on its own (`_run_steps`), when no case reached it: the steps before it
# give it its inputs (the routed query, the passages, the answer). A language's missing calls run as one
# chain of these steps, in `STEP_ORDER`, its state carried along (reformulate runs whatever assess said).
FORCED_STEPS: dict[str, tuple[str, ...]] = {
    "route": ("route",),
    "assess": ("route", "retrieve", "assess"),
    "reformulate": ("route", "reformulate"),
    "answer": ("route", "retrieve", "answer"),
    "answer_contract": ("route", "retrieve", "answer_contract"),
    "verify": ("route", "retrieve", "answer", "verify"),
}
STEP_ORDER = ("route", "retrieve", "assess", "reformulate", "answer", "answer_contract", "verify")


@dataclass(frozen=True)
class Probe:
    result: ProbeResult
    stats: CallStats  # every call of the probe, the other stages' too
    lines: tuple[str, ...]  # for a person: one per call to the entry, then the verdict
    stopped: bool = False  # the run's budget ran out: the probe asked no more, and failed


def default_repeat(candidate: str) -> int:
    return ROUTER_REPEAT if parse_candidate(candidate) == (ROUTER_PROVIDER, ROUTER_MODEL) else 1


def checked_datasets(stage: CandidateStage) -> tuple[str, ...]:
    """The datasets whose expected sources a stage-candidate run checks before any model call: the stage's
    and the probe cases'."""
    return tuple(dict.fromkeys((*STAGE_DATASETS[stage], *PROBE_DATASETS)))


def candidate_key(config: RunConfig, stage: CandidateStage) -> str:
    """The candidate's entry id: the pinned stage holds it alone."""
    return pinned_entry_id(config.models, stage)


def check_probe_cases(config: RunConfig) -> None:
    """The probe's cases are in the config's eval set (`probe_cases`): a start-up check."""
    probe_cases(config.eval_set)


def probe_cases(eval_set: EvalSet) -> list[tuple[str, Case]]:
    """The probe's cases in the eval set; raises ValueError naming one it doesn't have."""
    found = []
    for name, case_id in PROBE_CASES:
        dataset = eval_set.datasets.get(name)
        case = next((c for c in dataset.cases if c.id == case_id), None) if dataset else None
        if case is None:
            raise ValueError(f"probe case {name}/{case_id} is not in the eval set {eval_set.version}")
        found.append((name, case))
    return found


async def run_probe(
    eval_set: EvalSet,
    version: int,
    wiring: EvalWiring,
    gateway: ModelGateway,
    entry: str,
    stage: CandidateStage,
    langs: Mapping[str, str],
    *,
    repeat: int = 1,
    pause_s: float = 0,
) -> Probe:
    """Asks the probe's cases `repeat` times, one at a time (`pause_s` before each run but the first), plus,
    on each pass and in each language, every call of `stage` the cases didn't reach (`STAGE_CALLS`), and
    judges the calls to `entry` (an entry id, `stage`'s candidate). Stops once the run's budget runs out
    (`wiring.budget_reached`), after any run: a stopped probe failed. `langs`: the expected
    sources' languages, already checked (`check_sources`). The gateway must record its calls
    (`build_run_gateway`)."""
    selected = probe_cases(eval_set)
    singles = [
        (case, eval_set.model_copy(update={"datasets": {name: Dataset(name=name, cases=(case,))}}))
        for name, case in selected
    ]
    languages = dict.fromkeys(case.lang for _, case in selected)
    start = gateway.call_count()
    asked: list[tuple[ProbeCall, CallRecord]] = []
    first = True

    async def ask(lang: str, run: Awaitable[object]) -> bool:
        """Runs `run` and keeps its calls to the entry; True once the run's budget ran out."""
        nonlocal first
        if not first and pause_s:
            await asyncio.sleep(pause_s)
        first = False
        before = gateway.call_count()
        await run
        asked.extend(
            (_probe_call(lang, record), record)
            for record in gateway.stats(since=before).calls
            if record.entry == entry
        )
        return wiring.budget_reached() is not None

    async def ask_all() -> bool:
        """Every pass; False when the run's budget stopped it."""
        for _ in range(repeat):
            this_pass = len(asked)
            for case, single in singles:
                if await ask(case.lang, run_eval(single, version, wiring, layers=PROBE_LAYERS, langs=langs)):
                    return False
            for lang in languages:
                question = next(case.questions[0] for _, case in selected if case.lang == lang)
                for _ in range(PROBE_FORCE_ATTEMPTS):
                    valid = _valid(asked[this_pass:], lang)
                    missing = [k for k in STAGE_CALLS[stage] if k not in valid]
                    if not missing:
                        break
                    if not await wait_out_cooldown(gateway, entry, PROBE_COOLDOWN_WAIT_MAX_S):
                        _warn_tries_ended(gateway, entry, lang, missing)
                        break
                    if await ask(lang, _force_missing(missing, question, wiring)):
                        return False
        return True

    reached = None if await ask_all() else wiring.budget_reached()
    stopped = reached is not None
    problems = [f"stopped: {reached}"] if stopped else probe_problems(asked, stage, languages)
    failed = problems[0] if stopped else f"FAILED: {'; '.join(problems)}"
    verdict = failed if problems else "passed"
    lines = (*(_line(call, record) for call, record in asked), f"probe: {verdict}")
    result = ProbeResult(passed=not problems, calls=[call for call, _ in asked])
    return Probe(result, gateway.stats(since=start), lines, stopped=stopped)


async def probe_candidate(
    config: RunConfig,
    run: Run,
    version: int,
    stage: CandidateStage,
    langs: Mapping[str, str],
    *,
    repeat: int,
    pause_s: float = 0,
) -> Probe:
    """Probes the entry `stage` is pinned to (`run_probe`); `langs`: the expected sources' languages, which
    the command already checked on the version (`check_sources`), before any model call."""
    entry = candidate_key(config, stage)
    return await run_probe(
        config.eval_set, version, run.wiring, run.gateway, entry, stage, langs, repeat=repeat, pause_s=pause_s
    )


def _warn_tries_ended(gateway: ModelGateway, entry: str, lang: str, unasked: Sequence[str]) -> None:
    """Says why the forced tries in `lang` ended: the entry's cooldown ends after `PROBE_COOLDOWN_WAIT_MAX_S`,
    so the calls `unasked` are never asked and the verdict names them."""
    until = max((c.until for c in gateway.cooldowns() if c.entry == entry), default=None)
    log.warning(
        "probe_tries_ended",
        entry=entry,
        lang=lang,
        unasked=list(unasked),
        cooldown_until=None if until is None else until.isoformat(),
        wait_max_s=PROBE_COOLDOWN_WAIT_MAX_S,
    )


def _probe_call(lang: str, record: CallRecord) -> ProbeCall:
    return ProbeCall(
        call=record.call,
        lang=lang,
        answered=record.outcome in ANSWERED,
        valid=record.outcome == OK,
        tokens_out=record.tokens_out,
        seconds=round(record.seconds, SECONDS_DECIMALS),
    )


def probe_problems(
    asked: Sequence[tuple[ProbeCall, CallRecord]], stage: CandidateStage, languages: Collection[str]
) -> list[str]:
    """Why the probe failed; empty when it passed: every call of the stage answered valid at least once in
    each language, and at most `PROBE_FAILURE_MAX` of the entry's calls failed."""
    problems = [
        f"{kind} never answered valid in {lang}"
        for lang in languages
        for kind in STAGE_CALLS[stage]
        if kind not in _valid(asked, lang)
    ]
    failed = [(call, record) for call, record in asked if not call.valid]
    if len(failed) > PROBE_FAILURE_MAX * len(asked):
        named = "; ".join(f"{call.call} ({call.lang}): {record.outcome}" for call, record in failed)
        share = f"{len(failed)} of {len(asked)} calls failed (at most {PROBE_FAILURE_MAX:.0%})"
        problems.append(f"{share}: {named}")
    return problems


def _valid(asked: Sequence[tuple[ProbeCall, CallRecord]], lang: str) -> set[str]:
    """The calls that answered valid in `lang`, by their names."""
    return {call.call for call, _ in asked if call.lang == lang and call.valid}


async def _force_missing(kinds: Sequence[str], question: str, wiring: EvalWiring) -> None:
    """Asks the calls `kinds` on `question` as one chain of the graph's steps (`FORCED_STEPS`, in
    `STEP_ORDER`), in a new conversation, under `REQUEST_DEADLINE`. A chain a step ends early, or the deadline
    cuts, leaves its later calls unasked, and the verdict names them."""
    needed = {step for kind in kinds for step in FORCED_STEPS[kind]}
    steps = [step for step in STEP_ORDER if step in needed]
    deadline_at = asyncio.get_running_loop().time() + wiring.limits.request_deadline
    context = wiring.context(CollectingSink(), uuid4(), deadline_at)
    try:
        await _run_steps(question, steps, context)
    except TimeoutError:
        log.warning("probe_calls_cut", calls=list(kinds))


async def _answer_contract_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """The streamed answer's contract fallback on its own: the answer asked with the contract as output
    schema, named as the `answer` step names it."""
    ctx = runtime.context
    prompt = answer_prompt(state, ctx)
    answer = await ctx.call("answer", "answer", prompt, AnswerContract, call=ANSWER_CONTRACT_CALL)
    return {"answer": answer} if answer is not None else {"degraded": "models_unavailable"}


async def _run_steps(question: str, steps: Sequence[str], context: AgentContext) -> AgentState:
    """Runs the named steps (the graph's `NODES`, or `answer_contract`) in order on one question, in a new
    conversation, outside the graph and its edges, until one ends the run or goes search-only; returns the
    state. Under the context's deadline; it sends no `done`."""
    state: dict[str, Any] = {"question": question}
    runtime = AgentRuntime(context=context)
    async with asyncio.timeout_at(context.deadline_at):
        for name in steps:
            step = _answer_contract_step if name == "answer_contract" else NODES[name]
            state |= await step(cast(AgentState, state), runtime)
            if "outcome" in state or "degraded" in state:
                break
    return cast(AgentState, state)


def _line(call: ProbeCall, record: CallRecord) -> str:
    verdict = "valid" if call.valid else f"FAIL {record.outcome}"
    return f"  probe {call.call} {call.lang}: {verdict} tokens={call.tokens_out} {call.seconds:.2f}s"


async def _main(args: argparse.Namespace, started: Started) -> int:
    config = started.config
    try:
        # The probe measures the entry it pins, in the chain's order (F02-T15).
        async with open_run(
            started.settings, config, started.keys, args.version, PROBE_LAYERS, paid_first=False
        ) as run:
            repeat = args.repeat or default_repeat(args.entry)
            langs = await check_sources(config.eval_set, args.version, run.store, PROBE_DATASETS)
            probe = await probe_candidate(config, run, args.version, args.stage, langs, repeat=repeat)
    except (VersionRefusedError, MissingSourcesError, DomainError) as exc:
        log.error("probe_refused", reason=str(exc))
        return 1
    except ConfigError:
        raise  # reported by `finish`, as the eval command does
    except Exception as exc:
        log.error("probe_failed", error=type(exc).__name__)  # the type only, as the eval command
        return 1
    for line in probe.lines:
        print(line, file=sys.stderr)
    print(json.dumps({"probe": probe.result.model_dump(mode="json")}), flush=True)
    return 0 if probe.result.passed else 1


def parser() -> argparse.ArgumentParser:
    parsed = argparse.ArgumentParser(prog="rag_evals.probe", description=__doc__.splitlines()[0])
    parsed.add_argument("--version", type=int, required=True, metavar="N", help="corpus version (passages)")
    parsed.add_argument("--stage", choices=CANDIDATE_STAGES, required=True)
    parsed.add_argument("--entry", required=True, metavar="PROVIDER/MODEL", help="the entry to probe")
    parsed.add_argument(
        "--repeat",
        type=positive,
        metavar="N",
        help=f"times to ask the cases (default 1; {ROUTER_REPEAT} for {ROUTER_PROVIDER}/{ROUTER_MODEL})",
    )
    parsed.add_argument("--models", type=Path, help="models config (default: the API's)")
    return parsed


def main(argv: Sequence[str] | None = None) -> None:
    args = parser().parse_args(argv)
    started = start(
        PROG,
        args.models,
        (args.stage, args.entry),
        check=check_probe_cases,
        judge=False,  # the probe never calls the eval judge
        lookup=probe_entry,  # the entry may be paid: probed as paid, under the run's budget
    )
    finish(PROG, _main(args, started))


if __name__ == "__main__":
    main()
