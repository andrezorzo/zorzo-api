"""A hook for the harness tests, copied as `sitecustomize.py` onto the eval command's path: with
`RECORD_TRACES_FILE` set, the question of each trace the run builds in memory (never written otherwise) is
appended to that file, one JSON string per line. With `RECORD_PAUSES_FILE` set, each `asyncio.sleep` call is
appended to that file (its seconds, one per line), and still sleeps. Unset, each does nothing.

As `sitecustomize`, it shadows any other `sitecustomize` on the path for the processes it reaches (none exists
in this environment). If it can't load or record, the file is missing or short, and the test that reads it
says so."""

import json
import os
from typing import Any

RECORD_TRACES_FILE = os.environ.get("RECORD_TRACES_FILE")
RECORD_PAUSES_FILE = os.environ.get("RECORD_PAUSES_FILE")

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

if RECORD_PAUSES_FILE:
    import asyncio

    _sleep = asyncio.sleep
    _paused_to = RECORD_PAUSES_FILE

    async def _recording_sleep(delay: float, result: Any = None) -> Any:
        with open(_paused_to, "a", encoding="utf-8") as recorded:
            recorded.write(f"{delay}\n")
        return await _sleep(delay, result)

    asyncio.sleep = _recording_sleep  # the runner calls `asyncio.sleep` through the module
