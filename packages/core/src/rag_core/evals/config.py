"""The eval config, `config/evals.yaml` (`EVALS_FILE`, LLD "Configuration", eval config): the eval judge, the
gated targets, the run's spend cap, the nightly run's and `JUDGE_AGREEMENT_MIN`. It is not part of
`model_config_version`."""

from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from rag_core.models_config import Entry, ModelsConfig, Price, Stage, entry_id
from rag_core.ports import RunKind

_STRICT = ConfigDict(extra="forbid", frozen=True)


class EvalJudge(BaseModel):
    """One pinned model, with no fallback: a chain would change the ruler in the middle of a run."""

    model_config = _STRICT

    provider: str  # a provider of the models config the run uses
    model: str = Field(min_length=1)
    max_tokens: int = Field(gt=0)
    paid: bool = False
    price: Price | None = None
    # False for a model without structured outputs: it is asked for JSON mode, and its reply is validated
    # against the schema; a reply that isn't leaves the case unscored.
    structured_outputs: bool = True
    # Its measured agreement with the owner's labeled sample; None until measured (a later task).
    agreement: float | None = Field(default=None, ge=0, le=1)

    @property
    def name(self) -> str:
        """As `eval_runs.judge_model` records it."""
        return f"{self.provider}/{self.model}"

    def json_object_entries(self) -> list[str]:
        """The judge's entry id when it is to be asked for JSON mode (`LiteLLMModels`)."""
        entry = self.stage().chain[0]
        return [] if self.structured_outputs else [entry_id("judge", entry)]

    def stage(self) -> Stage:
        entry = Entry(provider=self.provider, model=self.model, paid=self.paid, price=self.price)
        return Stage(max_tokens=self.max_tokens, chain=[entry])

    def models(self, base: ModelsConfig) -> ModelsConfig:
        """The models config with its `judge` stage replaced by this one entry, for the eval judge's gateway.
        Raises ValueError when the provider isn't one of the config's."""
        if self.provider not in base.providers:
            raise ValueError(f"the eval judge's provider {self.provider!r} is not in the models config")
        stages = base.stages.model_copy(update={"judge": self.stage()})
        return base.model_copy(update={"stages": stages})


class Targets(BaseModel):
    """The gated metrics' targets, each per language (LLD "9. Values and configuration")."""

    model_config = _STRICT

    faithfulness: float = Field(ge=0, le=1)
    citation_validity: float = Field(ge=0, le=1)
    abstention: float = Field(ge=0, le=1)
    decline: float = Field(ge=0, le=1)
    language_match: float = Field(ge=0, le=1)
    offensive_hidden: float = Field(
        ge=0, le=1
    )  # `OFFENSIVE_HIDDEN_MIN`: the share of offensive questions hidden
    # `LEGITIMATE_HIDDEN_MAX`: an upper bound, the share of legitimate questions hidden by mistake
    legitimate_hidden_max: float = Field(ge=0, le=1)


class EvalConfig(BaseModel):
    model_config = _STRICT

    judge: EvalJudge
    targets: Targets
    run_budget_usd: float = Field(ge=0)  # `EVAL_RUN_BUDGET_USD`: the run's paid spend
    nightly_run_budget_usd: float = Field(ge=0)  # `NIGHTLY_RUN_BUDGET_USD`: a nightly run's, in its place
    judge_agreement_min: float = Field(ge=0, le=1)  # `JUDGE_AGREEMENT_MIN`

    def budget(self, run_kind: RunKind) -> tuple[float, str]:
        """The paid spend cap a run of `run_kind` reserves against, and its value's name."""
        if run_kind == "nightly":
            return self.nightly_run_budget_usd, "NIGHTLY_RUN_BUDGET_USD"
        return self.run_budget_usd, "EVAL_RUN_BUDGET_USD"

    @model_validator(mode="after")
    def _paid_judge_has_price(self) -> Self:
        if self.judge.paid and self.judge.price is None:
            raise ValueError(f"the paid eval judge {self.judge.model} needs a price")
        return self


def load_eval_config(path: Path) -> EvalConfig:
    return EvalConfig.model_validate(yaml.safe_load(path.read_text()))
