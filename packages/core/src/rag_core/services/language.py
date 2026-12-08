"""The local language detector's reading of a text, as the agent and the degraded modes use it (LLD "1. Code
structure", language detection)."""

import structlog

from rag_core.ports import LanguageDetector

log = structlog.get_logger()


def detected_language(detector: LanguageDetector, text: str, min_score: float) -> str | None:
    """The text's language by the local detector, or None when it can't tell, is below `min_score` or fails.
    In a degraded mode the cache lookup is then a miss and the search keeps a mirrored document by its best
    hit; in the agent, `route`'s language stands (LLD "6.3 Agent run", "Routing")."""
    try:
        return detector.detect(text, min_score)
    except Exception as exc:
        log.warning("language_detection_failed", error=type(exc).__name__)
        return None
