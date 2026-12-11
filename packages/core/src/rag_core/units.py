"""Unit conversions shared by the core and the apps."""

import time

MS_PER_S = 1000


def elapsed_ms(started: float) -> int:
    """Whole milliseconds since `started`, a `time.perf_counter()` reading."""
    return round((time.perf_counter() - started) * MS_PER_S)
