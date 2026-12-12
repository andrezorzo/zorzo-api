"""The secret values the trace redactor is given (F01-T10 AC3), the canary's format, and a LangSmith key
needing its project."""

from pathlib import Path
from typing import Any, Literal

import pytest
from pydantic import ValidationError
from rag_api.settings import PUBLISHED_LOCAL_DB_PASSWORD
from rag_core.services.guard import CANARY_MIN_CHARS, new_canary
from rag_core.settings import ModelsFileSettings

from tests.conftest import PRODUCTION, api_settings

LOCAL_URL = "postgresql://zorzo:zorzo@localhost:5432/zorzo"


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


def test_test_settings_ignore_the_langsmith_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGSMITH_API_KEY", "ls-key-from-the-environment")
    monkeypatch.setenv("LANGSMITH_PROJECT", "project-from-the-environment")
    settings = api_settings("postgresql://localhost:5432/zorzo")
    assert settings.langsmith_api_key is None
    assert settings.langsmith_project is None
    assert settings.langsmith_endpoint is None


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
URL = "postgresql://localhost:5432/zorzo"
# PRODUCTION passes production's own checks, so a refusal there can only be LangSmith's.
ENVIRONMENTS = [pytest.param({"app_env": "local"}, id="local"), pytest.param(PRODUCTION, id="production")]


@pytest.mark.parametrize(
    "project", [pytest.param(None, id="unset"), pytest.param("", id="empty"), pytest.param("  ", id="blank")]
)
@pytest.mark.parametrize("environment", ENVIRONMENTS)
def test_a_langsmith_key_without_a_project_refuses_to_start(
    environment: dict[str, Any], project: str | None
) -> None:
    with pytest.raises(ValidationError, match="LANGSMITH_PROJECT must be set when LANGSMITH_API_KEY is set"):
        api_settings(URL, **environment, langsmith_api_key=LANGSMITH_KEY, langsmith_project=project)


@pytest.mark.parametrize(
    ("key", "project"),
    [
        pytest.param(LANGSMITH_KEY, LANGSMITH_PROJECT, id="key_and_project"),
        pytest.param(None, None, id="neither"),
        pytest.param(None, LANGSMITH_PROJECT, id="project_only"),
    ],
)
@pytest.mark.parametrize("environment", ENVIRONMENTS)
def test_langsmith_starts_with_a_key_and_its_project_or_without_a_key(
    environment: dict[str, Any], key: str | None, project: str | None
) -> None:
    settings = api_settings(URL, **environment, langsmith_api_key=key, langsmith_project=project)
    assert settings.langsmith_project == project


@pytest.mark.parametrize(
    ("app_env", "default"), [("production", "config/models.yaml"), ("local", "config/models.local.yaml")]
)
@pytest.mark.parametrize("blank", ["", "  "])
def test_a_blank_models_file_is_the_app_env_default(
    monkeypatch: pytest.MonkeyPatch, app_env: Literal["local", "production"], default: str, blank: str
) -> None:
    # F02-T27 AC3: as in the dashboard, a blank `MODELS_FILE` (compose's `${VAR:-}`) means unset.
    monkeypatch.setenv("MODELS_FILE", blank)
    settings = ModelsFileSettings(app_env=app_env, domain="zorzo", database_url=LOCAL_URL)
    assert settings.models_path == Path(default)
    monkeypatch.setenv("MODELS_FILE", "config/other.yaml")  # a set path still wins
    set_path = ModelsFileSettings(app_env=app_env, domain="zorzo", database_url=LOCAL_URL)
    assert set_path.models_path == Path("config/other.yaml")
