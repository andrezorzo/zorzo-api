"""Settings every app shares, validated at startup (LLD "Configuration")."""

from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

HTTPS = "https"  # the only scheme an R2 endpoint may have in production


class AppSettings(BaseSettings):
    # hide_input_in_errors: a startup error must never print DATABASE_URL or another secret.
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)

    app_env: Literal["local", "production"] = "production"
    domain: str = Field(min_length=1, description="Name of the domain_<name> package to load (ADR 0011)")
    database_url: str = Field(min_length=1)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    limits_file: Path = Path("config/limits.yaml")
    # `fake` is deterministic and accepted only with APP_ENV=local (checked where adapters are built).
    embedder: Literal["ollama", "fake"] = "ollama"
    embed_model_tag: str = "bge-m3:567m"
    ollama_url: str = "http://localhost:11434"
    reranker: Literal["local", "fake"] = "local"
    # Resolved when settings are built, not at import, so an unusual HOME is a config error, not a crash.
    rerank_cache_dir: Path = Field(default_factory=lambda: Path.home() / ".cache" / "rag-rerank")
    # The L2 injection classifier; `fake` is deterministic and accepted only with APP_ENV=local.
    guard_classifier: Literal["prompt_guard", "fake"] = "prompt_guard"
    guard_cache_dir: Path = Field(default_factory=lambda: Path.home() / ".cache" / "rag-guard")

    @field_validator("database_url")
    @classmethod
    def _postgres_url(cls, value: str) -> str:
        parts = urlsplit(value)
        scheme = parts.scheme.split("+", 1)[0]  # postgresql+psycopg is fine
        has_host = bool(parts.hostname) or "host=" in parts.query  # host= in the query: Unix socket
        # A fragment means an unencoded '#' (usually in the password) cut the URL short.
        if scheme not in ("postgresql", "postgres") or not has_host or parts.fragment:
            raise ValueError("must be a postgresql://user:password@host:port/name URL, percent-encoded")
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _upper(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value


def require_https_r2_in_production(app_env: str, r2_endpoint: str | None) -> None:
    """Raises ValueError when production names an R2 endpoint that isn't `https`: an R2 token never travels in
    clear (F05-T04; the ingest and the backup job)."""
    if app_env == "production" and r2_endpoint and urlsplit(r2_endpoint).scheme != HTTPS:
        raise ValueError("R2_ENDPOINT must be an https URL in production")


def blank_is_unset(value: object) -> object:
    """Compose passes `${VAR:-}` as an empty string when the variable is unset."""
    return None if isinstance(value, str) and not value.strip() else value


class ModelsFileSettings(AppSettings):
    """The models config an app loads (LLD "Configuration")."""

    # Unset or blank: config/models.yaml, or config/models.local.yaml with APP_ENV=local.
    models_file: Path | None = None

    @field_validator("models_file", mode="before")
    @classmethod
    def _blank_models_file_is_unset(cls, value: object) -> object:
        return blank_is_unset(value)

    @property
    def models_path(self) -> Path:
        if self.models_file is not None:
            return self.models_file
        return Path("config/models.local.yaml" if self.app_env == "local" else "config/models.yaml")


class ModelSettings(ModelsFileSettings):
    """The models config and the provider keys of an app that calls models (the API, the eval command)."""

    # Required in production by the providers a chain uses (checked when they are built).
    openrouter_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    nvidia_api_key: SecretStr | None = None
    google_ai_api_key: SecretStr | None = None

    @field_validator(
        "openrouter_api_key", "groq_api_key", "nvidia_api_key", "google_ai_api_key", mode="before"
    )
    @classmethod
    def _blank_key_is_unset(cls, value: object) -> object:
        return blank_is_unset(value)

    def provider_keys(self) -> dict[str, str | None]:
        """Each provider key by its variable name, as the models config's `key_env` names it."""
        keys = {
            "OPENROUTER_API_KEY": self.openrouter_api_key,
            "GROQ_API_KEY": self.groq_api_key,
            "NVIDIA_API_KEY": self.nvidia_api_key,
            "GOOGLE_AI_API_KEY": self.google_ai_api_key,
        }
        return {name: key.get_secret_value() if key else None for name, key in keys.items()}


class AlertSettings(AppSettings):
    """The Telegram values of an app that sends alerts (LLD "6.10 Alerts"): the API, and the eval command's
    nightly mode. Each app decides when they are required; locally the alerter only logs."""

    telegram_bot_token: SecretStr | None = None
    telegram_chat_id: SecretStr | None = None

    @field_validator("telegram_bot_token", "telegram_chat_id", mode="before")
    @classmethod
    def _blank_telegram_is_unset(cls, value: object) -> object:
        return blank_is_unset(value)

    @property
    def telegram_ready(self) -> bool:
        """Both Telegram values are set."""
        return bool(self.telegram_bot_token and self.telegram_chat_id)

    def alert_secrets(self) -> list[str]:
        """The Telegram values that are set, for an app's redactor."""
        return [s.get_secret_value() for s in (self.telegram_bot_token, self.telegram_chat_id) if s]

    def require_telegram_in_production(self, why: str) -> None:
        """Raises ValueError, saying `why`, when production lacks a Telegram value: an alert must not go
        unheard."""
        if self.app_env == "production" and not self.telegram_ready:
            raise ValueError(f"TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required in production ({why})")
