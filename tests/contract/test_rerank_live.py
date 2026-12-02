"""F01-T13 AC4: OpenRouter's real `/rerank` answers through the LiteLLM Router (a Cohere-style call on the
provider's base URL) the shape the stand-in answers, with the production chain's free rerank model.

Marked `network`, and skipped without the rerank provider's key: one free call per run. Skipped while the
production rerank chain is empty (local cross-encoder only).
"""

import os
from pathlib import Path

import pytest
from rag_core.adapters.litellm_models import LiteLLMModels
from rag_core.models_config import entry_id, load_models

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_S = 10.0

pytestmark = pytest.mark.network


async def test_the_rerank_endpoint_answers_the_expected_shape() -> None:
    # Loaded inside the test, so a broken models file fails one test rather than the whole collection.
    models = load_models(ROOT / "config/models.yaml")
    chain = models.stage("rerank").chain
    if not chain:
        pytest.skip("the production rerank chain is empty (see config/models.yaml)")
    entry = chain[0]
    assert not entry.paid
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
    assert len(scores) == 3
    assert max(range(3), key=lambda i: scores[i]) == 1
