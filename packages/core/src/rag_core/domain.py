"""Domain loading (ADR 0011): `DOMAIN=<name>` selects the `domain_<name>` package.

The core never imports a domain statically; the apps call `load_domain` at startup.
"""

import importlib
from collections.abc import Callable, Collection, Mapping, Sequence
from importlib.resources import files
from pathlib import Path
from string import Template
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from rag_core.events import ContactOption
from rag_core.limits import Limits
from rag_core.ports import Embedder, Reranker, VectorStore
from rag_core.services.retrieval import pipeline
from rag_core.tools import Tool, ToolPorts, ToolRegistry

# The slots `answer.md` must have: the core fills all four (LLD "6.3 Agent run", length).
ANSWER_SLOTS = frozenset({"language", "passages", "words_default", "words_max"})
# The slots `tools.md` must have, exactly: the core fills both per call (LLD "6.3 Agent run", "Tool step").
TOOLS_SLOTS = frozenset({"tools", "passages"})


class DomainError(RuntimeError):
    """The domain package is missing or its config is invalid."""


class DomainConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    # ISO 639-1 code → the Postgres text search configuration of that language; the first is the default.
    languages: dict[str, str] = Field(min_length=1)
    # Each of those codes → the language's name a model reads, e.g. in the language retry's line (LLD "6.4
    # Answer contract and verification", "Language check"); a search configuration is not a name.
    language_names: dict[str, str]
    document_kinds: tuple[str, ...] = Field(min_length=1)  # the `kind`s a corpus document may have
    # Exact strings the PII pass lets through, e.g. the owner's public email (LLD "6.1 Corpus version").
    pii_allowlist: tuple[str, ...] = ()
    # How to reach the owner, in order: sent on every `done` and as the `contact` intent's reply (LLD "6.5").
    contact: tuple[ContactOption, ...] = ()
    # Hosts (and their subdomains) a claim may link to; a claim with any other link is removed (LLD "6.4").
    link_hosts: tuple[str, ...] = ()
    # The domain's own names and terms, which the question word check never marks (LLD "6.4 Answer contract
    # and verification", "Question words").
    own_terms: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _names_every_language(self) -> "DomainConfig":
        """`language_names` names exactly the codes of `languages`, each with a non-blank name: the core reads
        a name with no fallback to the code."""
        unnamed = sorted(set(self.languages) - set(self.language_names))
        undeclared = sorted(set(self.language_names) - set(self.languages))
        blank = sorted(code for code, name in self.language_names.items() if not name.strip())
        for problem, codes in (
            ("no name for", unnamed),
            ("a name for undeclared", undeclared),
            ("a blank name for", blank),
        ):
            if codes:
                raise ValueError(f"language_names has {problem} languages {codes}")
        return self


class Example(BaseModel):
    """An example question on the first screen; `done.suggestion` uses the same id."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    lang: str
    text: str


def _package(name: str) -> str:
    return f"domain_{name}"


def _read_yaml(name: str, filename: str) -> object:
    return yaml.safe_load(files(_package(name)).joinpath(filename).read_text())


def load_domain(name: str) -> DomainConfig:
    package = _package(name)
    try:
        importlib.import_module(package)
    except ModuleNotFoundError as exc:
        if exc.name == package:
            raise DomainError(f"domain package {package!r} not found (DOMAIN={name!r})") from exc
        raise DomainError(f"domain package {package!r} failed to import: {exc}") from exc
    except Exception as exc:
        raise DomainError(f"domain package {package!r} failed to import: {exc}") from exc
    try:
        return DomainConfig.model_validate(_read_yaml(name, "domain.yaml"))
    except Exception as exc:
        raise DomainError(f"invalid domain config in {package}/domain.yaml: {exc}") from exc


def load_examples(name: str, languages: Collection[str]) -> list[Example]:
    """The example questions, each in one of the domain's languages."""
    try:
        raw = _read_yaml(name, "examples.yaml")
        if not isinstance(raw, list):
            raise ValueError("expected a list of questions")
        examples = [Example.model_validate(item) for item in raw]
        undeclared = sorted({e.lang for e in examples} - set(languages))
        if undeclared:
            raise ValueError(f"languages {undeclared} are not the domain's: {list(languages)}")
        return examples
    except Exception as exc:
        raise DomainError(f"invalid example questions in {_package(name)}/examples.yaml: {exc}") from exc


class Intent(BaseModel):
    """One intent `route` may return (`intents.yaml`): what its retrieval reads and what the run does."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    description: str = Field(min_length=1)  # what `route` is told the intent covers
    kinds: tuple[str, ...] = ()  # document kinds its retrieval reads; empty means every kind
    action: Literal["answer", "decline", "contact"] = "answer"
    tools: tuple[str, ...] = ()  # the tools its tool step may call; none means no tool step


def load_intents(name: str, kinds: Collection[str]) -> dict[str, Intent]:
    """The domain's intents, each kind checked against the domain's `document_kinds`."""
    try:
        raw = _read_yaml(name, "intents.yaml")
        if not isinstance(raw, dict) or not raw:
            raise ValueError("expected a mapping of intent names")
        # YAML 1.1 reads `no`, `off` or `null` as non-strings; quote such a name instead of losing it.
        odd = [key for key in raw if not isinstance(key, str)]
        if odd:
            raise ValueError(f"intent names must be strings (quote them): {odd}")
        intents = {key: Intent.model_validate(value or {}) for key, value in raw.items()}
        # A misspelled kind would match no document, and the intent would abstain on every question.
        unknown = sorted({kind for intent in intents.values() for kind in intent.kinds} - set(kinds))
        if unknown:
            raise ValueError(f"unknown document kinds {unknown}; the domain's: {list(kinds)}")
        return intents
    except Exception as exc:
        raise DomainError(f"invalid intents in {_package(name)}/intents.yaml: {exc}") from exc


def check_domain(domain: DomainConfig, intents: Mapping[str, Intent]) -> None:
    """What spans the domain's files: an intent that sends the contact options needs some to send."""
    if not domain.contact and any(intent.action == "contact" for intent in intents.values()):
        raise DomainError(f"domain {domain.name}: an intent with action contact needs contact options")


