"""AC7: the models config loads into a validated model, and `model_config_version` follows its content.
F02-T14: an entry's params reach its call, and the production chains spread across providers."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import BaseModel, ValidationError
from rag_core.adapters.litellm_models import MAX_SERVED_BY_CHARS, LiteLLMModels
from rag_core.domain import Intent, Prompts
from rag_core.models_config import (
    STAGES,
    Entry,
    ModelsConfig,
    Provider,
    StageName,
    config_version,
    entry_id,
    load_models,
    pinned_entry_id,
)
from rag_core.ports import ChatResult

from tests.fakes.agent import LIMITS
from tests.fakes.openrouter import FakeOpenRouter, Reply

ROOT = Path(__file__).resolve().parents[2]
# Tokens a word of an answer takes at most: Portuguese runs about 1.6, and the contract's JSON adds the rest
# (F01-T07).
TOKENS_PER_WORD = 2
PROMPTS = Prompts(
    route="route",
    assess="assess",
    reformulate="reformulate",
    answer="answer",
    judge="judge",
    repair="repair",
    tools="tools",
)
INTENTS = {
    "about": Intent(description="Questions about the person", kinds=("faq",)),
    "hire": Intent(description="Contact requests", action="contact"),
}

VALID = """
providers:
  openrouter: {base_url: "https://openrouter.ai/api/v1", key_env: OPENROUTER_API_KEY}
stages:
  route: {max_tokens: 100, chain: [{provider: openrouter, model: "a/route:free"}]}
  rerank: {max_tokens: 1, chain: []}
  answer:
    max_tokens: 700
    chain:
      - {provider: openrouter, model: "a/answer:free"}
      - {provider: openrouter, model: "a/answer", paid: true,
         price: {input_per_mtok: 0.1, output_per_mtok: 0.4}}
  judge: {max_tokens: 100, chain: [{provider: openrouter, model: "a/judge:free"}]}
