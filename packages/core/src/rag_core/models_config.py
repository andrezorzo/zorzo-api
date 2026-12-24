"""Models config (LLD "Configuration", models config): providers and the four stages' chains.

`config/models.yaml` in production, `config/models.local.yaml` with `APP_ENV=local` (`MODELS_FILE` overrides);
an invalid file stops the app.
"""

import hashlib
import json
import os
import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, Literal, Self, get_args
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from rag_core.domain import Intent, Prompts
from rag_core.limits import Limits

StageName = Literal["route", "rerank", "answer", "judge"]
STAGES: tuple[StageName, ...] = get_args(StageName)  # in the models file's order

_STRICT = ConfigDict(extra="forbid", frozen=True)
NVIDIA_KEY_MARKS = ("NVIDIA", "NGC")  # a key variable naming either is NVIDIA's, in any case (NGC: its cloud)
# `${NAME}` or `${NAME:-default}` in a provider's base URL, read from the environment at load.
_VARIABLE = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)(?::-([^}]*))?\}")


class Price(BaseModel):
    # A finite number, never text or a bool: the dashboard's reader refuses anything else (F02-T51).
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    input_per_mtok: float = Field(ge=0, allow_inf_nan=False)  # US$ per million tokens
    output_per_mtok: float = Field(ge=0, allow_inf_nan=False)


Quantization = Literal[
    "int4", "int8", "fp4", "mxfp4", "nvfp4", "fp6", "fp8", "mxfp8", "fp16", "bf16", "fp32", "unknown"
]  # OpenRouter's names


class EntryParams(BaseModel):
    """What an entry's calls add (F02-T14): `reasoning_effort`, passed to the provider, so a model that
    reasons by default can answer within `max_tokens`; `json_mode`, JSON mode asked instead of a schema;
    `sort`, on an OpenRouter entry with a price, OpenRouter's fastest provider at or under that price
    (F02-T15)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    reasoning_effort: str | None = Field(default=None, min_length=1)
    json_mode: bool = False
    # Left out of the dump when absent, so a file without it keeps its `model_config_version`.
    sort: Literal["throughput", "latency"] | None = Field(default=None, exclude_if=lambda sort: sort is None)
    # On an OpenRouter entry, the providers that may serve it (F03-T09): by quantization (OpenRouter's
    # names) and by slug. Non-empty, no repeat; kept in the order written; left out of the dump when absent.
    quantizations: list[Quantization] | None = Field(
        default=None, min_length=1, exclude_if=lambda value: value is None
    )
    only: list[str] | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)

    @field_validator("quantizations", "only")
    @classmethod
    def _no_repeat_no_blank(cls, items: list[str] | None) -> list[str] | None:
        if items is None:
            return items
        if len(set(items)) != len(items):
            raise ValueError("a provider filter lists no item twice")
        if any(not item.strip() for item in items):
            raise ValueError("a provider filter has no blank item")
        return items


class Entry(BaseModel):
    model_config = _STRICT
    provider: str
    model: str = Field(min_length=1)
    paid: bool = False
    price: Price | None = None
    # Left out of the dump when absent, so a file without params keeps its `model_config_version`.
    params: EntryParams | None = Field(default=None, exclude_if=lambda params: params is None)

    @model_validator(mode="after")
    def _paid_has_price(self) -> Self:
        if self.paid and self.price is None:
            raise ValueError(f"paid entry {self.model} needs a price")
        if self.sorts and self.price is None:
            raise ValueError(f"entry {self.model} sorts its providers under a price it doesn't have")
        return self

    @property
    def sorts(self) -> bool:
        """Whether the entry asks OpenRouter to sort its providers (`params.sort`)."""
        return self.params is not None and self.params.sort is not None

    @property
    def filters_providers(self) -> bool:
        """Whether the entry limits OpenRouter's providers by quantization or slug (`params`)."""
        return self.params is not None and (
            self.params.quantizations is not None or self.params.only is not None
        )


class Stage(BaseModel):
    model_config = _STRICT
    max_tokens: int = Field(gt=0)  # output cap of every entry; the budget estimate uses it
    chain: list[Entry]  # tried in order: the free entries on the Router, then the paid one (ADR 0016)

    @property
    def free(self) -> list[Entry]:
        return [e for e in self.chain if not e.paid]

    @property
    def paid(self) -> Entry | None:
        return next((e for e in self.chain if e.paid), None)


ProviderKind = Literal["openrouter", "openai"]


class Provider(BaseModel):
    """An endpoint of the chains: `openrouter`, whose reported cost is read, or any other OpenAI-compatible
    one (`openai`: Groq, NVIDIA, Google, Ollama)."""

    model_config = _STRICT
    base_url: str = Field(pattern=r"^https?://[^\s]+$")
    key_env: str | None = None  # absent for a keyless provider (Ollama)
    kind: ProviderKind = "openai"

    @model_validator(mode="before")
    @classmethod
    def _resolve_url_then_kind(cls, data: Any) -> Any:
        """Reads `${VAR}`s in the base URL, then defaults the kind from the resolved URL."""
        if isinstance(data, dict) and isinstance(data.get("base_url"), str):
            data = {**data, "base_url": _VARIABLE.sub(_variable, data["base_url"])}
        if isinstance(data, dict) and "kind" not in data and _is_openrouter(str(data.get("base_url", ""))):
            return {**data, "kind": "openrouter"}
        return data

    @property
    def is_nvidia(self) -> bool:
        """Whether this is NVIDIA's hosted endpoints (a base URL naming NVIDIA, or a key variable naming
        NVIDIA or NGC): their trial is for tests and evals only, never production (ADR 0017)."""
        key = (self.key_env or "").upper()
        return "nvidia" in self.base_url.lower() or any(mark in key for mark in NVIDIA_KEY_MARKS)


