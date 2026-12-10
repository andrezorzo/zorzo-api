"""F02-T01 review: the dashboard's `LOGGING` dict is accepted by `logging.config.dictConfig`.

The in-process setup (`bind_dashboard`) leaves Django's logging unconfigured so the session keeps its own, so a
config `dictConfig` rejects would otherwise fail only when the dashboard boots.
"""

import logging
import logging.config
from collections.abc import Iterator

import pytest

from tests.conftest import bind_dashboard

CONFIGURED_LOGGERS = ("", "httpx", "httpcore")  # the root and the loggers `LOGGING` sets


@pytest.fixture
def kept_logging() -> Iterator[None]:
    """What the config sets (levels), put back after the test."""
    levels = {name: logging.getLogger(name).level for name in CONFIGURED_LOGGERS}
    yield
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


def test_the_dashboards_logging_config_is_accepted_by_dictconfig(
    database_url: str, kept_logging: None
) -> None:
    bind_dashboard(database_url)
    from django.conf import settings

    logging.config.dictConfig(settings.LOGGING)  # raises on an unknown key, a bad level or a bad handler
