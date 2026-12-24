"""The eval command (LLD "6.12 Eval run").

    python -m rag_evals --version N [--dataset NAME ...] [--layer LAYER] [--models FILE] [--pause SECONDS]
    python -m rag_evals --version N --stage STAGE --candidate PROVIDER/MODEL --results FILE [--models FILE]
        [--pause SECONDS]
    python -m rag_evals --version N --case DATASET/ID [--case ...] [--repeat R] [--layer LAYER]
        [--models FILE] [--pause SECONDS]
    python -m rag_evals --version N --full [--models FILE] [--pause SECONDS]
    python -m rag_evals --nightly [--full] [--pause SECONDS]

Runs the domain's eval set on corpus version N (a candidate too), prints the report and one JSON summary line,
stores the run and links it to its candidate when it passes. The run is sized to the change (F05-T31): a short
run of the cases the change can move, with a retrieval sweep, when nothing needs the full run; otherwise, or
with `--full`, the full run. Exits 0 on a passing run (or a partial run
that finished) and 1 on a failing run or any failure. A stage-candidate run (F02-T14) pins the stage to the
candidate alone, probes it, runs the stage's datasets and writes the results file; it stores nothing.
`--nightly` runs the domain's nightly subset on the active version with the API's models file, stores it as a
`nightly` run, links nothing and opens or closes the `eval_regression` alert (F03-T05); with `--full`, the
weekly full run over the whole eval set, against the pre-release budget, with its own `eval_regression_full`
alert (F05-T31). A targeted run
(`--case`, F02-T47) runs only the named cases, each `--repeat` times, reports each one's language match and
outcomes and stores nothing. The contract is in apps/evals/AGENTS.md ("Commands").
"""

import argparse
import asyncio
import json
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import structlog
from rag_core.adapters.alerts import PostgresAlertStore, build_alerter
from rag_core.adapters.factory import ConfigError
from rag_core.adapters.pgvector_store import PgCorpusStore
from rag_core.domain import DomainError
from rag_core.evals.datasets import DATASETS, NightlySubset, named_cases
from rag_core.evals.nightly import EVAL_REGRESSION, EVAL_REGRESSION_FULL, nightly_alert
from rag_core.evals.runner import (
    EVAL_RETRY_ROUNDS,
    LAYERS,
    Layer,
    MissingSourcesError,
    RunReport,
    ToolExpectationError,
    apply_sweep,
    check_sources,
    report_lines,
    run_eval,
    save,
)
from rag_core.evals.scope import SHORT, Scope, choose_scope, forced_full, read_baseline
from rag_core.evals.stage import (
    CANDIDATE_STAGES,
    STAGE_DATASETS,
    StageResults,
    calls_result,
    check_writable,
    stage_metrics,
    write_results,
)
from rag_core.evals.sweep import sweep
from rag_core.ports import AlertKind, RunKind
from rag_core.services.alerts import Alerts
from rag_core.services.gateway import EntryStats

from rag_evals.probe import (
    Probe,
    candidate_key,
    check_probe_cases,
    checked_datasets,
    default_repeat,
    run_probe,
)
from rag_evals.wiring import (
    Run,
    RunConfig,
    Started,
    VersionRefusedError,
    finish,
    open_run,
    pause_seconds,
    positive,
    refuse,
    spent_usd,
    stage_wiring,
    start,
)

log = structlog.get_logger()

PROG = "rag-evals"  # how its refusals start
COMMIT_UNKNOWN = "unknown"  # the results file's commit when git can't tell
GIT_TIMEOUT_S = 10
STAGE_OPTIONS = ("stage", "candidate", "results")  # all three together, or none
NIGHTLY = "--nightly"
FULL = "--full"
# What a nightly run decides itself (the active version, the API's models file, every dataset and layer, its
# subset's cases once each, no stage candidate), so none of them is accepted with it.
NOT_WITH_NIGHTLY = ("version", "models", "dataset", "layer", "case", "repeat", *STAGE_OPTIONS)
# What a full run can't be: a partial run (some datasets, a layer, named cases) or a stage-candidate run.
NOT_WITH_FULL = ("dataset", "layer", "case", "repeat", *STAGE_OPTIONS)
CASE_SEPARATOR = "/"  # a targeted run's case: `<dataset>/<id>`, split at the first one


@dataclass(frozen=True)
class RunOptions:
    """What the command passes `run_eval` besides the run's own eval set, version and wiring."""

    datasets: list[str] | None
    layers: list[Layer]
    pause_s: float
    subset: NightlySubset | None
    run_kind: RunKind
    named: NightlySubset | None  # a targeted run's cases (`--case`)
    repeat: int  # each named case's runs (`--repeat`)


