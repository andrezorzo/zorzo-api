"""The eval judge's agreement check (LLD "6.12 Eval run", "Judge agreement").

    python -m rag_evals.agreement

Runs the eval config's judge over the domain's judge sample (`evals/judge_sample.yaml`, labeled by the
owner), one call per item through the eval judge's gateway as a run makes it, and reports the share of the
owner's labels it matches: overall, per judgment and per language. Exits 0 when every item was judged and the
overall agreement, and each picked judged metric's (F03-T08), is at least `JUDGE_AGREEMENT_MIN`, and 1
otherwise. It writes nothing. The contract is in
apps/evals/AGENTS.md ("Commands").
"""

import argparse
import json
import sys
from collections.abc import Sequence

import structlog
from rag_core.adapters.run_budget import RunBudget
from rag_core.domain import DomainError
from rag_core.evals.agreement import AgreementResult, JudgeSample, Miss, Share, load_judge_sample, measure
from rag_core.evals.judge import EvalJudge

from rag_evals.wiring import (
    RunConfig,
    Started,
    build_judge_gateway,
    finish,
    refuse,
    run_budget,
    spent_usd,
    start,
)

log = structlog.get_logger()

PROG = "rag-evals-agreement"  # how its refusals start
VALUE_DECIMALS = 4  # an agreement on the output line
# What a missed label is called in an item's line; a judgment not here labels claims. Numbered from 1, in the
# sample's order, so `claim 2` is the item's second claim (the judge's payload counts from 0).
MISSED_KINDS = {"context_relevancy": "passage", "correctness": "verdict", "helpfulness": "verdict"}


def _shares(shares: dict[str, Share]) -> dict[str, dict[str, float | int | None]]:
    return {name: {"value": share.rounded(VALUE_DECIMALS), "n": share.n} for name, share in shares.items()}


def _missed(judgment: str, miss: Miss) -> str:
    """`missed claim 2 (judge true, label false)`: what the judge missed, never its text."""
    kind = MISSED_KINDS.get(judgment, "claim")
    what = kind if miss.index is None else f"{kind} {miss.index + 1}"
    return f"missed {what} (judge {_value(miss.judge)}, label {_value(miss.label)})"


def _value(value: bool | str | None) -> str:
    return str(value).lower()


def report_lines(result: AgreementResult, languages: Sequence[str], minimum: float) -> list[str]:
    """One line per item (never its text), the agreement per judgment and per language with `n`, then the
    overall agreement and the verdict."""
    lines = []
    for item in result.items:
        outcome = f"FAIL {item.failed}" if item.failed else f"matched {item.matched}/{item.n}"
        if item.missed:
            outcome = ", ".join(_missed(item.judgment, miss) for miss in item.missed)
        if item.skipped:
            outcome = "skipped, not picked"
        lines.append(f"  {item.id} {item.lang} {item.judgment}: {outcome}")
    for name, share in [*result.by_judgment().items(), *result.by_language(languages).items()]:
        lines.append(f"  {name}: {share.percent()} (n={share.n})")
    lines.append(f"overall: {result.overall.percent()} (n={result.overall.n})")
    why = _why_not_passed(result, minimum)
    lines.append("agreement: passed" if why is None else f"agreement: {why}")
    return lines


def _why_not_passed(result: AgreementResult, minimum: float) -> str | None:
    """Why the check didn't pass (the budget stopped it, an item failed, or the overall agreement is below
    `minimum`, or a picked judged metric's is); None when every item was judged and every agreement is at
    least `minimum`."""
    overall = result.overall
    if result.stopped is not None:
        return f"stopped: {result.stopped}"
    if result.failed:
        return f"FAILED ({len(result.failed)} items failed: {', '.join(result.failed)})"
    if overall.value is None or overall.value < minimum:
        return f"FAILED ({overall.percent()} < {minimum:.0%})"
    by_judgment = result.by_judgment()
    for judgment in result.judged:
        share = by_judgment[judgment]
        if share.value is None or share.value < minimum:
            return f"FAILED ({judgment} {share.percent()} < {minimum:.0%})"
    return None


def passed(result: AgreementResult, minimum: float) -> bool:
    return _why_not_passed(result, minimum) is None


def summary(result: AgreementResult, config: RunConfig, version: str, budget: RunBudget) -> dict[str, object]:
    minimum = config.evals.judge_agreement_min
    languages = tuple(config.domain.languages)
    return {
        "judge": config.evals.judge.name,
        "sample": version,
        "overall": result.overall.rounded(VALUE_DECIMALS),
        "n": result.overall.n,
        "by_judgment": _shares(result.by_judgment()),
        "by_language": _shares(result.by_language(languages)),
        "min": minimum,
        "passed": passed(result, minimum),
        "spent_usd": spent_usd(budget),
        "failed": result.failed,
        "providers": result.providers,
    }


async def _main(started: Started, sample: JudgeSample, version: str) -> int:
    config = started.config
    evals = config.evals
    budget = run_budget(config)  # a pre-release run's: `EVAL_RUN_BUDGET_USD`
    gateway = build_judge_gateway(config, started.keys, budget)
    try:
        judge = EvalJudge(gateway, config.eval_set.judge_prompts, config.limits)
        result = await measure(judge, sample, lambda: budget.reached, config.eval_set.metrics)
    finally:
        await gateway.close()
    for line in report_lines(result, tuple(config.domain.languages), evals.judge_agreement_min):
        print(line, file=sys.stderr)
    print(json.dumps({"agreement": summary(result, config, version, budget)}), flush=True)
    return 0 if passed(result, evals.judge_agreement_min) else 1


def main(argv: Sequence[str] | None = None) -> None:
    argparse.ArgumentParser(prog="rag_evals.agreement", description=__doc__.splitlines()[0]).parse_args(argv)
    started = start(PROG, None, None)
    try:  # the sample's refusals, before any model call
        sample, version = load_judge_sample(
            started.settings.domain, started.config.domain.languages, started.config.eval_set.metrics
        )
    except DomainError as exc:
        refuse(PROG, "start", exc)
    finish(PROG, _main(started, sample, version))


if __name__ == "__main__":
    main()
