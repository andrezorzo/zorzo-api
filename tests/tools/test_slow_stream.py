"""F05-T03 AC6's slow fake stream (`tools/slow_stream.py`), run here with short times.

The real check runs it in production with six events 25 s apart and `: ping` every 10 s between them (plan,
"The production checks"); what these tests hold is the frame sequence and that any request gets the stream.
"""

import json
import time
from datetime import UTC, datetime, timedelta

import httpx

from tools.slow_stream import frames, make_app

EVENTS = 3
GAP_S = 0.05
PING_S = 0.02  # two pings fit in each gap, then the event
TIMING_SLACK_S = 0.5  # what a loaded machine may add to a sleep, still far below the real gap


async def collect(events: int, gap: float, ping: float) -> list[tuple[float, str]]:
    started = time.monotonic()
    return [(time.monotonic() - started, frame) async for frame in frames(events, gap, ping)]


async def test_sends_each_event_a_gap_apart_with_pings_between() -> None:
    received = await collect(EVENTS, GAP_S, PING_S)

    kinds = ["ping" if frame == ": ping\n\n" else "event" for _, frame in received]
    assert kinds == ["ping", "ping", "event"] * EVENTS
    events = [(at, frame) for at, frame in received if frame != ": ping\n\n"]
    for n, (at, frame) in enumerate(events, start=1):
        assert at >= n * GAP_S  # never early: the gap is the point of the check
        assert at < n * GAP_S + TIMING_SLACK_S
        name, data = frame.removesuffix("\n\n").split("\n")
        assert name == "event: step"
        payload = json.loads(data.removeprefix("data: "))
        assert payload["n"] == n
        sent_at = datetime.fromisoformat(payload["sent_at"])
        assert sent_at.tzinfo == UTC
        assert abs(datetime.now(UTC) - sent_at) < timedelta(seconds=5)


async def test_a_gap_no_longer_than_the_ping_has_no_ping() -> None:
    received = await collect(2, PING_S, PING_S)

    assert [frame.startswith("event: step") for _, frame in received] == [True, True]


async def test_any_request_gets_the_stream() -> None:
    transport = httpx.ASGITransport(app=make_app(1, GAP_S, PING_S))
    async with httpx.AsyncClient(transport=transport, base_url="http://api:8000") as client:
        for method, path in (("POST", "/api/v1/ask"), ("GET", "/anything?x=1")):
            response = await client.request(method, path)
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            assert response.text.endswith("\n\n") and '"n": 1' in response.text
