"""A hook for the harness tests, copied as `sitecustomize.py` onto the eval command's path: with
`RECORD_TRACES_FILE` set, the question of each trace the run builds in memory (never written otherwise) is
appended to that file, one JSON string per line. Unset, it does nothing."""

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
