"""Eval settings, validated at startup (LLD "Configuration")."""

from pathlib import Path

from rag_core.settings import ModelSettings


class EvalSettings(ModelSettings):
    # The models config is the API's by default (`MODELS_FILE`); `--models` overrides it (a paid mirror).
    evals_file: Path = Path("config/evals.yaml")

    def secret_values(self) -> list[str]:
        """The provider keys, for the redactor of what a remembered turn stores."""
        return [v for v in self.provider_keys().values() if v]
