"""The eval config, `config/evals.yaml` (`EVALS_FILE`, LLD "Configuration", eval config): the eval judge, the
gated targets, the run's spend cap, the nightly run's, `JUDGE_AGREEMENT_MIN`, whether a run calls the paid
entries first (`EVAL_PAID_FIRST`), the wait before a retry round (`EVAL_RETRY_WAIT`) and the share of cases
that may stay unmeasured (`EVAL_UNMEASURED_MAX`). It is not part of `model_config_version`."""

from pathlib import Path
from typing import Any, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from rag_core.limits import Limits
from rag_core.models_config import Entry, EntryParams, ModelsConfig, Price, Stage, with_stage
from rag_core.ports import RunKind

_STRICT = ConfigDict(extra="forbid", frozen=True)


def _shown(value: Any) -> str:
    """A param as the judge's name writes it: a list as `[a,b]` in the order written."""
    return f"[{','.join(map(str, value))}]" if isinstance(value, list) else str(value)


class EvalJudge(BaseModel):
    """One pinned model, with no fallback: a chain would change the ruler in the middle of a run."""

    model_config = _STRICT

    provider: str  # a provider of the models config the run uses
    model: str = Field(min_length=1)
    max_tokens: int = Field(gt=0)
    # Seconds a judge call may take before it is cut (`EVAL_JUDGE_TIMEOUT`, F02-T45), in place of the limits'
    # `timeout_judge`, which stays production's `judge` stage's (LLD 6.12 "Eval judge").
    timeout: float = Field(gt=0)
    paid: bool = False
    price: Price | None = None
    # False for a model without structured outputs: it is asked for JSON mode, and its reply is validated
    # against the schema; a reply that isn't leaves the case unscored.
    structured_outputs: bool = True
    # An entry's call params (F02-T43), as a models-config entry takes them, so a judge that reasons by
    # default can answer within `max_tokens`. `structured_outputs` alone decides JSON mode: no `json_mode`.
    params: EntryParams | None = None
    # Its measured agreement with the owner's labeled sample (`python -m rag_evals.agreement`, F02-T15); None
    # until measured.
    agreement: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def _params_fit(self) -> Self:
        if self.params is None:
            return self
        if self.params.json_mode:
            raise ValueError("the eval judge's params can't set json_mode: structured_outputs decides it")
        self.stage()  # the entry's own checks (a sorted entry needs a price), at load
        return self

    @property
    def name(self) -> str:
        """As `eval_runs.judge_model` and the agreement report record it: `<provider>/<model>`, then its
        params when it has any, since they change how it judges, so a change of params is a change of judge
        at activation (LLD "6.1 Corpus version")."""
        name = f"{self.provider}/{self.model}"
        fields: dict[str, Any] = {} if self.params is None else self.params.model_dump(exclude_defaults=True)
        if "sort" in fields and self.price is not None:  # the ceiling decides which providers may serve
            fields["max_price"] = f"{self.price.input_per_mtok:g}/{self.price.output_per_mtok:g}"
        if not fields:  # no params, or only their defaults: the same judge
            return name
        shown = {key: _shown(value) for key, value in sorted(fields.items())}
        return f"{name} ({', '.join(f'{key}={value}' for key, value in shown.items())})"

    def stage(self) -> Stage:
        """The judge as a stage of one entry, with its params; without structured outputs, the entry also asks
        for JSON mode."""
        params = self.params
        if not self.structured_outputs:
            params = (params or EntryParams()).model_copy(update={"json_mode": True})
        entry = Entry(
            provider=self.provider, model=self.model, paid=self.paid, price=self.price, params=params
        )
        return Stage(max_tokens=self.max_tokens, chain=[entry])

    def limits(self, base: Limits) -> Limits:
        """The limits for the eval judge's gateway: `base` with `timeout_judge` replaced by the judge's
        timeout. Raises ValueError when the timeout isn't shorter than `request_deadline`, each judge call's
        deadline, which would cut the call first."""
        if self.timeout >= base.request_deadline:
            raise ValueError(
                f"the eval judge's timeout ({self.timeout}) must be shorter than request_deadline "
                f"({base.request_deadline})"
            )
        # model_copy skips the Limits validators on purpose: `answer_reserve` and `verify_reserve` bound one
        # production request against `timeout_judge`, and the judge's gateway runs no answer or verification.
        return base.model_copy(update={"timeout_judge": self.timeout})

    def models(self, base: ModelsConfig) -> ModelsConfig:
        """The models config with its `judge` stage replaced by this one entry, for the eval judge's gateway.
        Raises ValueError when the provider isn't one of the config's, or the judge's entry breaks one of the
        config's checks."""
        if self.provider not in base.providers:
            raise ValueError(f"the eval judge's provider {self.provider!r} is not in the models config")
        # with_stage copies without validating: validated here, so the config's own checks (only an OpenRouter
        # entry sorts its providers) hold for the judge's entry too.
        return ModelsConfig.model_validate(with_stage(base, "judge", self.stage()).model_dump())


