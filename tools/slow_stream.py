"""A slow fake event stream for F05-T03's stream check (AC6): it stands in for the API behind the Tunnel.

Any request answers `200 text/event-stream`, then EVENTS `event: step` frames, each a gap after the last,
with only `: ping` comments in between, so the check sees whether the edge holds a quiet stream open and
passes each event on as it is written. Each event's data carries the time it was written (`sent_at`, UTC).

Run with the API image's uvicorn, as the production compose's `slow-stream` service does:
`python tools/slow_stream.py [--gap 25] [--ping 10]`.
"""

import argparse
import asyncio
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import uvicorn
from starlette.responses import StreamingResponse
from starlette.types import ASGIApp, Receive, Scope, Send

EVENTS = 6
GAP_S = 25.0  # longer than the API's PING_INTERVAL, so only pings keep the stream alive between events
PING_S = 10.0  # the API's PING_INTERVAL (`limits.yaml`)
HOST = "0.0.0.0"  # the compose network only: the service publishes no port
PORT = 8000  # the API's, so `cloudflared`'s `http://api:8000` reaches the fake
PING = ": ping\n\n"


async def frames(events: int, gap: float, ping: float) -> AsyncIterator[str]:
    """Each event a `gap` after the one before (the first a `gap` after the start), pinging every `ping`."""
    for n in range(1, events + 1):
        remaining = gap
        while remaining > ping:
            await asyncio.sleep(ping)
            remaining -= ping
            yield PING
        await asyncio.sleep(remaining)
        data = json.dumps({"n": n, "sent_at": datetime.now(UTC).isoformat(timespec="milliseconds")})
        yield f"event: step\ndata: {data}\n\n"


def make_app(events: int, gap: float, ping: float) -> ASGIApp:
    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return  # no lifespan: uvicorn runs it with lifespan off
        response = StreamingResponse(
            frames(events, gap, ping), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )
        await response(scope, receive, send)

    return app


app = make_app(EVENTS, GAP_S, PING_S)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gap", type=float, default=GAP_S, help="seconds between events")
    parser.add_argument("--ping", type=float, default=PING_S, help="seconds between pings within a gap")
    args = parser.parse_args()
    if args.gap <= 0 or args.ping <= 0:
        parser.error("--gap and --ping must be above zero")
    uvicorn.run(make_app(EVENTS, args.gap, args.ping), host=HOST, port=PORT, lifespan="off")


if __name__ == "__main__":
    main()
