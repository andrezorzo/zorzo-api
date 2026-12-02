"""`manage.py pull_snapshots`: the snapshot pull (LLD "7. Background processes"), run every
`SNAPSHOT_INTERVAL`."""

from typing import Any

from django.core.management.base import BaseCommand, CommandError

from data import snapshots


class Command(BaseCommand):
    help = "Pull each external source's figures into external_snapshots."

    def handle(self, *args: Any, **options: Any) -> None:
        results = snapshots.run()
        failures = [result for result in results if result.error is not None]
        for result in results:
            if result in failures:
                # The class only: an error's text could quote the request.
                self.stderr.write(f"{result.source}: failed ({type(result.error).__name__})")
            elif result.skipped:
                self.stdout.write(f"{result.source}: skipped (no key)")
            else:
                self.stdout.write(f"{result.source}: added")
        if failures:
            snapshots.record_failures(failures)
            raise CommandError("snapshot pull failed")
