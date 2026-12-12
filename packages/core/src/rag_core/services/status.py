"""The gateway state for the dashboard (F02-T07; LLD "6.6 Circuit breaker", "7. Background processes").

The API process keeps one row current (`gateway_states`): its gateway's `mode()` reason and active cooldowns,
the time it took them and the time after which the row no longer counts. A loop writes it every
`STATUS_REFRESH` and whenever the gateway's cooldowns change, one write at a time, each with the next
sequence of this process, so a late write never replaces a newer one. Only the API builds a reporter: an
eval run's gateway writes no state.
"""

import asyncio
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import structlog

from rag_core.background import BackgroundTasks
from rag_core.ports import GatewayStateRow, StatusStore, StoreUnavailableError
from rag_core.services.gateway import ModelGateway

log = structlog.get_logger()

# LLD "9. Values and configuration". The refresh is a quarter of `BREAKER_COOLDOWN`, so most default
# cooldowns are seen; the staleness limit is four missed refreshes, so one slow write never shows unknown.
STATUS_REFRESH_S = 15.0
STATUS_STALE_AFTER_S = 60.0


class StatusReporter:
    def __init__(
        self,
        gateway: ModelGateway,
        store: StatusStore,
        models_sha256: str,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        refresh_s: float = STATUS_REFRESH_S,
        stale_after_s: float = STATUS_STALE_AFTER_S,
    ) -> None:
        self.gateway = gateway
        self.store = store
        self.models_sha256 = models_sha256
        self.clock = clock
        self.refresh_s = refresh_s
        self.stale_after = timedelta(seconds=stale_after_s)
        self.process_id = uuid.uuid4()
        self._seq = 0
        self._loop = BackgroundTasks()
        self._task: asyncio.Task[None] | None = None
        self._writing = False
        self._stopping = False

    async def take(self) -> GatewayStateRow:
        """The gateway's state now, with this process's next sequence. `mode()` re-reads the Router's
        cooldowns and today's budget row, and runs the alert checks; it may raise `StoreUnavailableError`."""
        reason = await self.gateway.mode()
        cooldowns = tuple(self.gateway.cooldowns())
        # What this state holds is no change to report again. A question's look that overlaps `mode()`'s and
        # ends first may be replaced by this older one (`_note_cooldowns` keeps the last writer's); its change
        # then waits for the next refresh.
        self.gateway.cooldowns_changed.clear()
        taken_at = self.clock()
        self._seq += 1
        return GatewayStateRow(
            process_id=self.process_id,
            seq=self._seq,
            taken_at=taken_at,
            fresh_until=taken_at + self.stale_after,
            mode="normal" if reason is None else "degraded",
            reason=reason,
            cooldowns=cooldowns,
            models_sha256=self.models_sha256,
        )

    async def report(self) -> bool:
        """Take the state and write it; False when it failed, logged and skipped: the row going stale is the
        page's signal."""
        try:
            await self.store.write(await self.take())
        except StoreUnavailableError as exc:
            log.warning("gateway_state_not_written", error=str(exc))
            return False
        return True

    def start(self) -> None:
        self._task = self._loop.spawn(self._run())

    async def stop(self, timeout: float) -> None:
        """At shutdown, with no last write: an idle loop is cancelled at once; a write in flight gets
        `timeout` to end, then is cancelled."""
        self._stopping = True
        if self._task is not None and not self._writing:
            self._task.cancel()
        await self._loop.drain(timeout)

    async def _run(self) -> None:
        while not self._stopping:
            self._writing = True
            written = False
            try:
                written = await self.report()
            except Exception as exc:  # a bug in one take must not end the loop; only a cancel does
                # By type only: an error's text may quote a provider's reply or a query.
                log.error("gateway_state_failed", error=type(exc).__name__)
            finally:
                self._writing = False
            if not written:
                # A report that didn't write (its take or its write failed) may leave the change set: the next
                # try waits a whole refresh instead of spinning on it. A change noted during a failed write
                # waits too, never lost: the timed refresh's take reads every cooldown.
                self.gateway.cooldowns_changed.clear()
            if self._stopping:
                return
            try:
                async with asyncio.timeout(self.refresh_s):
                    await self.gateway.cooldowns_changed.wait()
            except TimeoutError:
                pass
