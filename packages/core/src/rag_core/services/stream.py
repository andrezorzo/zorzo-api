"""Stream primitives shared by every answer path (LLD "Stream events"): step events, the passages, the
search-only end and the end of a stream that hit a bug."""

import re
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from uuid import UUID

from rag_core.errors import DEFAULT_MESSAGE, ErrorCode
from rag_core.events import (
    ContactOption,
    Degraded,
    DegradedReason,
    Done,
    Error,
    Hit,
    Retrieval,
    Stage,
    StageName,
)
from rag_core.ports import SearchHit, TraceSink
from rag_core.units import elapsed_ms

# The passage excerpt a `retrieval` hit carries (F02-T12): about one sentence, a display value, so a code
# constant rather than a `limits.yaml` value (which would change `model_config_version`).
EXCERPT_CHARS = 160
EXCERPT_MARK = "..."  # ASCII, which NFKC leaves as it is: the stored excerpt matches the stream's
_WORD = re.compile(r"\S+")  # a run between the whitespace `str.split` splits on


@contextmanager
def stage(sink: TraceSink, name: StageName) -> Iterator[None]:
    """`stage` start, then end with its duration; a failure leaves the end out."""
    started = time.perf_counter()
    sink.record(Stage(name=name, status="start", ms=None))
    yield
    sink.record(Stage(name=name, status="end", ms=elapsed_ms(started)))


def excerpt(text: str) -> str:
    """At most `EXCERPT_CHARS` of `text`, whitespace runs as one space; a longer text is cut at its last space
    that leaves room for `EXCERPT_MARK`, or inside its first word when that alone is too long, and ends with
    the mark. Not `textwrap.shorten`, which returns only the mark for a long first word."""
    words: list[str] = []
    length = -1  # of the words joined with one space
    for word in _WORD.finditer(text):  # only until the cut is known, not the whole chunk
        words.append(word.group())
        length += len(words[-1]) + 1
        if length > EXCERPT_CHARS:
            break
    flat = " ".join(words)
    if len(flat) <= EXCERPT_CHARS:
        return flat
    room = EXCERPT_CHARS - len(EXCERPT_MARK)
    space = flat.rfind(" ", 0, room + 1)
    return flat[: space if space > 0 else room] + EXCERPT_MARK


def emit_retrieval(sink: TraceSink, hits: Sequence[SearchHit], corpus_version: int) -> None:
    sink.record(
        Retrieval(
            hits=[
                Hit(
                    id=h.id, title=h.title, score=h.score, similarity=h.similarity, excerpt=excerpt(h.content)
                )
                for h in hits
            ],
            corpus_version=corpus_version,
        )
    )


def emit_degraded(
    sink: TraceSink, hits: Sequence[SearchHit], corpus_version: int, reason: DegradedReason, shown: int
) -> None:
    """`degraded`, then its first `shown` passages; only `done` may follow."""
    sink.record(Degraded(mode="search_only", reason=reason))
    emit_retrieval(sink, hits[:shown], corpus_version)


def end_with_error(sink: TraceSink, trace_id: UUID, contact: Sequence[ContactOption] = ()) -> None:
    """The end of a stream that hit a bug: `error` then `done`, never an open stream."""
    code = ErrorCode.INTERNAL
    sink.record(Error(code=code.value, message=DEFAULT_MESSAGE[code]))
    sink.record(Done(trace_id=trace_id, outcome="error", cached=False, contact=list(contact)))