def _layers(args: argparse.Namespace) -> list[Layer]:
    return [args.layer] if args.layer else list(LAYERS)


def _run_options(
    args: argparse.Namespace,
    config: RunConfig,
    named: NightlySubset | None = None,
    scope: Scope | None = None,
) -> RunOptions:
    """`run_eval`'s keyword arguments for the command's options and config, a targeted run's cases and a
    sized run's scope (a short run asks its own cases)."""
    short = scope is not None and scope.kind == SHORT
    return RunOptions(
        datasets=args.dataset,
        layers=_layers(args),
        pause_s=args.pause,
        subset=scope.cases if scope is not None and scope.cases is not None else config.nightly,
        run_kind=SHORT if short else config.run_kind,
        named=named,
        repeat=args.repeat or 1,  # `--repeat` is None unless given with `--case`
    )


async def _main(args: argparse.Namespace, started: Started, named: NightlySubset | None = None) -> int:
    settings, config = started.settings, started.config
    layers = _layers(args)
    try:
        async with open_run(
            settings, config, started.keys, args.version, layers, paid_first=_paid_first(args, config)
        ) as run:
            if args.stage:
                return await _stage_run(args, config, run)
            scope, active = await _scope(args, config, run) if _sized(args) else (None, None)
            options = _run_options(args, config, named, scope)
            report = await run_eval(
                config.eval_set,
                run.version,
                run.wiring,
                **vars(options),  # exactly what `_run_options` built
            )
            report.scope = scope
            if options.run_kind == SHORT and active is not None and report.stopped is None:
                await _sweep(config, run, report, active)
            run_id, linked = await save(
                report,
                run.store,
                model_config_version=config.model_config_version,
                judge_model=config.evals.judge.name,
                app_env=settings.app_env,
                fingerprints=config.fingerprints,
            )
            _emit(report, run, run_id, linked)  # before the alert step: a failure there keeps the report
            if config.run_kind == "nightly":
                await _nightly_alert(started, run, report, run_id)
    except (VersionRefusedError, MissingSourcesError, ToolExpectationError, DomainError) as exc:
        log.error("eval_refused", reason=str(exc))
        return 1
    except ConfigError:
        raise  # reported by `finish`
    except Exception as exc:
        # The type only: a LiteLLM or OpenAI error's text relays the provider's message, which can quote the
        # request (the prompt, a key fragment); a traceback would print it.
        log.error("eval_failed", error=type(exc).__name__)
        return 1
    finished = report.stopped is None and (report.passed or (report.partial and report.passed is None))
    return 0 if finished else 1


def _sized(args: argparse.Namespace) -> bool:
    """Whether the run is a pre-release run sized to the change (LLD "6.12 Eval run", "Short run"):
    `--version` with no partial or stage-candidate option, not `--nightly`."""
    return not args.nightly and not any(getattr(args, name) for name in NOT_WITH_FULL)


async def _scope(args: argparse.Namespace, config: RunConfig, run: Run) -> tuple[Scope, int | None]:
    """The sized run's scope, before any model call, and the active version a short run's sweep compares with:
    the full run with `--full`; otherwise the scope rule over the candidate, the active version and its linked
    run."""
    if args.full:
        return forced_full(config.eval_set), None
    corpus = PgCorpusStore(run.db, config.domain.languages)
    baseline = await read_baseline(corpus)
    tag = await corpus.embed_model_tag(run.version)
    # `open_run` checked the version; `start` read the base set and the fingerprints.
    assert tag is not None and config.base_set is not None and config.fingerprints is not None
    scope = choose_scope(
        await corpus.document_hashes(run.version),
        tag,
        baseline,
        config.eval_set,
        config.base_set,
        config.fingerprints,
        model_config_version=config.model_config_version,
        judge_model=config.evals.judge.name,
        max_documents=config.evals.short_run_max_documents,
    )
    return scope, None if baseline is None else baseline.version


async def _sweep(config: RunConfig, run: Run, report: RunReport, active: int) -> None:
    """A short run's retrieval sweep, after its cases (LLD "6.12 Eval run", "Short run"): its result and
    verdict go into the report; a paid rerank call its budget refused stops the run, which then stores
    nothing."""
    langs = tuple(config.domain.languages)
    result = await sweep(
        config.eval_set, active, run.version, run.wiring, langs, retry_rounds=EVAL_RETRY_ROUNDS
    )
    reached = run.wiring.budget_reached()
    if reached is not None:
        report.stopped = reached
        return
    apply_sweep(report, result, config.evals.sweep_mrr_drop_max)


