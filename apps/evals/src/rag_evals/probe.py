"""The probe command (LLD "Configuration", production chains; F02-T14).

    python -m rag_evals.probe --version N --stage STAGE --entry PROVIDER/MODEL [--repeat N] [--models FILE]

Pins the stage to the entry alone and asks the probe's eval cases (`PROBE_CASES`: a golden and a multi-turn
case per language, so route, assess, answer and verify run) through the run wiring the eval command builds,
on corpus version N for the passages. Prints one line per call to the entry and a verdict: passed when every
call answered and was valid, in every language. Exits 0 when it passed, 1 otherwise. It stores nothing.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import structlog
import yaml
from pydantic import ValidationError
from rag_core.adapters.factory import ConfigError, provider_keys
from rag_core.domain import DomainError
from rag_core.evals.datasets import Case, Dataset, EvalSet
from rag_core.evals.runner import EvalWiring, Layer, MissingSourcesError, run_eval
from rag_core.evals.stage import (
    CANDIDATE_STAGES,
    CandidateStage,
    ProbeCall,
    ProbeResult,
    parse_candidate,
    probe_seconds,
)
from rag_core.models_config import entry_id
from rag_core.services.gateway import OK, STREAM_CALL, CallRecord, CallStats, ModelGateway
from rag_core.telemetry import configure_logging

from rag_evals.settings import EvalSettings
from rag_evals.wiring import RunConfig, VersionRefusedError, check_provider, open_run, read_config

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
PROBE_LAYERS: tuple[Layer, ...] = (
    "end_to_end",
)  # the agent's calls only: no retrieval-only pass, no eval judge
# A router that picks another free model per call is probed several times (LLD "Configuration").
ROUTER_PROVIDER, ROUTER_MODEL = "openrouter", "openrouter/free"
ROUTER_REPEAT = 3
# The calls' names in the probe's lines and the results file, by the gateway's call record name.
CALL_NAMES = {
    "RouteResult": "route",
    "AssessResult": "assess",
    "ReformulateResult": "reformulate",
    STREAM_CALL: "answer",
    "AnswerContract": "answer_contract",
    "Verdicts": "verify",
}
ANSWERED = frozenset({OK, "schema_miss"})  # the model wrote text, valid or not


@dataclass(frozen=True)
class Probe:
    result: ProbeResult
    stats: CallStats  # every call of the probe, the other stages' too
    lines: tuple[str, ...]  # for a person: one per call to the entry, then the verdict


def default_repeat(candidate: str) -> int:
    return ROUTER_REPEAT if parse_candidate(candidate) == (ROUTER_PROVIDER, ROUTER_MODEL) else 1


def candidate_key(config: RunConfig, stage: CandidateStage) -> str:
    """The candidate's entry id: the pinned stage holds it alone."""
    return entry_id(stage, config.models.stage(stage).chain[0])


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
    *,
    repeat: int = 1,
    pause_s: float = 0,
) -> Probe:
    """Asks the probe's cases `repeat` times, one at a time (`pause_s` between them), and judges the calls to
    `entry` (an entry id). The gateway must record its calls (`build_run_gateway`)."""
    selected = probe_cases(eval_set)
    start = len(gateway.stats().calls)
    asked: list[tuple[str, CallRecord]] = []
    for n in range(repeat * len(selected)):
        name, case = selected[n % len(selected)]
        if n and pause_s:
            await asyncio.sleep(pause_s)
        before = len(gateway.stats().calls)
        single = eval_set.model_copy(update={"datasets": {name: Dataset(name=name, cases=(case,))}})
        await run_eval(single, version, wiring, layers=PROBE_LAYERS)
        asked += [(case.lang, c) for c in gateway.stats().since(before).calls if c.entry == entry]
    calls = [
        ProbeCall(
            call=CALL_NAMES.get(c.call, c.call),
            lang=lang,
            answered=c.outcome in ANSWERED,
            valid=c.outcome == OK,
            tokens_out=c.tokens_out,
            seconds=probe_seconds(c.seconds),
        )
        for lang, c in asked
    ]
    pairs = list(zip(calls, (record for _, record in asked), strict=True))
    problems = [f"{call.call} ({call.lang}): {record.outcome}" for call, record in pairs if not call.valid]
    called = {call.lang for call in calls}
    languages = dict.fromkeys(case.lang for _, case in selected)
    problems += [f"no call to the entry in {lang}" for lang in languages if lang not in called]
    lines = [_line(call, record) for call, record in pairs]
    lines.append("probe: passed" if not problems else f"probe: FAILED: {'; '.join(problems)}")
    result = ProbeResult(passed=not problems, calls=calls)
    return Probe(result, gateway.stats().since(start), tuple(lines))


def _line(call: ProbeCall, record: CallRecord) -> str:
    verdict = "valid" if call.valid else f"FAIL {record.outcome}"
    return f"  probe {call.call} {call.lang}: {verdict} tokens={call.tokens_out} {call.seconds:.2f}s"


def positive(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a whole number: {text!r}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"at least 1: {text!r}")
    return value


async def _main(
    args: argparse.Namespace, settings: EvalSettings, config: RunConfig, keys: Mapping[str, str | None]
) -> int:
    try:
        async with open_run(settings, config, keys, args.version, PROBE_LAYERS) as run:
            probe = await run_probe(
                config.eval_set,
                args.version,
                run.wiring,
                run.gateway,
                candidate_key(config, args.stage),
                repeat=args.repeat or default_repeat(args.entry),
            )
    except (VersionRefusedError, MissingSourcesError) as exc:
        log.error("probe_refused", reason=str(exc))
        return 1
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
    try:
        settings = EvalSettings()  # type: ignore[call-arg]
        configure_logging(settings.app_env, settings.log_level)
        config = read_config(settings, args.models, (args.stage, args.entry))
        probe_cases(config.eval_set)  # before any setup
    except (ValidationError, DomainError, ValueError, yaml.YAMLError, OSError) as exc:
        print(f"rag-evals probe: refusing to start: {exc}", file=sys.stderr)
        sys.exit(1)
    try:
        keys = provider_keys(config.models, settings.provider_keys(), settings.app_env)
        check_provider(config.models, parse_candidate(args.entry)[0], keys, settings.app_env, "the entry")
        sys.exit(asyncio.run(_main(args, settings, config, keys)))
    except ConfigError as exc:
        print(f"rag-evals probe: refusing to run: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
