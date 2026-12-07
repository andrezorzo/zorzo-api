"""Eval settings, validated at startup (LLD "Configuration")."""

from pathlib import Path

from rag_core.settings import AlertSettings, ModelSettings


class EvalSettings(ModelSettings, AlertSettings):
    # The models config is the API's by default (`MODELS_FILE`); `--models` overrides it (a paid mirror).
    evals_file: Path = Path("config/evals.yaml")
    # The Telegram values (`AlertSettings`) are required only by `--nightly` with APP_ENV=production, which
    # the command checks before any database or model call.

    def secret_values(self) -> list[str]:
        """The provider keys and the Telegram values, for the redactor of what a remembered turn stores."""
        telegram = [s.get_secret_value() for s in (self.telegram_bot_token, self.telegram_chat_id) if s]
        return [*(v for v in self.provider_keys().values() if v), *telegram]
