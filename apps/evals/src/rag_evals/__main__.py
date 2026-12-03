"""The eval command (LLD "6.12 Eval run").

    python -m rag_evals --version N [--dataset NAME ...] [--layer LAYER] [--models FILE] [--pause SECONDS]
    python -m rag_evals --version N --stage STAGE --candidate PROVIDER/MODEL --results FILE [--models FILE]
        [--pause SECONDS]

Runs the domain's eval set on corpus version N (a candidate too), prints the report and one JSON summary line,
stores a full run and links it to its candidate when it passes. Exits 0 on a passing run (or a partial run
that finished) and 1 on a failing run or any failure. A stage-candidate run (F02-T14) pins the stage to the
candidate alone, probes it, runs the stage's datasets and writes the results file; it stores nothing. The
contract is in apps/evals/AGENTS.md ("Commands").
"""

import argparse
import asyncio
import json
import math
import subprocess
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import structlog
import yaml
from pydantic import ValidationError
from rag_core.adapters.factory import ConfigError, provider_keys
from rag_core.domain import DomainError
from rag_core.evals.datasets import DATASETS
from rag_core.evals.runner import (
    LAYERS,
    Layer,
    MissingSourcesError,
    report_lines,
    run_eval,
    save,
)
from rag_core.evals.stage import (
    CANDIDATE_STAGES,
    STAGE_DATASETS,
    StageResults,
    calls_result,
    parse_candidate,
    stage_metrics,
    write_results,
)
from rag_core.telemetry import configure_logging

from rag_evals.probe import candidate_key, default_repeat, probe_cases, run_probe
from rag_evals.settings import EvalSettings
from rag_evals.wiring import (
    Run,
    RunConfig,
    VersionRefusedError,
    check_provider,
    open_run,
    read_config,
)

log = structlog.get_logger()

COMMIT_UNKNOWN = "unknown"  # the results file's commit when git can't tell
GIT_TIMEOUT_S = 10
STAGE_OPTIONS = ("stage", "candidate", "results")  # all three together, or none


async def _main(
    args: argparse.Namespace, settings: EvalSettings, config: RunConfig, keys: Mapping[str, str | None]
) -> int:
    layers: list[Layer] = [args.layer] if args.layer else list(LAYERS)
    try:
        async with open_run(settings, config, keys, args.version, layers) as run:
            if args.stage:
                return await _stage_run(args, config, run)
            report = await run_eval(
                config.eval_set,
                args.version,
                run.wiring,
                datasets=args.dataset,
                layers=layers,
                pause_s=args.pause,
            )
            run_id, linked = await save(
                report,
                run.store,
                model_config_version=config.model_config_version,
                judge_model=config.evals.judge.name,
                app_env=settings.app_env,
            )
    except (VersionRefusedError, MissingSourcesError) as exc:
        log.error("eval_refused", reason=str(exc))
        return 1
    except ConfigError:
        raise  # reported by main()
    except Exception as exc:
        # The type only: a LiteLLM or OpenAI error's text relays the provider's message, which can quote the
        # request (the prompt, a key fragment); a traceback would print it.
        log.error("eval_failed", error=type(exc).__name__)
        return 1
    for line in report_lines(report):
        print(line, file=sys.stderr)
    summary = {**report.summary(), "stored": run_id is not None, "run_id": run_id, "linked": linked}
    print(json.dumps({"summary": summary}), flush=True)
    finished = report.stopped is None and (report.passed or (report.partial and report.passed is None))
    return 0 if finished else 1