"""


PAID = (
    '      - {provider: openrouter, model: "a/answer", paid: true,\n'
    "         price: {input_per_mtok: 0.1, output_per_mtok: 0.4}}"
)
FREE = '      - {provider: openrouter, model: "a/answer:free"}'
FREE_THEN_PAID = f"{FREE}\n{PAID}"
ROUTE_FREE = '[{provider: openrouter, model: "a/route:free"}]'
# The route entry with params: no reasoning, and JSON mode instead of a schema.
ROUTE_WITH_PARAMS = (
    '[{provider: openrouter, model: "a/route:free", params: {reasoning_effort: "none", json_mode: true}}]'
)
MIN_PROVIDERS_PER_STAGE = 2  # one provider's rate limit never stops a stage (ADR 0017)
SPREAD_STAGES: tuple[StageName, ...] = (
    "route",
    "answer",
    "judge",
)  # rerank's production chain is one paid entry (ADR 0022)
PAID_THEN_FREE = f"{PAID}\n{FREE}"
FREE_RERANK = '{provider: openrouter, model: "a/rr:free"}'
PAID_RERANK = (
    '{provider: openrouter, model: "a/rr", paid: true, price: {input_per_mtok: 0.05, output_per_mtok: 0}}'
)
# The paid entry, asking OpenRouter for its fastest provider under the entry's price.
PAID_SORTED = PAID.replace("paid: true,", "paid: true, params: {sort: throughput},")


def write(tmp_path: Path, text: str, name: str = "models.yaml") -> Path:
    path = tmp_path / name
    path.write_text(text)
    return path


def test_loads_stages_chains_and_prices(tmp_path: Path) -> None:
    models = load_models(write(tmp_path, VALID))
    assert models.providers["openrouter"].kind == "openrouter"  # from its base URL
    answer = models.stage("answer")
    assert answer.max_tokens == 700
    assert [e.model for e in answer.free] == ["a/answer:free"]
    assert answer.paid is not None and answer.paid.model == "a/answer"
    assert [e.model for e in answer.chain] == ["a/answer:free", "a/answer"]
    paid = answer.chain[1]
    assert paid.paid and paid.price is not None and paid.price.output_per_mtok == 0.4
    assert models.stage("rerank").chain == []


def test_the_entries_come_in_file_order_with_their_stage(tmp_path: Path) -> None:
    models = load_models(write(tmp_path, VALID))
    assert [(stage, entry.model) for stage, entry in models.entries()] == [
        ("route", "a/route:free"),
        ("answer", "a/answer:free"),
        ("answer", "a/answer"),
        ("judge", "a/judge:free"),
    ]


def test_a_pinned_entry_is_its_stages_only_one(tmp_path: Path) -> None:
    models = load_models(write(tmp_path, VALID))
    assert pinned_entry_id(models, "judge") == "judge:openrouter/a/judge:free"
    with pytest.raises(ValueError, match="one entry alone"):
        pinned_entry_id(models, "answer")


@pytest.mark.parametrize("name", ["models.yaml", "models.local.yaml"])
def test_the_answer_stage_has_room_for_the_longest_answer(name: str) -> None:
    answer = load_models(ROOT / "config" / name).stages.answer
    assert answer.max_tokens >= TOKENS_PER_WORD * LIMITS.answer_words_max


def test_the_shipped_files_load() -> None:
    for name in ("models.yaml", "models.local.yaml"):
        load_models(ROOT / "config" / name)


def test_the_production_file_has_no_nvidia_provider() -> None:
    # NVIDIA's hosted endpoints are for tests and evals only: their trial terms forbid production (ADR 0017).
    # Read as written, so a base URL taken from the environment can't hide one.
    raw = yaml.safe_load((ROOT / "config/models.yaml").read_text(encoding="utf-8"))
    for name, provider in raw["providers"].items():
        base_url = str(provider["base_url"])
        assert "${" not in base_url, f"{name}: the production base URLs are written out"
        assert not Provider(**provider).is_nvidia, name  # any host or path naming NVIDIA, or a key naming it


@pytest.mark.parametrize(
    ("base_url", "key_env", "nvidia"),
    [
        ("https://example.com/v1", "NVIDIA_API_KEY", True),
        ("https://example.com/v1", "BUILD_NVIDIA_KEY", True),
        ("https://example.com/v1", "NGC_API_KEY", True),
        ("https://example.com/v1", "ngc_key", True),
        ("https://integrate.api.nvidia.com/v1", None, True),
        ("https://api.groq.com/openai/v1", "GROQ_API_KEY", False),
        ("https://generativelanguage.googleapis.com/v1beta/openai", "GOOGLE_AI_API_KEY", False),
        ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", False),
    ],
)
def test_any_key_naming_nvidia_or_ngc_is_nvidias(base_url: str, key_env: str | None, nvidia: bool) -> None:
    # F02-T27 AC5: one rule, which the production-file test above applies too (ADR 0017).
    assert Provider(base_url=base_url, key_env=key_env).is_nvidia is nvidia


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("  judge:", "  verify:"),  # an unknown stage (and judge missing)
        (",\n         price: {input_per_mtok: 0.1, output_per_mtok: 0.4}", ""),  # a paid entry without prices
        ('base_url: "https://openrouter.ai/api/v1", ', ""),  # a provider without a base URL
        ('provider: openrouter, model: "a/judge:free"', 'provider: groq, model: "a/judge"'),  # unknown
        (
            'route: {max_tokens: 100, chain: [{provider: openrouter, model: "a/route:free"}]}',
            "route: {max_tokens: 100, chain: []}",
        ),  # only rerank may be empty
        (
            FREE_THEN_PAID,
            PAID_THEN_FREE,
        ),  # the paid entry must come last: the free ones run on the Router first
        (
            "rerank: {max_tokens: 1, chain: []}",
            f"rerank: {{max_tokens: 1, chain: [{PAID_RERANK}, {FREE_RERANK}]}}",
        ),  # a rerank's paid entry comes last, as any stage's
        (
            "rerank: {max_tokens: 1, chain: []}",
            'rerank: {max_tokens: 1, chain: [{provider: openrouter, model: "a/rr:free",'
            " params: {reasoning_effort: low}}]}",
        ),  # a rerank call has nowhere to send params (F05-T33)
        # A price is a finite number, as the dashboard reads it (F02-T51): never text, a bool or infinity.
        ("input_per_mtok: 0.1, output_per_mtok: 0.4", 'input_per_mtok: "0.1", output_per_mtok: 0.4'),
        ("input_per_mtok: 0.1, output_per_mtok: 0.4", "input_per_mtok: true, output_per_mtok: 0.4"),
        ("input_per_mtok: 0.1, output_per_mtok: 0.4", "input_per_mtok: .inf, output_per_mtok: 0.4"),
        ("input_per_mtok: 0.1, output_per_mtok: 0.4", "input_per_mtok: .nan, output_per_mtok: 0.4"),
    ],
)
def test_rejects_an_invalid_file(tmp_path: Path, old: str, new: str) -> None:
    assert old in VALID
    with pytest.raises(ValidationError):
        load_models(write(tmp_path, VALID.replace(old, new)))


class Probe(BaseModel):
    ok: bool


@pytest.mark.parametrize("kind", ["openrouter", "openai"])
async def test_an_entrys_params_reach_the_call(tmp_path: Path, kind: str) -> None:
    fake = FakeOpenRouter()
    text = VALID.replace(ROUTE_FREE, ROUTE_WITH_PARAMS).replace(
        'base_url: "https://openrouter.ai/api/v1", ', f'base_url: "{fake.serve()}", kind: {kind}, '
    )
    config = load_models(write(tmp_path, text))
    route = config.stage("route").chain[0]
    assert route.params is not None and route.params.reasoning_effort == "none" and route.params.json_mode
    models = LiteLLMModels(config, {"openrouter": "test-key"}, cooldown_s=60)
    fake.script("a/route:free", Reply('{"ok": true}'))
    fake.script("a/judge:free", Reply('{"ok": true}'))
    schema = Probe.model_json_schema()
    message = [{"role": "user", "content": "hi"}]
    try:
        await models.complete(entry_id("route", route), message, max_tokens=5, schema=schema, timeout=5)
        judge = entry_id("judge", config.stage("judge").chain[0])
        await models.complete(judge, message, max_tokens=5, schema=schema, timeout=5)
    finally:
        await models.close()
    with_params, without = fake.requests
    assert with_params.body["reasoning_effort"] == "none"
    assert with_params.body["response_format"] == {"type": "json_object"}
    # An entry without params is called as before: no reasoning field, the schema as structured output.
    assert "reasoning_effort" not in without.body
    assert without.body["response_format"]["type"] == "json_schema"


async def test_a_sorted_paid_entry_asks_openrouter_for_the_fastest_provider_under_its_price(
    tmp_path: Path,
) -> None:
    fake = FakeOpenRouter()
    text = VALID.replace(PAID, PAID_SORTED).replace(
        'base_url: "https://openrouter.ai/api/v1", ', f'base_url: "{fake.serve()}", kind: openrouter, '
    )
    config = load_models(write(tmp_path, text))
    free, paid = config.stage("answer").chain
    models = LiteLLMModels(config, {"openrouter": "test-key"}, cooldown_s=60)
    fake.script("a/answer", Reply('{"ok": true}'))
    fake.script("a/answer:free", Reply('{"ok": true}'))
    schema = Probe.model_json_schema()
    message = [{"role": "user", "content": "hi"}]
    try:
        await models.complete(entry_id("answer", paid), message, max_tokens=5, schema=schema, timeout=5)
        await models.complete(entry_id("answer", free), message, max_tokens=5, schema=schema, timeout=5)
    finally:
        await models.close()
    sorted_call, plain_call = fake.requests
    # The entry's price is the most OpenRouter may charge, and only a provider that takes every field answers.
    assert sorted_call.body["provider"] == {
        "sort": "throughput",
        "max_price": {"prompt": 0.1, "completion": 0.4},
        "require_parameters": True,
    }
    assert "provider" not in plain_call.body


@pytest.mark.parametrize(
    "text",
    [
        # A free entry has no price to cap the provider with.
        VALID.replace(ROUTE_FREE, ROUTE_FREE.replace("}]", ", params: {sort: throughput}}]")),
        # Only OpenRouter picks among providers.
        VALID.replace(PAID, PAID_SORTED).replace("https://openrouter.ai/api/v1", "https://other.example/v1"),
        VALID.replace(PAID, PAID_SORTED.replace("sort: throughput", "sort: price")),  # not a speed order
    ],
)
def test_a_sort_is_refused_off_a_paid_openrouter_entry(tmp_path: Path, text: str) -> None:
    with pytest.raises(ValidationError):
        load_models(write(tmp_path, text))


@pytest.mark.parametrize(
    "params",
    [
        "{temperature: 0}",  # a key that isn't allowed
        '{reasoning_effort: "none", top_p: 1}',
        "{json_mode: 1}",  # not a bool
        "{reasoning_effort: 0}",  # not a string
    ],
)
def test_an_entry_refuses_params_it_doesnt_allow(tmp_path: Path, params: str) -> None:
    text = VALID.replace(ROUTE_FREE, f'[{{provider: openrouter, model: "a/route:free", params: {params}}}]')
    with pytest.raises(ValidationError):
        load_models(write(tmp_path, text))


def test_the_version_follows_an_entrys_params(tmp_path: Path) -> None:
    base = config_version(load_models(write(tmp_path, VALID)), LIMITS, PROMPTS, INTENTS)
    with_params = VALID.replace(ROUTE_FREE, ROUTE_WITH_PARAMS)
    assert config_version(load_models(write(tmp_path, with_params)), LIMITS, PROMPTS, INTENTS) != base


def test_a_rerank_stage_may_have_one_paid_entry_last(tmp_path: Path) -> None:
    text = VALID.replace(
        "rerank: {max_tokens: 1, chain: []}",
        f"rerank: {{max_tokens: 1, chain: [{FREE_RERANK}, {PAID_RERANK}]}}",
    )
    rerank = load_models(write(tmp_path, text)).stage("rerank")
    assert [e.model for e in rerank.free] == ["a/rr:free"]
    assert rerank.paid is not None and rerank.paid.model == "a/rr"


def test_the_production_rerank_chain_is_one_paid_openrouter_entry_that_writes_nothing() -> None:
    models = load_models(ROOT / "config/models.yaml")
    [entry] = models.stage("rerank").chain
    assert entry.paid and models.providers[entry.provider].kind == "openrouter"
    assert entry.price is not None and entry.price.output_per_mtok == 0
    assert entry.params is None


def test_the_production_models_file_spreads_each_stages_free_entries_across_at_least_two_providers() -> None:
    models = load_models(ROOT / "config/models.yaml")
    assert set(SPREAD_STAGES) < set(STAGES)
    for name in SPREAD_STAGES:
        providers = {entry.provider for entry in models.stage(name).free}
        assert len(providers) >= MIN_PROVIDERS_PER_STAGE, (name, providers)


def test_version_follows_content_not_formatting(tmp_path: Path) -> None:
    base = config_version(load_models(write(tmp_path, VALID)), LIMITS, PROMPTS, INTENTS)
    reformatted = "# a comment\n" + VALID.replace("{max_tokens: 1, chain: []}", "{chain: [], max_tokens: 1}")
    assert config_version(load_models(write(tmp_path, reformatted)), LIMITS, PROMPTS, INTENTS) == base
    repriced = VALID.replace("output_per_mtok: 0.4", "output_per_mtok: 0.5")
    assert config_version(load_models(write(tmp_path, repriced)), LIMITS, PROMPTS, INTENTS) != base
    limited = LIMITS.model_copy(update={"rrf_k": 61})
    assert config_version(load_models(write(tmp_path, VALID)), limited, PROMPTS, INTENTS) != base


def test_the_version_follows_the_prompts_and_intents(tmp_path: Path) -> None:
    models = load_models(write(tmp_path, VALID))
    base = config_version(models, LIMITS, PROMPTS, INTENTS)
    for field in Prompts.model_fields:
        edited = PROMPTS.model_copy(update={field: "edited"})
        assert config_version(models, LIMITS, edited, INTENTS) != base, field
    described = {**INTENTS, "about": Intent(description="Another description", kinds=("faq",))}
    assert config_version(models, LIMITS, PROMPTS, described) != base
    other_kinds = {**INTENTS, "about": Intent(description="Questions about the person", kinds=("cv",))}
    assert config_version(models, LIMITS, PROMPTS, other_kinds) != base
    other_action = {**INTENTS, "hire": Intent(description="Contact requests", action="decline")}
    assert config_version(models, LIMITS, PROMPTS, other_action) != base
    # The same content built in another order is the same version.
    assert config_version(models, LIMITS, PROMPTS, dict(reversed(INTENTS.items()))) == base


def test_a_base_url_reads_its_variable_from_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = VALID.replace('"https://openrouter.ai/api/v1"', '"${GATEWAY_HOST:-http://localhost:1}/v1"')
    monkeypatch.delenv("GATEWAY_HOST", raising=False)
    assert load_models(write(tmp_path, text)).providers["openrouter"].base_url == "http://localhost:1/v1"
    monkeypatch.setenv("GATEWAY_HOST", "")  # set but empty counts as unset, as in the shell
    assert load_models(write(tmp_path, text)).providers["openrouter"].base_url == "http://localhost:1/v1"
    monkeypatch.setenv("GATEWAY_HOST", "http://ollama:11434")
    assert load_models(write(tmp_path, text)).providers["openrouter"].base_url == "http://ollama:11434/v1"
    with pytest.raises(ValidationError, match="NEEDED_HOST"):
        load_models(write(tmp_path, text.replace("${GATEWAY_HOST:-http://localhost:1}", "${NEEDED_HOST}")))


def test_the_kind_follows_the_resolved_base_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROUTER_URL", "https://openrouter.ai/api/v1")
    text = VALID.replace('"https://openrouter.ai/api/v1"', '"${ROUTER_URL}"')
    assert load_models(write(tmp_path, text)).providers["openrouter"].kind == "openrouter"
    monkeypatch.setenv("ROUTER_URL", "http://ollama:11434/v1")
    assert load_models(write(tmp_path, text)).providers["openrouter"].kind == "openai"


@pytest.mark.parametrize(
    ("url", "kind"),
    [
        ("https://openrouter.ai/api/v1", "openrouter"),
        ("https://eu.openrouter.ai/api/v1", "openrouter"),
        ("https://openrouter.ai.proxy.internal/v1", "openai"),
        ("http://ollama:11434/v1?via=openrouter.ai", "openai"),
    ],
)
def test_the_kind_is_openrouter_only_for_its_hosts(tmp_path: Path, url: str, kind: str) -> None:
    text = VALID.replace('"https://openrouter.ai/api/v1"', f'"{url}"')
    assert load_models(write(tmp_path, text)).providers["openrouter"].kind == kind


PAID_FILTERED = PAID.replace(
    "paid: true,", "paid: true, params: {quantizations: [int8, fp8], only: [Hyperbolic, fireworks]},"
)


def _openrouter_at(text: str, base_url: str) -> str:
    return text.replace(
        'base_url: "https://openrouter.ai/api/v1", ', f'base_url: "{base_url}", kind: openrouter, '
    )


async def _complete_once(
    config: ModelsConfig, stage: StageName, entry: Entry, schema: dict[str, Any] | None = None
) -> ChatResult:
    """One call to `entry` through a fresh adapter, closed after."""
    models = LiteLLMModels(config, {"openrouter": "test-key"}, cooldown_s=60)
    try:
        return await models.complete(
            entry_id(stage, entry),
            [{"role": "user", "content": "hi"}],
            max_tokens=5,
            schema=schema,
            timeout=5,
        )
    finally:
        await models.close()


async def test_an_entrys_provider_filters_reach_the_call_and_its_version(tmp_path: Path) -> None:
    fake = FakeOpenRouter()
    text = _openrouter_at(VALID.replace(PAID, PAID_FILTERED), fake.serve())
    config = load_models(write(tmp_path, text))
    _, paid = config.stage("answer").chain
    fake.script("a/answer", Reply('{"ok": true}'))
    await _complete_once(config, "answer", paid, Probe.model_json_schema())
    # Filters alone send no price ceiling and no `require_parameters`: those stay with `sort`.
    assert fake.requests[0].body["provider"] == {
        "quantizations": ["int8", "fp8"],
        "only": ["Hyperbolic", "fireworks"],
    }

    # The order is kept as written, and the filters are part of the version; absent, the version is unchanged.
    def version(text: str, name: str) -> str:
        return config_version(load_models(write(tmp_path, text, name)), LIMITS, PROMPTS, INTENTS)

    reordered = VALID.replace(PAID, PAID_FILTERED.replace("[int8, fp8]", "[fp8, int8]"))
    assert len({version(VALID, "a.yaml"), version(text, "b.yaml"), version(reordered, "c.yaml")}) == 3


async def test_filters_ride_with_a_sort_in_one_provider_object(tmp_path: Path) -> None:
    fake = FakeOpenRouter()
    sorted_with_filter = PAID.replace("paid: true,", "paid: true, params: {sort: throughput, only: [wafer]},")
    config = load_models(
        write(tmp_path, _openrouter_at(VALID.replace(PAID, sorted_with_filter), fake.serve()))
    )
    _, paid = config.stage("answer").chain
    fake.script("a/answer", Reply('{"ok": true}'))
    await _complete_once(config, "answer", paid)
    assert fake.requests[0].body["provider"] == {
        "sort": "throughput",
        "only": ["wafer"],
        "max_price": {"prompt": 0.1, "completion": 0.4},
        "require_parameters": True,
    }


@pytest.mark.parametrize(
    "params",
    [
        "{quantizations: []}",
        "{quantizations: [int3]}",
        "{quantizations: [int8, int8]}",
        "{only: []}",
        '{only: [""]}',
        '{only: ["  "]}',
        "{only: [wafer, wafer]}",
    ],
)
def test_an_empty_unknown_repeated_or_blank_provider_filter_is_refused(tmp_path: Path, params: str) -> None:
    with pytest.raises(ValidationError):
        load_models(
            write(
                tmp_path, VALID.replace(PAID, PAID.replace("paid: true,", f"paid: true, params: {params},"))
            )
        )


def test_provider_filters_are_refused_off_an_openrouter_entry(tmp_path: Path) -> None:
    text = VALID.replace(PAID, PAID_FILTERED).replace(
        "https://openrouter.ai/api/v1", "https://other.example/v1"
    )
    with pytest.raises(ValidationError):
        load_models(write(tmp_path, text))


@pytest.mark.parametrize(
    ("reply", "served_by"),
    [
        (Reply('{"ok": true}', provider="Wafer"), "Wafer"),
        (Reply('{"ok": true}'), "unreported"),
        (Reply('{"ok": true}', provider="  "), "unreported"),
        (Reply('{"ok": true}', provider="x" * (MAX_SERVED_BY_CHARS + 1)), "unreported"),
        (Reply('{"ok": true}', provider="x" * MAX_SERVED_BY_CHARS), "x" * MAX_SERVED_BY_CHARS),
    ],
)
async def test_an_openrouter_reply_says_which_provider_served_it(
    tmp_path: Path, reply: Reply, served_by: str
) -> None:
    fake = FakeOpenRouter()
    config = load_models(write(tmp_path, _openrouter_at(VALID, fake.serve())))
    free, _ = config.stage("answer").chain
    fake.script("a/answer:free", reply)
    assert (await _complete_once(config, "answer", free)).served_by == served_by


async def test_a_reply_off_openrouter_names_no_serving_provider(tmp_path: Path) -> None:
    fake = FakeOpenRouter()
    config = load_models(write(tmp_path, VALID.replace("https://openrouter.ai/api/v1", fake.serve())))
    config = config.model_copy(
        update={
            "providers": {"openrouter": config.providers["openrouter"].model_copy(update={"kind": "openai"})}
        }
    )
    free, _ = config.stage("answer").chain
    fake.script("a/answer:free", Reply('{"ok": true}', provider="Wafer"))
    assert (await _complete_once(config, "answer", free)).served_by is None
