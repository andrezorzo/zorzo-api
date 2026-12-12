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
# Every provider's public name, as the texts write it, including one the models config doesn't hold (NVIDIA
# NIM, which the site overview once listed): a provider the config gains fails until named here, and a name
# whose provider the config doesn't hold must be gone from the texts.
PUBLIC_NAMES = {"groq": "Groq", "google": "Google AI Studio", "openrouter": "OpenRouter", "nvidia": "NVIDIA"}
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


def _assert_names(text: str, paid: str) -> None:
    """Every provider of the models config is named, and no other; the paid phrase is there for exactly the
    providers with a paid entry."""
    paid_providers = _paid_providers()
    for provider, name in PUBLIC_NAMES.items():
        held = provider in MODELS.providers
        assert (name in text) == held, f"{provider} is {'not ' if held else ''}named"
        is_paid = provider in paid_providers
        said = "not said" if is_paid else "said"
        assert (paid.format(name) in text) == is_paid, f"{provider} is {said} to be paid"


def test_every_provider_of_the_models_config_has_a_public_name() -> None:
    assert set(MODELS.providers) <= set(PUBLIC_NAMES)


@pytest.mark.parametrize("lang", LANGS)
def test_the_site_post_names_every_provider_of_the_models_config(lang: str) -> None:
    section = _post_section(lang)
    _assert_names(section, POST_PAID[lang])
    # What Google may do with what its free tier receives is said only while Google receives questions.
    assert (GOOGLE_USE[lang] in section) == ("google" in MODELS.providers)


@pytest.mark.skipif(SITE_DIR is None, reason="ZORZO_SITE_DIR is not set")
@pytest.mark.parametrize("lang", LANGS)
def test_the_footer_names_every_provider_of_the_models_config(lang: str) -> None:
    strings = json.loads((Path(str(SITE_DIR)) / "src" / "i18n" / f"{lang}.json").read_text())
    _assert_names(_flat(strings["footer"]["privacy"]), FOOTER_PAID[lang])
