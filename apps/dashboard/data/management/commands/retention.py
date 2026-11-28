"""`manage.py retention`: the nightly retention job (LLD "6.11 Retention", "7. Background processes")."""

from typing import Any, NoReturn

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from rag_dashboard.limits import LimitsError, read_limits

from data import retention

LIMITS_STEP = "limits"  # the failure row's step when the values can't be read


class Command(BaseCommand):
    help = "Delete every stored row past its retention window."

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            limits = read_limits(settings.LIMITS_FILE, retention.RETENTION_NAMES)
        except LimitsError as exc:
            # Nothing is deleted with a value missing.
            self._fail([retention.StepResult(LIMITS_STEP, 0, exc)], f"retention failed: {exc}", exc)
        results = retention.run(limits)
        for result in results:
            if result.error is None:
                self.stdout.write(f"{result.name}: {result.deleted} {result.unit}")
            else:
                self.stderr.write(f"{result.name}: failed ({type(result.error).__name__})")
        if any(result.error for result in results):
            self._fail(results, "retention failed")

    @staticmethod
    def _fail(results: list[retention.StepResult], message: str, cause: Exception | None = None) -> NoReturn:
        """The one exit of a failed run: a `log_events` row per failed step, then a non-zero exit."""
        retention.record_failures(results)
        raise CommandError(message) from cause
