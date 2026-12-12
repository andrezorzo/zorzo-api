"""F02-T16 AC2: the providers of `config/models.yaml` are the ones the "How the site works" post (its
"Who answers the questions" section) and zorzo-site's footer name, with the paid one said to be paid (LLD 8,
"Free-tier notice"), so a provider added to or removed from the models config fails here until the texts
follow. The footer part reads a zorzo-site checkout from `ZORZO_SITE_DIR`, as `test_corpus_posts` does, and is
skipped without it."""

import json
import os
import re
from pathlib import Path

import pytest
from rag_core.models_config import STAGES, load_models

from tests.conftest import CORPUS, ROOT

MODELS = load_models(ROOT / "config" / "models.yaml")
SITE_DIR = os.environ.get("ZORZO_SITE_DIR")
LANGS = ("en", "pt")
# Each provider's public name, as the texts write it: a provider the models config gains fails until named.
PUBLIC_NAMES = {"groq": "Groq", "google": "Google AI Studio", "openrouter": "OpenRouter"}
SECTION = {"en": "# Who answers the questions", "pt": "# Quem responde as perguntas"}
POST_PAID = {"en": "paid fallback on {}", "pt": "reserva paga no {}"}
FOOTER_PAID = {"en": "a paid model on {}", "pt": "um modelo pago no {}"}
# What Google may do with what its free tier receives (ADR 0017).
GOOGLE_USE = {
    "en": "Google may use what its free tier receives",
    "pt": "O Google pode usar o que o plano gratuito",
}


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _paid_providers() -> set[str]:
    return {entry.provider for name in STAGES for entry in MODELS.stage(name).chain if entry.paid}


def _post_section(lang: str) -> str:
    text = (CORPUS / f"how-the-site-works-{lang}.md").read_text()
    start = text.index(SECTION[lang])
    end = text.find("\n# ", start + 1)
    return _flat(text[start : end if end != -1 else None])


def _assert_names(text: str, paid: dict[str, str], lang: str) -> None:
    assert set(PUBLIC_NAMES) == set(MODELS.providers), "a provider of the models config has no public name"
    for provider in MODELS.providers:
        assert PUBLIC_NAMES[provider] in text, f"{provider} is not named"
    for provider in _paid_providers():
        assert paid[lang].format(PUBLIC_NAMES[provider]) in text, f"{provider} is not said to be paid"


@pytest.mark.parametrize("lang", LANGS)
def test_the_site_post_names_every_provider_of_the_models_config(lang: str) -> None:
    section = _post_section(lang)
    _assert_names(section, POST_PAID, lang)
    assert GOOGLE_USE[lang] in section


@pytest.mark.skipif(SITE_DIR is None, reason="ZORZO_SITE_DIR is not set")
@pytest.mark.parametrize("lang", LANGS)
def test_the_footer_names_every_provider_of_the_models_config(lang: str) -> None:
    strings = json.loads((Path(str(SITE_DIR)) / "src" / "i18n" / f"{lang}.json").read_text())
    _assert_names(_flat(strings["footer"]["privacy"]), FOOTER_PAID, lang)
