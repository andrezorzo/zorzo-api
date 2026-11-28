"""API settings, validated at startup (LLD "Configuration")."""

import re
from urllib.parse import parse_qs, unquote, urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from rag_core.settings import ModelSettings, blank_is_unset

PUBLISHED_LOCAL_SEED = "local-salt-seed-change-me-0123456789"  # infra/.env.example, apps/api/AGENTS.md
PUBLISHED_LOCAL_DB_PASSWORD = "zorzo"  # POSTGRES_PASSWORD in infra/.env.example
PUBLISHED_LOCAL_CANARY = "local-canary-change-me-0123456789abcdef"  # infra/.env.example, apps/api/AGENTS.md
CANARY_MIN_CHARS = 32  # the canary is at least this long, and this many of them letters or digits
CANARY_PATTERN = re.compile(rf"[A-Za-z0-9_-]{{{CANARY_MIN_CHARS},}}")
_CANARY_SEPARATORS = re.compile(r"[-_]")


class ApiSettings(ModelSettings):
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=0, le=65535)
    # Secrets: required, never logged (LLD "Environment variables"). Locally, Turnstile's always-pass
    # test secret.
    turnstile_secret: SecretStr = Field(min_length=1)
    salt_seed: SecretStr = Field(min_length=32, description="Seed of the daily IP salt")
    # The marker in every system prompt: seeing it in an answer means the prompt leaked (LLD "Security").
    canary: SecretStr = Field(
        min_length=CANARY_MIN_CHARS, description=f"Letters, digits, - and _, {CANARY_MIN_CHARS} or more"
    )
    # Alerts (LLD "6.10 Alerts"): required in production; locally the alerter only logs.
    telegram_bot_token: SecretStr | None = None
    telegram_chat_id: SecretStr | None = None
    # LangSmith (LLD "Configuration"): a key turns it on; without one the API sends nothing. The endpoint is
    # LangSmith's own unless set (the tests point it at a fake).
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str | None = None
    langsmith_endpoint: str | None = None

    @field_validator("canary")
    @classmethod
    def _canary_format(cls, value: SecretStr) -> SecretStr:
        canary = value.get_secret_value()
        # `-` and `_` count toward the length but not toward being unguessable: a run of them is no marker.
        if not CANARY_PATTERN.fullmatch(canary) or len(_CANARY_SEPARATORS.sub("", canary)) < CANARY_MIN_CHARS:
            raise ValueError(
                f"CANARY must be {CANARY_MIN_CHARS} or more letters, digits, - or _, "
                f"with {CANARY_MIN_CHARS} or more of them letters or digits"
            )
        return value

    @field_validator(
        "telegram_bot_token",
        "telegram_chat_id",
        "langsmith_api_key",
        "langsmith_project",
        "langsmith_endpoint",
        mode="before",
    )
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        return blank_is_unset(value)

    def secret_values(self) -> list[str]:
        """Every secret value the app holds, for the trace redactor. A setting that adds a secret (such as
        the canary) adds it here."""
        secrets = [
            self.turnstile_secret,
            self.salt_seed,
            self.canary,
            self.openrouter_api_key,
            self.groq_api_key,
            self.nvidia_api_key,
            self.google_ai_api_key,
            self.telegram_bot_token,
            self.telegram_chat_id,
            self.langsmith_api_key,
        ]
        # The published local password is public, and would redact every "zorzo" of a local trace.
        passwords = [p for p in self._database_passwords() if p != PUBLISHED_LOCAL_DB_PASSWORD]
        return [*(s.get_secret_value() for s in secrets if s is not None), *passwords]

    def _database_passwords(self) -> list[str]:
        """The database password as `DATABASE_URL` writes it (percent-encoded) and as the database knows it,
        from the user info and from a `?password=` in the query."""
        parts = urlsplit(self.database_url)
        written = [parts.password] if parts.password else []
        written += [pair.partition("=")[2] for pair in parts.query.split("&") if pair.startswith("password=")]
        known = [unquote(w) for w in written] + parse_qs(parts.query).get("password", [])
        return [p for p in dict.fromkeys([*written, *known]) if p]

    @model_validator(mode="after")
    def _real_secrets_in_production(self) -> "ApiSettings":
        if self.app_env != "production":
            return self
        # Cloudflare's test secrets (1x…, 2x…, 3x…AA) would turn the bot check off or break it.
        if self.turnstile_secret.get_secret_value().endswith("0000000000000000000000000000000AA"):
            raise ValueError("TURNSTILE_SECRET is a Cloudflare test secret; production needs the real one")
        # The published local seed would let anyone with the repository reverse the hashed IPs.
        if self.salt_seed.get_secret_value().strip() == PUBLISHED_LOCAL_SEED:
            raise ValueError("SALT_SEED is the published local example; production needs its own secret")
        if self.canary.get_secret_value() == PUBLISHED_LOCAL_CANARY:
            raise ValueError("CANARY is the published local example; production needs its own secret")
        # The compose file's database password, published in the repository, is no password in production.
        if PUBLISHED_LOCAL_DB_PASSWORD in self._database_passwords():
            raise ValueError(
                "DATABASE_URL has the published local database password; production needs its own"
            )
        if not (self.telegram_bot_token and self.telegram_chat_id):
            raise ValueError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required in production (alerts)")
        return self
