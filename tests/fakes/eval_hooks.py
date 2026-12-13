"""Hooks for the harness tests, copied as `sitecustomize.py` onto the eval command's path.

- Traces: with `RECORD_TRACES_FILE` set, the question of each trace the run builds in memory (never written
  otherwise) is appended to that file, one JSON string per line. Unset, it does nothing.
- Retry rounds (F02-T48): the test eval config waits nothing before a retry round (`retry_wait_s: 0`), where
  a deployed run waits `EVAL_RETRY_WAIT` times the round, which outlasts `BREAKER_COOLDOWN` and every
  `Retry-After` the fake provider sends. So each retry round starts, as it would deployed, with every entry's
  failure count and cooldown in the Router's breaker ended; otherwise the back-to-back attempts' failures
  would cool the answer entries and degrade a later attempt for the wrong reason. Always on.

As `sitecustomize`, it shadows any other `sitecustomize` on the path for the processes it reaches (none exists
in this environment). If it can't load, or records fewer traces than the run built, the file is missing or
short, and the test that reads it says so. A write failure inside the hook is not that: it propagates into
`redacted_trace`, and the eval run fails (`run.code != 0`)."""

import json
import os
from typing import Any

RECORD_TRACES_FILE = os.environ.get("RECORD_TRACES_FILE")
RETRY_ROUND = "eval_retry"  # the runner's log event at the start of each retry round, before its wait
# LiteLLM's breaker keys (`router_utils/cooldown_handlers.py`, `cooldown_cache.py`): an entry's failure count
# (`deployment:<id>:allowed_fails`, maybe with a suffix) and its cooldown (`deployment:<id>:cooldown`).
BREAKER_KEY_PREFIX = "deployment:"
FAILURE_COUNT_MARK, COOLDOWN_SUFFIX = ":allowed_fails", ":cooldown"

if RECORD_TRACES_FILE:
    from rag_core.ports import StoredTrace
    from rag_core.services import trace

    _build = trace.redacted_trace
    _recorded_to = RECORD_TRACES_FILE

    def _recording(*args: Any, **kwargs: Any) -> StoredTrace | None:
        built = _build(*args, **kwargs)
        if built is not None:
            with open(_recorded_to, "a", encoding="utf-8") as recorded:
                recorded.write(json.dumps(built.payload["question"]) + "\n")
        return built

    trace.redacted_trace = _recording  # before the runner imports it by name


# After the trace hook: the runner imports `redacted_trace` by name. The adapter before LiteLLM: it keeps
# LiteLLM's import from fetching the model cost map.
import rag_core.adapters.litellm_models  # noqa: E402, F401
from litellm.router import Router  # noqa: E402
from rag_core.evals import runner  # noqa: E402

_routers: list[Router] = []  # every Router the run builds: a short-lived process, so never released
_build_router = Router.__init__


def _tracked(self: Router, *args: Any, **kwargs: Any) -> None:
    _build_router(self, *args, **kwargs)
    _routers.append(self)


def _end_breaker_state() -> None:
    """End every entry's failure count and cooldown, as a deployed run's retry wait would have."""
    for router in _routers:
        for cache in (router.cache.in_memory_cache, router.cooldown_cache.in_memory_cache):
            for key in [k for k in cache.cache_dict if _breaker_key(k)]:
                cache.delete_cache(key)


def _breaker_key(key: str) -> bool:
    return key.startswith(BREAKER_KEY_PREFIX) and (FAILURE_COUNT_MARK in key or key.endswith(COOLDOWN_SUFFIX))


class _RetryRounds:
    """The runner's logger, ending the breaker state when a retry round starts."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner

    def info(self, event: str, *args: Any, **kwargs: Any) -> Any:
        if event == RETRY_ROUND:
            _end_breaker_state()
        return self._inner.info(event, *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


Router.__init__ = _tracked  # type: ignore[method-assign]
runner.log = _RetryRounds(runner.log)
