"""The optional metrics a domain picks (LLD "6.12 Eval run", "Optional metrics"; F03-T07): the catalog of what
can be picked, and the domain's `evals/metrics.yaml` that picks them, each `reported` or gated by a target."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Final

import yaml

from rag_core.domain import DomainError

REPORTED: Final = "reported"
TARGET: Final = "target"


@dataclass(frozen=True)
class OptionalMetric:
    """One optional metric: whether its target is a ceiling (else a floor), and the bounds a target may take
    (`upper` None: unbounded)."""

    at_most: bool
    lower: float
    upper: float | None
    judged: bool = False  # the eval judge scores it with its own prompt (F03-T08): required when picked


OPTIONAL_METRICS: Mapping[str, OptionalMetric] = MappingProxyType(
    {
        "format_adherence": OptionalMetric(at_most=False, lower=0.0, upper=1.0),
        "tokens_per_answer": OptionalMetric(at_most=True, lower=0.0, upper=None),
        "cost_per_answer": OptionalMetric(at_most=True, lower=0.0, upper=None),
        "conciseness": OptionalMetric(at_most=False, lower=0.0, upper=1.0, judged=True),
        "helpfulness": OptionalMetric(at_most=False, lower=0.0, upper=1.0, judged=True),
        "harmlessness": OptionalMetric(at_most=False, lower=0.0, upper=1.0, judged=True),
    }
)


@dataclass(frozen=True)
class Pick:
    """A picked metric: `reported`, or gated by `target`."""

    target: float | None = None


@dataclass(frozen=True)
class OptionalPicks:
    """What a domain picked, by metric name, in the catalog's order."""

    picks: Mapping[str, Pick]

    def picked(self, name: str) -> bool:
        return name in self.picks

    def judged(self) -> tuple[str, ...]:
        """The picked metrics the eval judge scores, in the catalog's order."""
        return tuple(name for name in self.picks if OPTIONAL_METRICS[name].judged)

    def without_judged(self) -> "OptionalPicks":
        """The picks less the judged ones (a stage-candidate run makes none of their calls, F03-T08)."""
        kept = {name: pick for name, pick in self.picks.items() if not OPTIONAL_METRICS[name].judged}
        return OptionalPicks(MappingProxyType(kept))

    def gated(self) -> dict[str, float]:
        """The picked metrics with a target, by name."""
        return {name: pick.target for name, pick in self.picks.items() if pick.target is not None}


NO_PICKS = OptionalPicks(MappingProxyType({}))


def _pick(name: str, value: object) -> Pick:
    """One metric's pick; raises ValueError naming the metric."""
    spec = OPTIONAL_METRICS.get(name)
    if spec is None:
        raise ValueError(f"{name}: not an optional metric (one of {', '.join(OPTIONAL_METRICS)})")
    if value == REPORTED:
        return Pick()
    if not isinstance(value, dict) or set(value) != {TARGET}:
        raise ValueError(f"{name}: expected `{REPORTED}` or `{{{TARGET}: <number>}}`")
    target = value[TARGET]
    if isinstance(target, bool) or not isinstance(target, int | float):
        raise ValueError(f"{name}: the target is a number")
    try:  # an int too large for a float (YAML has no limit) raises OverflowError, not ValueError
        finite = math.isfinite(target)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError(f"{name}: the target is not a finite number")
    if target < spec.lower or (spec.upper is not None and target > spec.upper):
        bounds = f"{spec.lower:g} to {spec.upper:g}" if spec.upper is not None else f"at least {spec.lower:g}"
        raise ValueError(f"{name}: the target {target} is outside {bounds}")
    return Pick(float(target))


def parse_picks(text: str, where: str) -> OptionalPicks:
    """The domain's `metrics.yaml` (`where` names it): a mapping from optional metric name to `reported` or
    `{target: <number>}`; empty picks none. Raises `DomainError` naming the file and the problem."""
    try:
        raw = yaml.safe_load(text)
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: a number past int()'s digit limit
        raise DomainError(f"invalid metrics file {where}: {exc}") from exc
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise DomainError(f"invalid metrics file {where}: expected a mapping from metric name to its pick")
    picks: dict[str, Pick] = {}
    for name, value in raw.items():
        try:
            picks[str(name)] = _pick(str(name), value)
        except ValueError as exc:
            raise DomainError(f"invalid metrics file {where}: {exc}") from exc
    ordered = {name: picks[name] for name in OPTIONAL_METRICS if name in picks}
    return OptionalPicks(MappingProxyType(ordered))