async def _stage_run(args: argparse.Namespace, config: RunConfig, run: Run) -> int:
    """The stage-candidate run (LLD "6.12 Eval run"): the probe, then, if it passed, the stage's datasets; the
    results file either way, unless the run's budget stopped it. Stores nothing."""
    entry = candidate_key(config, args.stage)
    probe = await run_probe(
        config.eval_set,
        args.version,
        run.wiring,
        run.gateway,
        entry,
        args.stage,
        repeat=default_repeat(args.candidate),
        pause_s=args.pause,
    )
    for line in probe.lines:
        print(line, file=sys.stderr)
    fixed = {
        "round": datetime.now(UTC).date().isoformat(),
        "stage": args.stage,
        "candidate": args.candidate,
        "commit": _commit(),
        "eval_set": config.eval_set.version,
        "corpus_version": args.version,
        "model_config_version": config.model_config_version,
        "probe": probe.result,
    }
    if not probe.result.passed:
        calls = calls_result(probe.stats.entry(entry))
        write_results(args.results, StageResults(**fixed, metrics=[], calls=calls, failed_to_measure=0))
        log.error("probe_failed", stage=args.stage, candidate=args.candidate)
        return 1
    if args.pause:
        await asyncio.sleep(args.pause)
    start = len(run.gateway.stats().calls)
    report = await run_eval(
        config.eval_set, args.version, run.wiring, datasets=STAGE_DATASETS[args.stage], pause_s=args.pause
    )
    for line in report_lines(report):
        print(line, file=sys.stderr)
    summary = {**report.summary(), "stored": False, "run_id": None, "linked": False}
    print(json.dumps({"summary": summary}), flush=True)
    if report.stopped is not None:  # the numbers of a cut run would read as the candidate's
        return 1
    results = StageResults(
        **fixed,
        metrics=stage_metrics(report.metrics, args.stage),
        calls=calls_result(run.gateway.stats().since(start).entry(entry)),
        failed_to_measure=len(report.metrics["failed_to_measure"]),
    )
    write_results(args.results, results)
    return 0


def _commit() -> str:
    """The checkout's short commit, for the results file."""
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=GIT_TIMEOUT_S
        )
    except (OSError, subprocess.SubprocessError):
        return COMMIT_UNKNOWN
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else COMMIT_UNKNOWN


def _seconds(text: str) -> float:
    """A pause in seconds: a number, at least 0."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number of seconds: {text!r}") from None
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError(f"a pause is at least 0 seconds: {text!r}")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rag_evals", description=__doc__.splitlines()[0])
    parser.add_argument(
        "--version", type=int, required=True, metavar="N", help="the corpus version to evaluate"
    )
    parser.add_argument(
        "--dataset", action="append", choices=DATASETS, help="only this dataset (repeatable); not stored"
    )
    parser.add_argument("--layer", choices=LAYERS, help="only this layer; not stored")
    parser.add_argument("--models", type=Path, help="models config (default: the API's)")
    parser.add_argument(
        "--pause",
        type=_seconds,
        default=0.0,
        metavar="SECONDS",
        help="sleep between cases, never after the last (default: 0)",
    )
    parser.add_argument(
        "--stage", choices=CANDIDATE_STAGES, help="stage-candidate run: the stage pinned to the candidate"
    )
    parser.add_argument("--candidate", metavar="PROVIDER/MODEL", help="stage-candidate run: the free entry")
    parser.add_argument("--results", type=Path, metavar="FILE", help="stage-candidate run: the results file")
    return parser


def _parse(argv: list[str] | None = None) -> argparse.Namespace:
    parser = _parser()
    args = parser.parse_args(argv)
    given = [name for name in STAGE_OPTIONS if getattr(args, name) is not None]
    if given and len(given) != len(STAGE_OPTIONS):
        parser.error("--stage, --candidate and --results go together")
    if given and (args.dataset or args.layer):
        parser.error("a stage-candidate run takes no --dataset or --layer: it runs the stage's datasets")
    return args


def main() -> None:
    args = _parse()
    try:
        settings = EvalSettings()  # type: ignore[call-arg]
        configure_logging(settings.app_env, settings.log_level)
        candidate = (args.stage, args.candidate) if args.stage else None
        config = read_config(settings, args.models, candidate)  # before any write or model call
        if candidate is not None:
            probe_cases(config.eval_set)
    except (ValidationError, DomainError, ValueError, yaml.YAMLError, OSError) as exc:
        print(f"rag-evals: refusing to start: {exc}", file=sys.stderr)
        sys.exit(1)
    try:
        # The keys and the eval judge's provider are checked before the database, the embedder or a model.
        keys = provider_keys(config.models, settings.provider_keys(), settings.app_env)
        check_provider(config.models, config.evals.judge.provider, keys, settings.app_env)
        if args.stage:
            check_provider(
                config.models, parse_candidate(args.candidate)[0], keys, settings.app_env, "the candidate"
            )
        sys.exit(asyncio.run(_main(args, settings, config, keys)))
    except ConfigError as exc:  # e.g. EMBEDDER=fake outside APP_ENV=local, a missing provider key
        print(f"rag-evals: refusing to run: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