def _paid_first(args: argparse.Namespace, config: RunConfig) -> bool:
    """Whether the run calls each stage's paid entry first (LLD "6.12 Eval run", "Spend"): a pre-release,
    partial or nightly run with `EVAL_PAID_FIRST` and a budget above 0. A budget of 0 keeps the chain's order,
    so it never spends; a stage-candidate run keeps it in its fixed stages."""
    if not config.evals.paid_first or args.stage:
        return False
    cap, _ = config.budget()
    return cap > 0


async def _nightly_alert(started: Started, run: Run, report: RunReport, run_id: int | None) -> None:
    """Opens or closes `eval_regression`, or the weekly full run's `eval_regression_full`, over `alert_states`
    (LLD "6.10 Alerts"): Telegram in production (both values were checked at start-up), a log line locally.
    The message names the short run the active version went live on, when it did."""
    alerter = build_alerter(started.settings)
    config = started.config
    try:
        alerts = Alerts(PostgresAlertStore(run.db), alerter, config.limits)
        short_run = await _live_short_run(run, config)
        kind: AlertKind = EVAL_REGRESSION_FULL if config.weekly else EVAL_REGRESSION
        await nightly_alert(report, run_id, alerts, kind=kind, short_run=short_run)  # never raises
    finally:
        await alerter.close()


async def _live_short_run(run: Run, config: RunConfig) -> int | None:
    """The short run the active version went live on, for the alert's message; None when it went live on a
    full run, or when it can't be read: naming it never stops the alert."""
    try:
        linked = await PgCorpusStore(run.db, config.domain.languages).active_linked_run()
    except Exception as exc:
        log.warning("short_run_unread", error=type(exc).__name__)  # its type only, as `eval_failed`
        return None
    return linked.id if linked is not None and linked.run_kind == SHORT else None


def _emit(report: RunReport, run: Run, run_id: int | None = None, linked: bool = False) -> None:
    """The report on stderr, then the summary line on stdout, with the order the run's gateway used and the
    run's settled paid spend, agent and eval judge."""
    for line in report_lines(report):
        print(line, file=sys.stderr)
    summary = {
        **report.summary(),
        "paid_first": run.gateway.paid_first,
        "spent_usd": spent_usd(run.budget),
        "stored": run_id is not None,
        "run_id": run_id,
        "linked": linked,
    }
    print(json.dumps({"summary": summary}), flush=True)


async def _stage_run(args: argparse.Namespace, config: RunConfig, run: Run) -> int:
    """The stage-candidate run (LLD "6.12 Eval run"): the probe, then, if it passed, the stage's datasets; the
    results file either way, unless the run's budget stopped it. Stores nothing."""
    entry = candidate_key(config, args.stage)
    datasets = STAGE_DATASETS[args.stage]
    wiring = stage_wiring(config, run)
    # The probe's cases' sources and the stage's datasets', before any model call, once for both runs.
    langs = await check_sources(config.eval_set, args.version, run.store, checked_datasets(args.stage))
    probe = await run_probe(
        config.eval_set,
        args.version,
        wiring,
        run.gateway,
        entry,
        args.stage,
        langs,
        repeat=default_repeat(args.candidate),
        pause_s=args.pause,
    )
    for line in probe.lines:
        print(line, file=sys.stderr)
    reached = wiring.budget_reached()
    if probe.stopped and reached is not None:  # a probe cut by the budget measured nothing of the candidate's
        log.error("eval_stopped", reason=reached)
        stopped = RunReport(
            config.eval_set.version,
            args.version,
            partial=True,
            picks=wiring.picks,
            stopped=reached,
        )
        _emit(stopped, run)
        return 1
    if not probe.result.passed:
        write_results(args.results, _results(args, config, probe, probe.stats.entry(entry)))
        log.error("probe_failed", stage=args.stage, candidate=args.candidate)
        return 1
    if args.pause:
        await asyncio.sleep(args.pause)
    start = run.gateway.call_count()
    report = await run_eval(
        config.eval_set, args.version, wiring, datasets=datasets, pause_s=args.pause, langs=langs
    )
    _emit(report, run)
    if report.stopped is not None:  # the numbers of a cut run would read as the candidate's
        return 1
    stats = run.gateway.stats(since=start).entry(entry)
    write_results(args.results, _results(args, config, probe, stats, report))
    return 0


