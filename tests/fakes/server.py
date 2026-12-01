"""Serves a fake's `httpx` handler over real HTTP on 127.0.0.1, for clients the tests can't give a transport.

LiteLLM builds its own HTTP clients, so the fake provider runs as a small ASGI app on a local port, in a
thread with its own event loop (LLD "10. Development environment").
"""

import asyncio
import threading
import time
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
import uvicorn

Handler = Callable[[httpx.Request], Awaitable[httpx.Response]]
STARTUP_TIMEOUT_S = 10.0


class _App:
    def __init__(self, handler: Handler) -> None:
        self.handler = handler

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            return
        body = b""
        while True:
            message = await receive()
            body += message.get("body", b"")
            if not message.get("more_body"):
                break
        query = scope.get("query_string", b"").decode()
        url = f"http://fake{scope['path']}" + (f"?{query}" if query else "")
        headers = [(k.decode(), v.decode()) for k, v in scope["headers"]]
        response = await self.handler(httpx.Request(scope["method"], url, headers=headers, content=body))
        await send(
            {
                "type": "http.response.start",
                "status": response.status_code,
                "headers": [
                    (k.encode(), v.encode())
                    for k, v in response.headers.items()
                    if k.lower() not in ("content-length", "transfer-encoding")
                ],
            }
        )
        try:
            body = response.content  # built in memory (JSON)
        except httpx.ResponseNotRead:  # a generator (SSE): relayed as it comes
            try:
                async for chunk in response.aiter_raw():
                    await send({"type": "http.response.body", "body": chunk, "more_body": True})
            except httpx.ReadError:  # a scripted mid-stream break: drop the connection
                return
            body = b""
        await send({"type": "http.response.body", "body": body, "more_body": False})


class FakeServer:
    """`with FakeServer(handler) as base_url:` serves until the block ends."""

    def __init__(self, handler: Handler) -> None:
        # No graceful shutdown: a scripted hang would hold the test's teardown.
        config = uvicorn.Config(
            _App(handler),
            host="127.0.0.1",
            port=0,
            log_level="critical",
            lifespan="off",
            timeout_graceful_shutdown=0,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=lambda: asyncio.run(self._server.serve()), daemon=True)

    def __enter__(self) -> str:
        self._thread.start()
        deadline = time.monotonic() + STARTUP_TIMEOUT_S
        while not self._server.started:
            if time.monotonic() > deadline or not self._thread.is_alive():
                raise RuntimeError("fake server did not start")
            time.sleep(0.01)
        port = self._server.servers[0].sockets[0].getsockname()[1]
        return f"http://127.0.0.1:{port}"

    def __exit__(self, *exc: object) -> None:
        self._server.should_exit = self._server.force_exit = True
        self._thread.join(STARTUP_TIMEOUT_S)


_RUNNING: list[FakeServer] = []  # one registry of running fakes, stopped after each test


def start(server: FakeServer) -> str:
    """Start `server` until the test ends (`stop_all`, which the tests' autouse fixture calls); its URL."""
    url = server.__enter__()
    _RUNNING.append(server)
    return url


def stop_all() -> None:
    while _RUNNING:
        _RUNNING.pop().__exit__(None, None, None)
