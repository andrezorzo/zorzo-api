"""Eval settings, validated at startup (LLD "Configuration")."""

from pathlib import Path

from pydantic import SecretStr, field_validator
from rag_core.settings import AppSettings


class EvalSettings(AppSettings):
    # Models config; unset: the API's default, config/models.yaml, or config/models.local.yaml with
    # APP_ENV=local. `--models` overrides both (a paid mirror of the same models).
    models_file: Path | None = None
    evals_file: Path = Path("config/evals.yaml")
    # Model providers, as the API reads them; required in production by the providers a chain uses.
    openrouter_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    nvidia_api_key: SecretStr | None = None
    google_ai_api_key: SecretStr | None = None

    @field_validator(
        "openrouter_api_key", "groq_api_key", "nvidia_api_key", "google_ai_api_key", mode="before"
    )
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def models_path(self) -> Path:
        if self.models_file is not None:
            return self.models_file
        return Path("config/models.local.yaml" if self.app_env == "local" else "config/models.yaml")

    def provider_keys(self) -> dict[str, str | None]:
        """Each provider key by its variable name, as the models config's `key_env` names it."""
        keys = {
            "OPENROUTER_API_KEY": self.openrouter_api_key,
            "GROQ_API_KEY": self.groq_api_key,
            "NVIDIA_API_KEY": self.nvidia_api_key,
            "GOOGLE_AI_API_KEY": self.google_ai_api_key,
        }
        return {name: key.get_secret_value() if key else None for name, key in keys.items()}

    def secret_values(self) -> list[str]:
        """The provider keys, for the redactor of what a remembered turn stores."""
        return [v for v in self.provider_keys().values() if v]