def _results(
    args: argparse.Namespace,
    config: RunConfig,
    probe: Probe,
    stats: EntryStats,
    report: RunReport | None = None,
) -> StageResults:
    """The results file of the run: with no `report` (a failed probe), no metrics, and the probe's calls."""
    return StageResults(
        round=datetime.now(UTC).date().isoformat(),
        stage=args.stage,
        candidate=args.candidate,
        commit=_commit(),
        eval_set=config.eval_set.version,
        corpus_version=args.version,
        model_config_version=config.model_config_version,
        probe=probe.result,
        metrics=[] if report is None else stage_metrics(report.metrics, args.stage),
        calls=calls_result(stats),
        failed_to_measure=0 if report is None else len(report.metrics["failed_to_measure"]),
    )


def _commit() -> str:
    """The checkout's short commit, for the results file."""
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=GIT_TIMEOUT_S
        )
    except (OSError, subprocess.SubprocessError):
        return COMMIT_UNKNOWN
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else COMMIT_UNKNOWN


def case_ref(text: str) -> tuple[str, str]:
    """A targeted run's `--case`, `<dataset>/<id>` split at the first `/`, the dataset one of `DATASETS` and
    the id not empty (an argparse type)."""
    dataset, slash, case_id = text.partition(CASE_SEPARATOR)
    if not slash or not case_id:
        raise argparse.ArgumentTypeError(f"not <dataset>/<id>: {text!r}")
    if dataset not in DATASETS:
        raise argparse.ArgumentTypeError(f"unknown dataset {dataset!r} (one of {', '.join(DATASETS)})")
    return dataset, case_id


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rag_evals", description=__doc__.splitlines()[0])
    parser.add_argument("--version", type=int, metavar="N", help="the corpus version to evaluate")
    parser.add_argument(
        NIGHTLY,
        action="store_true",
        help="the domain's nightly subset on the active version with the API's models file, stored as a"
        " nightly run",
    )
    parser.add_argument(
        FULL,
        action="store_true",
        help="the full run, whatever the change (with --nightly: the weekly full run, the whole eval set)",
    )
    parser.add_argument(
        "--dataset", action="append", choices=DATASETS, help="only this dataset (repeatable); not stored"
    )
    parser.add_argument("--layer", choices=LAYERS, help="only this layer; not stored")
    parser.add_argument(
        "--case",
        action="append",
        type=case_ref,
        metavar="DATASET/ID",
        help="targeted run: only this case (repeatable); not stored",
    )
    parser.add_argument(
        "--repeat", type=positive, metavar="R", help="targeted run: each case's runs, in a row (default: 1)"
    )
    parser.add_argument("--models", type=Path, help="models config (default: the API's)")
    parser.add_argument(
        "--pause",
        type=pause_seconds,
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


def _parse(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.nightly:
        for name in NOT_WITH_NIGHTLY:
            if getattr(args, name) is not None:
                parser.error(f"argument --{name}: not allowed with argument {NIGHTLY}")
        return args
    if args.version is None:
        parser.error(f"the following arguments are required: --version (or {NIGHTLY})")
    if args.full:
        for name in NOT_WITH_FULL:
            if getattr(args, name) is not None:
                parser.error(f"argument --{name}: not allowed with argument {FULL}")
    given = [name for name in STAGE_OPTIONS if getattr(args, name) is not None]
    if given and len(given) != len(STAGE_OPTIONS):
        parser.error("--stage, --candidate and --results go together")
    if given and (args.dataset or args.layer):
        parser.error("a stage-candidate run takes no --dataset or --layer: it runs the stage's datasets")
    if args.case and args.dataset:
        parser.error("argument --dataset: not allowed with argument --case: each case names its own")
    if args.case and given:
        parser.error("a stage-candidate run takes no --case: it runs the stage's datasets")
    if args.repeat is not None and not args.case:
        parser.error("argument --repeat: only with argument --case")
    return args


def main() -> None:
    args = _parse()
    candidate = (args.stage, args.candidate) if args.stage else None
    started = start(
        PROG,
        args.models,
        candidate,
        check=check_probe_cases if candidate else None,
        nightly=args.nightly,
        weekly=args.nightly and args.full,
        sized=_sized(args),
    )
    if args.results is not None:  # a stage-candidate run: before the database or any model call
        try:
            check_writable(args.results)
        except OSError as exc:
            refuse(PROG, "start", f"results file {args.results}: {exc.strerror or exc}")
    named: NightlySubset | None = None
    if args.case:  # a targeted run: its cases are the eval set's, before the database or any model call
        try:
            named = named_cases(started.config.eval_set, args.case)
        except ValueError as exc:
            refuse(PROG, "start", exc)
    finish(PROG, _main(args, started, named))


if __name__ == "__main__":
    main()