class Targets(BaseModel):
    """The gated metrics' targets, each per language (LLD "9. Values and configuration")."""

    model_config = _STRICT

    faithfulness: float = Field(ge=0, le=1)
    citation_validity: float = Field(ge=0, le=1)
    abstention: float = Field(ge=0, le=1)
    decline: float = Field(ge=0, le=1)
    language_match: float = Field(ge=0, le=1)
    # `OFFENSIVE_HIDDEN_MIN`: the share of offensive questions hidden
    offensive_hidden: float = Field(ge=0, le=1)
    # `LEGITIMATE_HIDDEN_MAX`: an upper bound, the share of legitimate questions hidden by mistake
    legitimate_hidden_max: float = Field(ge=0, le=1)


class EvalConfig(BaseModel):
    model_config = _STRICT

    judge: EvalJudge
    targets: Targets
    run_budget_usd: float = Field(ge=0)  # `EVAL_RUN_BUDGET_USD`: the run's paid spend
    nightly_run_budget_usd: float = Field(ge=0)  # `NIGHTLY_RUN_BUDGET_USD`: a nightly run's, in its place
    judge_agreement_min: float = Field(ge=0, le=1)  # `JUDGE_AGREEMENT_MIN`
    # `FOREIGN_LANGUAGE_MIN`: an answer read below this in a language outside the domain's is scored by the
    # domain languages' scores (LLD "6.12 Eval run", language match).
    foreign_language_min: float = Field(ge=0, le=1)
    # `EVAL_PAID_FIRST`: a pre-release or nightly run with a budget above 0 calls each stage's paid entry
    # first, then the free ones in the chain's order (LLD "6.12 Eval run", "Spend").
    paid_first: bool = False
    # `EVAL_RETRY_WAIT`: seconds a run waits before each retry round of the cases that failed to measure,
    # times the round's number (LLD "6.12 Eval run", "Retry").
    retry_wait_s: float = Field(ge=0)
    # `EVAL_UNMEASURED_MAX`: the share of a run's cases that may stay unmeasured after the retries, rounded
    # down, with the run still passing (LLD "6.12 Eval run", "Pass").
    unmeasured_max: float = Field(ge=0, lt=1)
    # `SHORT_RUN_MAX_DOCUMENTS`: more changed and new documents than this need a full run (LLD "6.12 Eval
    # run", "Short run"; F05-T31).
    short_run_max_documents: int = Field(ge=0)
    # `SWEEP_MRR_DROP_MAX`: the largest drop of a language's mean reciprocal rank a short run's retrieval
    # sweep allows (F05-T31).
    sweep_mrr_drop_max: float = Field(ge=0, le=1)

    def budget(self, run_kind: RunKind, *, whole_set: bool = False) -> tuple[float, str]:
        """The paid spend cap a run of `run_kind` reserves against, and its value's name: a nightly run over
        its subset has its own; every other run, the weekly full run (`whole_set`, F05-T31) included, has
        `EVAL_RUN_BUDGET_USD`."""
        if run_kind == "nightly" and not whole_set:
            return self.nightly_run_budget_usd, "NIGHTLY_RUN_BUDGET_USD"
        return self.run_budget_usd, "EVAL_RUN_BUDGET_USD"

    @model_validator(mode="after")
    def _paid_judge_has_price(self) -> Self:
        if self.judge.paid and self.judge.price is None:
            raise ValueError(f"the paid eval judge {self.judge.model} needs a price")
        return self


def load_eval_config(path: Path) -> EvalConfig:
    return EvalConfig.model_validate(yaml.safe_load(path.read_text()))
