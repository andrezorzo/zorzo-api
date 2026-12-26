"""Backup settings, validated at startup (LLD "Configuration"; F05-T04).

Only the backup writer's token: the ingest never holds it, and this job never holds the data writer's."""

from typing import Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from rag_core.settings import AlertSettings

HTTPS = "https"


class BackupSettings(AlertSettings):
    # The job loads no domain (AppSettings requires one for the apps that do).
    domain: str = ""
    r2_endpoint: str = Field(min_length=1)
    backup_bucket: str = Field(min_length=1)
    r2_backup_writer_access_key_id: SecretStr
    r2_backup_writer_secret_access_key: SecretStr

    @model_validator(mode="after")
    def _production(self) -> Self:
        # backup_failed and restore_failed must reach the owner, and the token never travels in clear.
        self.require_telegram_in_production("the backup's alerts")
        if self.app_env == "production" and urlsplit(self.r2_endpoint).scheme != HTTPS:
            raise ValueError("R2_ENDPOINT must be an https URL in production")
        return self
