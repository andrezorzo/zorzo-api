"""Ingest settings, validated at startup (LLD "Configuration")."""

from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator, model_validator
from rag_core.settings import ModelsFileSettings, blank_is_unset

HTTPS = "https"


class IngestSettings(ModelsFileSettings):
    # The models file (`MODELS_FILE`) is the API's: a gated activation compares its version with the run's.
    data_dir: Path = Path("var/data")
    gitleaks_binary: str = "gitleaks"
    # The eval config, for `JUDGE_AGREEMENT_MIN` at activation (LLD "6.1 Corpus version").
    evals_file: Path = Path("config/evals.yaml")
    # Where the published data goes (LLD "2. Components and dependencies", DataPublisher): `local` writes
    # `data_dir`, `r2` the data bucket with the data writer's token, which needs all four values below.
    data_publisher: Literal["local", "r2"] = "local"
    r2_endpoint: str | None = None
    data_bucket: str | None = None
    r2_data_writer_access_key_id: SecretStr | None = None
    r2_data_writer_secret_access_key: SecretStr | None = None

    @field_validator(
        "r2_endpoint",
        "data_bucket",
        "r2_data_writer_access_key_id",
        "r2_data_writer_secret_access_key",
        mode="before",
    )
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        return blank_is_unset(value)

    @model_validator(mode="after")
    def _publisher(self) -> Self:
        # A production ingest can never publish to a folder nobody serves, nor send the token in clear.
        if self.app_env == "production" and self.data_publisher != "r2":
            raise ValueError("DATA_PUBLISHER must be r2 in production")
        if self.data_publisher == "r2":
            missing = [
                name.upper()
                for name in (
                    "r2_endpoint",
                    "data_bucket",
                    "r2_data_writer_access_key_id",
                    "r2_data_writer_secret_access_key",
                )
                if getattr(self, name) is None
            ]
            if missing:
                raise ValueError(f"DATA_PUBLISHER=r2 needs {', '.join(missing)}")
        if self.app_env == "production" and self.r2_endpoint and urlsplit(self.r2_endpoint).scheme != HTTPS:
            raise ValueError("R2_ENDPOINT must be an https URL in production")
        return self
