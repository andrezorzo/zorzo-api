"""The secret values the trace redactor is given (F01-T10 AC3), the canary's format, and a LangSmith key
needing its project."""

from typing import Any

import pytest
from pydantic import ValidationError
from rag_api.settings import PUBLISHED_LOCAL_DB_PASSWORD
from rag_core.services.guard import CANARY_MIN_CHARS, new_canary

from tests.conftest import api_settings


def test_the_database_password_is_one_of_the_secret_values() -> None:
    settings = api_settings("postgresql://zorzo:p%40ss-word-123@localhost:5432/zorzo")
    secrets = settings.secret_values()
    assert (
        "p%40ss-word-123" in secrets and "p@ss-word-123" in secrets
    )  # as written, and as the database knows it
    assert settings.salt_seed.get_secret_value() in secrets


def test_a_url_without_a_password_adds_none() -> None:
    assert "" not in api_settings("postgresql://localhost:5432/zorzo").secret_values()


def test_the_database_password_in_the_query_string_is_one_of_the_secret_values() -> None:
    settings = api_settings("postgresql://localhost:5432/zorzo?sslmode=require&password=q%40ss-word-456")
    secrets = settings.secret_values()
    assert (
        "q%40ss-word-456" in secrets and "q@ss-word-456" in secrets
    )  # as written, and as the database knows it


def test_both_forms_are_secret_values_when_the_url_has_both() -> None:
    settings = api_settings("postgresql://zorzo:user-info-pass@localhost:5432/zorzo?password=query-pass")
    assert {"user-info-pass", "query-pass"} <= set(settings.secret_values())


def test_the_published_local_password_is_not_a_secret_value() -> None:
    settings = api_settings(f"postgresql://zorzo:{PUBLISHED_LOCAL_DB_PASSWORD}@localhost:5432/zorzo")
    assert (
        PUBLISHED_LOCAL_DB_PASSWORD not in settings.secret_values()
    )  # public: it would redact every "zorzo"


def test_the_canary_needs_its_minimum_of_letters_or_digits() -> None:
    enough = "a1" * (CANARY_MIN_CHARS // 2)
    assert api_settings("postgresql://localhost/zorzo", canary=enough).canary.get_secret_value() == enough
    assert api_settings("postgresql://localhost/zorzo", canary=f"-{enough}_").canary  # separators may add
    for bad in (enough[1:] + "-", enough[1:] + "_" * CANARY_MIN_CHARS, f"{enough}!", f"{enough[1:]}é"):
        with pytest.raises(ValidationError, match="CANARY"):
            api_settings("postgresql://localhost/zorzo", canary=bad)


def test_a_generated_canary_is_fresh_and_in_the_accepted_format() -> None:
    canary = new_canary()
    assert api_settings("postgresql://localhost/zorzo", canary=canary).canary.get_secret_value() == canary
    assert canary != new_canary()


LANGSMITH_KEY = "lsv2_pt_" + "fedcba9876543210" * 2  # never a real key
LANGSMITH_PROJECT = "zorzo-dev-br-test"
# Production's own secret checks pass, so the refusal can only be LangSmith's.
LOCAL: dict[str, Any] = {"app_env": "local"}
PRODUCTION: dict[str, Any] = {
    "app_env": "production",
    "turnstile_secret": "0x4AAAAAAAreal-looking-secret",
    "salt_seed": "a-production-seed-that-is-long-enough",
    "canary": "a-production-canary-that-is-long-enough-0123",
    "telegram_bot_token": "123:abc",
    "telegram_chat_id": "42",
}


@pytest.mark.parametrize("project", [None, "", "  "], ids=["unset", "empty", "blank"])
@pytest.mark.parametrize("environment", [LOCAL, PRODUCTION], ids=["local", "production"])
def test_a_langsmith_key_without_a_project_refuses_to_start(
    environment: dict[str, Any], project: str | None
) -> None:
    with pytest.raises(ValidationError, match="LANGSMITH_PROJECT must be set when LANGSMITH_API_KEY is set"):
        api_settings(
            "postgresql://localhost:5432/zorzo",
            **environment,
            langsmith_api_key=LANGSMITH_KEY,
            langsmith_project=project,
        )


def test_the_production_settings_above_start_with_a_key_and_its_project() -> None:
    settings = api_settings(
        "postgresql://localhost:5432/zorzo",
        **PRODUCTION,
        langsmith_api_key=LANGSMITH_KEY,
        langsmith_project=LANGSMITH_PROJECT,
    )
    assert settings.langsmith_project == LANGSMITH_PROJECT


@pytest.mark.parametrize(
    ("key", "project"),
    [(LANGSMITH_KEY, LANGSMITH_PROJECT), (None, None), (None, LANGSMITH_PROJECT)],
    ids=["key_and_project", "neither", "project_only"],
)
def test_langsmith_starts_with_a_key_and_its_project_or_without_a_key(
    key: str | None, project: str | None
) -> None:
    settings = api_settings(
        "postgresql://localhost:5432/zorzo", langsmith_api_key=key, langsmith_project=project
    )
    assert settings.langsmith_project == project
