"""The secret values the trace redactor is given (F01-T10 AC3), and the canary's format."""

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
