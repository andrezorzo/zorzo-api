"""F01-T13 AC4: OpenRouter's real `/rerank` answers through the LiteLLM Router (a Cohere-style call on the
provider's base URL) the shape the stand-in answers, with the production chain's first rerank model: a score
for every document.

Marked `network`, and skipped without the rerank provider's key. The production chain's entry is paid (ADR
0022), so the test also skips unless `PAID_LIVE_TESTS=1` opts in to its one billable call (about US$0.0003): a
full verification makes no billable call (AGENTS.md, "Costs"; F05-T33). Skipped while the chain is empty.
"""

import os
from pathlib import Path

import pytest
from rag_core.adapters.litellm_models import LiteLLMModels
from rag_core.models_config import entry_id, load_models

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_S = 10.0
PAID_OPT_IN = "PAID_LIVE_TESTS"  # set to "1" to let the test call a paid entry

pytestmark = pytest.mark.network


async def test_the_rerank_endpoint_answers_the_expected_shape() -> None:
    # Loaded inside the test, so a broken models file fails one test rather than the whole collection.
    models = load_models(ROOT / "config/models.yaml")
    chain = models.stage("rerank").chain
    if not chain:
        pytest.skip("the production rerank chain is empty (see config/models.yaml)")
    entry = chain[0]
    if entry.paid and os.environ.get(PAID_OPT_IN) != "1":
        pytest.skip(f"{entry.model} is paid: set {PAID_OPT_IN}=1 to call it")
    key_env = models.providers[entry.provider].key_env
    key = os.environ.get(key_env) if key_env else None
    if not key:
        pytest.skip(f"{key_env} is not set")
    router = LiteLLMModels(models, {entry.provider: key}, cooldown_s=60)
    documents = [
        "A carrot cake recipe with chocolate frosting.",
        "André used AWS Lambda, Kinesis and DynamoDB in distributed systems.",
        "The site answers only from reviewed sources and shows citations.",
    ]
    try:
        question = "Quais serviços da AWS o André usou?"
        scores = await router.rerank(entry_id("rerank", entry), question, documents, timeout=TIMEOUT_S)
    finally:
        await router.close()
    assert len(scores) == len(documents)  # a score for every document, in their order
    assert max(range(len(documents)), key=lambda i: scores[i]) == 1