def _is_openrouter(url: str) -> bool:
    host = urlparse(url).hostname or ""
    return host == "openrouter.ai" or host.endswith(".openrouter.ai")


def _variable(match: re.Match[str]) -> str:
    name, default = match.group(1), match.group(2)
    value = os.environ.get(name) or default  # set but empty counts as unset, as in the shell
    if value is None:
        raise ValueError(f"base_url needs the environment variable {name}")
    return value


class Stages(BaseModel):
    model_config = _STRICT
    route: Stage
    rerank: Stage
    answer: Stage
    judge: Stage


class ModelsConfig(BaseModel):
    model_config = _STRICT
    providers: dict[str, Provider]
    stages: Stages

    def stage(self, name: StageName) -> Stage:
        stage: Stage = getattr(self.stages, name)
        return stage

    def entries(self) -> Iterator[tuple[StageName, Entry]]:
        """Every chain entry with its stage, in models-file order: stage, then chain position."""
        for name in STAGES:
            for entry in self.stage(name).chain:
                yield name, entry

    @model_validator(mode="after")
    def _chains_are_usable(self) -> Self:
        for name in STAGES:
            stage = self.stage(name)
            if not stage.chain and name != "rerank":  # rerank alone may be local-only
                raise ValueError(f"stage {name} needs at least one chain entry")
            for entry in stage.chain:
                if entry.provider not in self.providers:
                    raise ValueError(f"stage {name} uses unknown provider {entry.provider}")
                if entry.sorts and self.providers[entry.provider].kind != "openrouter":
                    raise ValueError(f"stage {name}: only an OpenRouter entry sorts its providers")
                if entry.filters_providers and self.providers[entry.provider].kind != "openrouter":
                    raise ValueError(f"stage {name}: only an OpenRouter entry filters its providers")
                if name == "rerank" and entry.params is not None:  # its call has nowhere to send them
                    raise ValueError(f"stage rerank: entry {entry.model} can't have params")
            paid = [i for i, e in enumerate(stage.chain) if e.paid]
            if len(paid) > 1 or (paid and paid[0] != len(stage.chain) - 1):
                raise ValueError(f"stage {name}: one paid entry at most, last in the chain")
        return self


def with_stage(models: ModelsConfig, name: StageName, stage: Stage) -> ModelsConfig:
    """The config with stage `name` replaced by `stage`. Raises ValueError when an entry's provider isn't one
    of the config's."""
    for entry in stage.chain:
        if entry.provider not in models.providers:
            raise ValueError(f"provider {entry.provider!r} is not in the models config")
    return models.model_copy(update={"stages": models.stages.model_copy(update={name: stage})})


def entry_id(stage: StageName, entry: Entry) -> str:
    """The entry's name on the Router and in the logs: `<stage>:<provider>/<model>`."""
    return f"{stage}:{entry.provider}/{entry.model}"


def pinned_entry(config: ModelsConfig, stage: StageName) -> Entry:
    """The entry of a stage that holds one entry alone (a candidate's pinned stage, the eval judge). Raises
    ValueError when the stage holds more than one entry."""
    chain = config.stage(stage).chain
    if len(chain) > 1:
        raise ValueError(f"stage {stage} must hold one entry alone, not {len(chain)}")
    return chain[0]


def pinned_entry_id(config: ModelsConfig, stage: StageName) -> str:
    """The entry id of a stage that holds one entry alone (a candidate's pinned stage, the eval judge)."""
    return entry_id(stage, pinned_entry(config, stage))


def load_models(path: Path) -> ModelsConfig:
    return load_models_file(path)[0]


def load_models_file(path: Path) -> tuple[ModelsConfig, str]:
    """The config and the SHA-256 (lowercase hex) of the bytes it was read from, which the API writes with its
    gateway state so the dashboard can tell whether its own file is the one running (F02-T07)."""
    raw = path.read_bytes()
    return ModelsConfig.model_validate(yaml.safe_load(raw)), hashlib.sha256(raw).hexdigest()


def config_version(
    models: ModelsConfig, limits: Limits, prompts: Prompts, intents: Mapping[str, Intent]
) -> str:
    """SHA-256 of the canonical JSON of the parsed config: comments, key order and formatting don't count.

    It covers the models file, the whole limits file, the prompts as the domain package loads them (the
    `route` prompt as rendered with the intents) and the intents. Pass the prompts before the canary line is
    added: the canary is a secret and never enters the version (cross-task decision X5)."""
    content = {
        "models": models.model_dump(mode="json"),
        "limits": limits.model_dump(mode="json"),
        "prompts": prompts.model_dump(mode="json"),
        "intents": {key: intent.model_dump(mode="json") for key, intent in intents.items()},
    }
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()
