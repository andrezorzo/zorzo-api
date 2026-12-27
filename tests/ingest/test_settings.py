"""F05-T04: the publisher settings of the ingest (LLD "2. Components and dependencies", DataPublisher).

A production ingest can never publish to a folder nobody serves, nor send the data writer's token over plain
HTTP; the R2 publisher starts only with its four values."""

import pytest
from pydantic import ValidationError
from rag_ingest.settings import IngestSettings

BASE = {"domain": "zorzo", "database_url": "postgresql://zorzo:secret@localhost:5432/zorzo"}
R2 = {
    "data_publisher": "r2",
    "r2_endpoint": "https://account.r2.cloudflarestorage.com",
    "data_bucket": "zorzo-data",
    "r2_data_writer_access_key_id": "key-id",
    "r2_data_writer_secret_access_key": "key-secret",
}
R2_VARIABLES = (
    "R2_ENDPOINT",
    "DATA_BUCKET",
    "R2_DATA_WRITER_ACCESS_KEY_ID",
    "R2_DATA_WRITER_SECRET_ACCESS_KEY",
)


@pytest.fixture(autouse=True)
def _no_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only what a test passes: a sourced env file's values never reach these settings."""
    for name in ("APP_ENV", "DATA_PUBLISHER", *R2_VARIABLES):
        monkeypatch.delenv(name, raising=False)


def settings(**values: object) -> IngestSettings:
    return IngestSettings(**{**BASE, **values})  # type: ignore[arg-type]


def test_production_refuses_the_local_publisher() -> None:
    with pytest.raises(ValidationError, match="DATA_PUBLISHER must be r2 in production"):
        settings(app_env="production")
    with pytest.raises(ValidationError, match="DATA_PUBLISHER must be r2 in production"):
        settings(app_env="production", data_publisher="local")

    assert settings(app_env="production", **R2).data_publisher == "r2"
    assert settings(app_env="local").data_publisher == "local"  # the default, locally


@pytest.mark.parametrize("unset", list(R2)[1:])
@pytest.mark.parametrize("blank", [None, "", "  "])
def test_the_r2_publisher_needs_its_four_settings(unset: str, blank: str | None) -> None:
    values = {**R2, unset: blank} if blank is not None else {k: v for k, v in R2.items() if k != unset}

    with pytest.raises(ValidationError, match=f"DATA_PUBLISHER=r2 needs {unset.upper()}") as refused:
        settings(app_env="local", **values)
    assert "key-secret" not in str(refused.value)  # a startup error never prints a secret
    assert settings(app_env="local", **R2).data_bucket == "zorzo-data"


@pytest.mark.parametrize(
    "endpoint", ["http://account.r2.cloudflarestorage.com", "account.r2.cloudflarestorage.com"]
)
def test_production_refuses_an_http_endpoint(endpoint: str) -> None:
    with pytest.raises(ValidationError, match="R2_ENDPOINT must be an https URL in production"):
        settings(app_env="production", **{**R2, "r2_endpoint": endpoint})

    assert settings(app_env="local", **{**R2, "r2_endpoint": "http://127.0.0.1:9000"}).r2_endpoint  # tests
