"""The eval judge's agreement check (LLD "6.12 Eval run", "Judge agreement").

    python -m rag_evals.agreement

Runs the eval config's judge over the domain's judge sample (`evals/judge_sample.yaml`, labeled by the
owner), one call per item through the eval judge's gateway as a run makes it, and reports the share of the
owner's labels it matches: overall, per judgment and per language. Exits 0 when every item was judged and the
overall agreement is at least `JUDGE_AGREEMENT_MIN`, and 1 otherwise. It writes nothing. The contract is in
apps/evals/AGENTS.md ("Commands").
"""

import argparse
import json
import sys
from collections.abc import Sequence

import structlog
from rag_core.adapters.factory import build_run_gateway
from rag_core.adapters.run_budget import RunBudget
from rag_core.domain import DomainError
from rag_core.evals.agreement import (
    AgreementResult,
    JudgeSample,
    Share,
    load_judge_sample,
    measure,
    sample_version,
)
from rag_core.evals.judge import EvalJudge
from rag_core.evals.runner import SPENT_DECIMALS

from rag_evals.wiring import RunConfig, Started, finish, refuse, start

log = structlog.get_logger()

PROG = "rag-evals-agreement"  # how its refusals start
VALUE_DECIMALS = 4  # an agreement on the output line


def _value(share: Share) -> float | None:
    return None if share.value is None else round(share.value, VALUE_DECIMALS)


def _shares(shares: dict[str, Share]) -> dict[str, dict[str, float | int | None]]:
    return {name: {"value": _value(share), "n": share.n} for name, share in shares.items()}


def _percent(share: Share) -> str:
    return "none" if share.value is None else f"{share.value:.1%}"


def report_lines(result: AgreementResult, languages: Sequence[str], minimum: float) -> list[str]:
    """One line per item (never its text), the agreement per judgment and per language with `n`, then the
    overall agreement and the verdict."""
    lines = []
    for item in result.items:
        outcome = f"FAIL {item.failed}" if item.failed else f"matched {item.matched}/{item.n}"
        lines.append(f"  {item.id} {item.lang} {item.judgment}: {outcome}")
    for name, share in [*result.by_judgment().items(), *result.by_language(languages).items()]:
        lines.append(f"  {name}: {_percent(share)} (n={share.n})")
    overall = result.overall
    lines.append(f"overall: {_percent(overall)} (n={overall.n})")
    if result.stopped is not None:
        lines.append(f"agreement: stopped: {result.stopped}")
    elif result.failed:
        lines.append(f"agreement: FAILED ({len(result.failed)} items failed: {', '.join(result.failed)})")
    elif overall.value is not None and overall.value >= minimum:
        lines.append("agreement: passed")
    else:
        lines.append(f"agreement: FAILED ({_percent(overall)} < {minimum:.0%})")
    return lines


def passed(result: AgreementResult, minimum: float) -> bool:
    """Every item judged, and the overall agreement at least `minimum`."""
    value = result.overall.value
    return result.stopped is None and not result.failed and value is not None and value >= minimum


def summary(result: AgreementResult, config: RunConfig, version: str, spent: float) -> dict[str, object]:
    minimum = config.evals.judge_agreement_min
    languages = tuple(config.domain.languages)
    return {
        "judge": config.evals.judge.name,
        "sample": version,
        "overall": _value(result.overall),
        "n": result.overall.n,
        "by_judgment": _shares(result.by_judgment()),
        "by_language": _shares(result.by_language(languages)),
        "min": minimum,
        "passed": passed(result, minimum),
        "spent_usd": round(spent, SPENT_DECIMALS),
        "failed": result.failed,
    }


async def _main(started: Started, sample: JudgeSample, version: str) -> int:
    config = started.config
    evals = config.evals
    budget = RunBudget(evals.run_budget_usd, "EVAL_RUN_BUDGET_USD")
    gateway = build_run_gateway(config.judge_models, started.keys, config.limits, budget)
    try:
        judge = EvalJudge(gateway, config.eval_set.judge_prompts, config.limits)
        result = await measure(judge, sample, stopped=lambda: budget.reached)
    finally:
        await gateway.close()
    for line in report_lines(result, tuple(config.domain.languages), evals.judge_agreement_min):
        print(line, file=sys.stderr)
    print(json.dumps({"agreement": summary(result, config, version, budget.spent)}), flush=True)
    return 0 if passed(result, evals.judge_agreement_min) else 1


def main(argv: Sequence[str] | None = None) -> None:
    argparse.ArgumentParser(prog="rag_evals.agreement", description=__doc__.splitlines()[0]).parse_args(argv)
    started = start(PROG, None, None)
    domain = started.settings.domain
    try:  # the sample's refusals, before any model call
        sample = load_judge_sample(domain, started.config.domain.languages)
        version = sample_version(domain)
    except DomainError as exc:
        refuse(PROG, "start", exc)
    finish(PROG, _main(started, sample, version))


if __name__ == "__main__":
    main()
