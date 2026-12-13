"""The local language detector's reading of a text, as the agent and the degraded modes use it (LLD "1. Code
structure", language detection)."""

from collections.abc import Collection, Sequence
from typing import TypeGuard

import structlog

from rag_core.ports import LanguageDetector

log = structlog.get_logger()


def answer_language(language: str | None, languages: Sequence[str]) -> str:
    """The language an answer is written in, and a search keeps a mirrored document in: `language` (the
    route's, or the detected one) when the domain declares it, else the default (the first of `languages`)."""
    return language if language is not None and language in languages else languages[0]


def other_domain_language(read: str | None, language: str, languages: Collection[str]) -> TypeGuard[str]:
    """Whether `read` is one of the domain's `languages` other than the answer `language`: what the language
    check (and verify's partial claim check) acts on. A language outside the domain never counts (a short
    Portuguese claim reads as Spanish), nor a reading below the threshold (None)."""
    return read != language and read in languages


def detected_language(detector: LanguageDetector, text: str, min_score: float) -> str | None:
    """The text's language by the local detector, or None when it can't tell, is below `min_score` or fails.
    In a degraded mode the cache lookup is then a miss and the search keeps a mirrored document by its best
    hit; in the agent, `route`'s language stands (LLD "6.3 Agent run", "Routing")."""
    try:
        return detector.detect(text, min_score)
    except Exception as exc:
        log.warning("language_detection_failed", error=type(exc).__name__)
        return None
