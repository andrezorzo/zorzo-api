"""A hook for the harness tests, copied as `sitecustomize.py` onto the eval command's path: with
`RECORD_TRACES_FILE` set, the question of each trace the run builds in memory (never written otherwise) is
appended to that file, one JSON string per line. Unset, it does nothing.

As `sitecustomize`, it shadows any other `sitecustomize` on the path for the processes it reaches (none exists
in this environment). If it can't load, or records fewer traces than the run built, the file is missing or
short, and the test that reads it says so. A write failure inside the hook is not that: it propagates into
`redacted_trace`, and the eval run fails (`run.code != 0`)."""

import json
import os
from typing import Any

RECORD_TRACES_FILE = os.environ.get("RECORD_TRACES_FILE")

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