def check_contact(name: str, intents: Mapping[str, Intent], tools: Sequence[Tool]) -> None:
    """An intent with action `contact` declares exactly one tool, one of the domain's with no argument: the
    core calls it, without naming it, for the options the reply carries (LLD "6.3 Agent run", "Routing")."""
    by_name = {tool.name: tool for tool in tools}
    for key, intent in intents.items():
        if intent.action != "contact":
            continue
        declared = [by_name.get(tool) for tool in intent.tools]
        if len(declared) != 1 or declared[0] is None or declared[0].argument is not None:
            raise DomainError(
                f"invalid intents in {_package(name)}/intents.yaml: the contact intent {key!r} must declare "
                f"one registered tool with no argument (declares {list(intent.tools)})"
            )


def load_tools(name: str, ports: ToolPorts) -> Sequence[Tool]:
    """The tools the domain builds (`domain_<name>.tools.build_tools(ports)`); none when it has no `tools`
    module. Imported by name: the core never imports a domain."""
    module_name = f"{_package(name)}.tools"
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            return []
        raise DomainError(f"{module_name} failed to import: {exc}") from exc
    try:
        return list(module.build_tools(ports))
    except Exception as exc:
        raise DomainError(f"{module_name} failed to build its tools: {exc}") from exc


def tool_ports(
    domain: DomainConfig,
    store: VectorStore,
    embedder: Embedder,
    local_rerankers: Sequence[Reranker],
    limits: Limits,
) -> ToolPorts:
    """What the domain's tools read through: the store, the limits, the retrieval pipeline (with the local
    rerank levels only, owner decision of 2026-12-05: a tool's timeout can't cover the remote level), the
    domain's document kinds and its contact options."""
    return ToolPorts(
        store=store,
        limits=limits,
        search=pipeline(embedder, store, local_rerankers, limits),
        document_kinds=domain.document_kinds,
        contact=domain.contact,
    )


def build_registry(
    name: str,
    intents: Mapping[str, Intent],
    ports: ToolPorts,
    wrap_tool: Callable[[Tool], Tool] | None = None,
) -> ToolRegistry:
    """The registry of the domain's tools, checked against the tools its intents declare (and the `contact`
    intent's one tool): what the API and the eval command wire at startup. `wrap_tool`, when given, wraps
    each tool before the registry and its checks (the faults the eval injects, F04-T06)."""
    loaded = load_tools(name, ports)
    tools = loaded if wrap_tool is None else [wrap_tool(tool) for tool in loaded]
    try:
        registry = ToolRegistry(tools)
    except ValueError as exc:
        raise DomainError(f"{_package(name)}.tools: {exc}") from exc
    # Every tool an intent declares is one the registry holds.
    unknown = sorted({tool for intent in intents.values() for tool in intent.tools} - set(registry.names))
    if unknown:
        raise DomainError(
            f"invalid intents in {_package(name)}/intents.yaml: unknown tools {unknown}; the registry's: "
            f"{sorted(registry.names)}"
        )
    check_contact(name, intents, tools)
    return registry


class Prompts(BaseModel):
    """The agent's prompt templates (`prompts/<stage>.md`), with `$slot` placeholders the core fills."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    route: str
    assess: str
    reformulate: str
    answer: str
    judge: str
    repair: str
    tools: str


def _intent_list(intents: Mapping[str, Intent]) -> str:
    return "\n".join(f"- `{key}`: {intent.description}" for key, intent in intents.items())


def load_prompts(name: str, intents: Mapping[str, Intent]) -> Prompts:
    """The prompt templates, with the `route` prompt's `$intents` filled from `intents.yaml` once, so the
    prompt never names an intent. `route.md` has no other slot: it is sent as rendered here. The other
    prompts keep their `$slot`s for the nodes; `answer.md` must have the four the core fills."""
    try:
        folder = files(_package(name)).joinpath("prompts")
        texts = {field: folder.joinpath(f"{field}.md").read_text() for field in Prompts.model_fields}
        route = Template(texts["route"])
        if route.get_identifiers() != ["intents"]:
            raise ValueError(f"route.md must have exactly one slot, $intents (has {route.get_identifiers()})")
        texts["route"] = route.safe_substitute(intents=_intent_list(intents))
        missing = sorted(ANSWER_SLOTS - set(Template(texts["answer"]).get_identifiers()))
        if missing:
            raise ValueError(f"answer.md lacks the slots {missing}")
        tool_slots = set(Template(texts["tools"]).get_identifiers())
        if tool_slots != TOOLS_SLOTS:
            raise ValueError(
                f"tools.md must have exactly the slots $tools and $passages (has {sorted(tool_slots)})"
            )
        return Prompts(**texts)
    except Exception as exc:
        raise DomainError(f"missing or invalid prompts in {_package(name)}/prompts: {exc}") from exc


def corpus_dir(name: str) -> Path:
    """The domain package's `corpus/` folder, the ingest command's default source."""
    return Path(str(files(_package(name)).joinpath("corpus")))
