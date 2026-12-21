"""A stand-in for OpenRouter's OpenAI-compatible API, served on a local port (`serve`), since LiteLLM builds
its own HTTP clients.

Scripted per model: each model has a queue of behaviors, consumed one per request; an empty queue answers
normally. A request with an output schema reads first the queue of that schema's title (`script_schema`), so
steps sharing a model (route, assess, reformulate) get their own replies. It records every request (path,
model, body), so a test can assert which chain entries were called.

- chat completions, as JSON or SSE (`stream: true`), with usage;
- `/rerank`, scoring the documents in their given order unless `rerank_scores` says otherwise;
- failures: "rate_limited" (429 with `Retry-After` 30 s; "rate_limited_briefly", 1 s), "error" (500),
  "bad_gateway" (502), "unavailable" (503), "bad_request" (400), "unauthorized" (401), "payment_required"
  (402), "moderated" (403, echoing the input), "hang", "malformed" (a 200 that isn't the expected JSON),
  "error_choice" (a 200 whose choice says the model failed), "context_too_long" (400), "no_text" (a stream
  that ends with no text), "stall_after_headers" (a stream that opens and never sends a frame),
  "break_after_first_token" (a stream that dies mid-way), "json_validate_failed" (Groq's 400 for a reply
  that didn't validate against the schema, its `message` and `failed_generation` quoting the last message);
- `ErrorBody(status, error)` for a failure with a given error object (`{"error": error}`);
- `Reply(...)` for a given text, token counts or reported cost;
- a request no script or responder covers answers the default text: a fixture that wants another reply
  for a schema title registers it with `respond` (`build_app` does it for the tool step's `ToolCalls`,
  whose default is "done", no call);
- `respond(key, fn)`: when a request's queues are empty, `fn(body)` picks its behavior, by schema title first,
  then by model, so a long run (an eval run) is scripted by what each request asks, not by its order.
"""

import asyncio
import json
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Any

import httpx

from tests.fakes.server import FakeServer, start

DEFAULT_TEXT = "Hello from the fake model"
TOOL_CALLS_TITLE = "ToolCalls"  # the tool step's output schema
DONE_CALLS = '{"calls": []}'
GEN_ID = "gen-1"
CREATED = 1_700_000_000
RETRY_AFTER_S, BRIEF_RETRY_AFTER_S = 30, 1  # the `Retry-After` of "rate_limited" and "rate_limited_briefly"
# Fields OpenRouter sends on every streamed frame (LiteLLM reads them).
FRAME_FIELDS = {"id": GEN_ID, "object": "chat.completion.chunk", "created": CREATED, "model": "fake"}
# Failures answered with an error status: 500 and 502 may come after the model ran, 503 and 400 before.
STATUS = {
    "error": 500,
    "bad_gateway": 502,
    "unavailable": 503,
    "bad_request": 400,
    "unauthorized": 401,
    "payment_required": 402,
}


@dataclass(frozen=True)
class Reply:
    text: str = DEFAULT_TEXT
    tokens_in: int = 100
    tokens_out: int = 20
    cost: float | None = None  # what OpenRouter reports it billed (`usage.cost`)
    provider: str | None = None  # the serving provider's name, top level of the reply, when set

    def usage(self) -> dict[str, Any]:
        usage: dict[str, Any] = {"prompt_tokens": self.tokens_in, "completion_tokens": self.tokens_out}
        return usage if self.cost is None else {**usage, "cost": self.cost}


@dataclass(frozen=True)
class ErrorBody:
    status: int
    error: dict[str, Any]


Behavior = str | Reply | ErrorBody


@dataclass(frozen=True)
class Recorded:
    path: str
    model: str
    body: dict[str, Any]


class FakeOpenRouter:
    def __init__(self) -> None:
        self._server: FakeServer | None = None
        self._base = ""
        self.scripts: dict[str, deque[Behavior]] = defaultdict(deque)
        self.schema_scripts: dict[str, deque[Behavior]] = defaultdict(deque)
        self.requests: list[Recorded] = []
        self.responders: dict[str, Callable[[dict[str, Any]], Behavior]] = {}
        # By default the documents keep their order; a test sets another ranking.
        self.rerank_scores: Callable[[list[str]], list[float]] = lambda docs: [
            float(len(docs) - i) for i in range(len(docs))
        ]

    def script(self, model: str, *behaviors: Behavior) -> None:
        self.scripts[model].extend(behaviors)

    def always(self, model: str, behavior: Behavior, times: int = 1000) -> None:
        self.script(model, *([behavior] * times))

    def script_schema(self, title: str, *behaviors: Behavior) -> None:
        """Replies to requests whose output schema has this title (the Pydantic model's name)."""
        self.schema_scripts[title].extend(behaviors)

    def respond(self, key: str, responder: Callable[[dict[str, Any]], Behavior]) -> None:
        """Answers requests of this schema title or model, once their queues are empty, with
        `responder(body)`."""
        self.responders[key] = responder

    def models_called(self) -> list[str]:
        return [r.model for r in self.requests]

    async def handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        path = request.url.path.removeprefix("/api/v1")
        model = body.get("model", "")
        self.requests.append(Recorded(path, model, body))
        title = body.get("response_format", {}).get("json_schema", {}).get("schema", {}).get("title")
        queue = self.schema_scripts[title] if title and self.schema_scripts[title] else self.scripts[model]
        responder = self.responders.get(title or "") or self.responders.get(model)
        behavior: Behavior = queue.popleft() if queue else responder(body) if responder else Reply()
        if behavior in ("rate_limited", "rate_limited_briefly"):
            retry_after = str(RETRY_AFTER_S if behavior == "rate_limited" else BRIEF_RETRY_AFTER_S)
            return httpx.Response(429, headers={"Retry-After": retry_after}, json={"error": {"code": 429}})
        if isinstance(behavior, str) and behavior in STATUS:
            return httpx.Response(STATUS[behavior], json={"error": {"code": STATUS[behavior]}})
        if behavior == "hang":
            await asyncio.sleep(60)
        if behavior == "moderated":  # a 403 that echoes the flagged input, as moderation answers do
            flagged = body.get("messages", [{}])[-1].get("content", "")
            return httpx.Response(403, json={"error": {"code": 403, "metadata": {"flagged_input": flagged}}})
        if behavior == "malformed":
            return httpx.Response(200, text="<html>")
        if behavior == "error_choice":  # the upstream model died mid-answer: a 200 with an error choice
            choice = {
                "index": 0,
                "message": {"role": "assistant", "content": "half an"},
                "finish_reason": "error",
            }
            return httpx.Response(200, json={"id": GEN_ID, "object": "chat.completion", "created": CREATED,
                                             "model": model, "choices": [choice]})  # fmt: skip
        if isinstance(behavior, ErrorBody):
            return httpx.Response(behavior.status, json={"error": behavior.error})
        if behavior == "json_validate_failed":
            return httpx.Response(400, json={"error": _groq_validation_error(body)})
        if behavior == "context_too_long":
            message = "This endpoint's maximum context length is 8192 tokens."
            return httpx.Response(400, json={"error": {"code": 400, "message": message}})
        reply = behavior if isinstance(behavior, Reply) else Reply()
        if path == "/rerank":
            return self._rerank(body, reply)
        if body.get("stream"):
            return self._stream(reply, behavior)
        payload: dict[str, Any] = {
            "id": GEN_ID,
            "object": "chat.completion",
            "created": CREATED,
            "model": model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": reply.text}}],
            "usage": reply.usage(),
        }
        if reply.provider is not None:
            payload["provider"] = reply.provider
        return httpx.Response(200, json=payload)

    def _rerank(self, body: dict[str, Any], reply: Reply) -> httpx.Response:
        scores = self.rerank_scores(body["documents"])
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[: body.get("top_n")]
        results = [
            {"index": i, "relevance_score": scores[i], "document": {"text": body["documents"][i]}}
            for i in ranked
        ]
        return httpx.Response(
            200,
            json={"model": body["model"], "results": results, "usage": {"total_tokens": 10, "cost": 0}},
        )

    def _stream(self, reply: Reply, behavior: Behavior) -> httpx.Response:
        async def frames() -> AsyncIterator[bytes]:
            yield b": OPENROUTER PROCESSING\n\n"
            if behavior == "stall_after_headers":  # the 200 and its headers, then nothing
                await asyncio.sleep(60)
                return
            if behavior == "no_text":  # a role frame, its usage, then the end
                yield _frame({"role": "assistant"})
                yield _data({"choices": [], "usage": {"prompt_tokens": 800, "completion_tokens": 0}})
                yield b"data: [DONE]\n\n"
                return
            for n, word in enumerate(reply.text.split(" ")):
                yield _frame({"content": word if n == 0 else " " + word})
                if behavior == "break_after_first_token":
                    raise httpx.ReadError("connection reset")
            yield _data({"choices": [], "usage": reply.usage()})
            yield b"data: [DONE]\n\n"

        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=frames())

    def serve(self) -> str:
        """Start serving (once) and return the base URL a provider config uses (`…/api/v1`). Stopped by
        `stop_all`, which the tests' autouse fixture calls."""
        if self._server is None:
            self._server = FakeServer(self.handle)
            self._base = start(self._server)
        return f"{self._base}/api/v1"


def default_tool_step(fake: FakeOpenRouter) -> None:
    """The tool step's reply when nothing is scripted: done, so a tool intent runs it with no call."""
    fake.responders.setdefault(TOOL_CALLS_TITLE, lambda body: Reply(DONE_CALLS))


def _groq_validation_error(body: dict[str, Any]) -> dict[str, Any]:
    """Groq's error object for a reply that didn't validate, quoting what was asked, as model output can."""
    asked = body.get("messages", [{}])[-1].get("content", "")
    return {
        "message": f"Failed to generate JSON for: {asked}. See 'failed_generation' for more details.",
        "type": "invalid_request_error",
        "code": "json_validate_failed",
        "failed_generation": f'{{"calls": [{{"tool": "search_corpus", "argument": "{asked}"',
    }


def _data(payload: dict[str, Any]) -> bytes:
    return f"data: {json.dumps({**FRAME_FIELDS, **payload})}\n\n".encode()


def _frame(delta: dict[str, str]) -> bytes:
    return _data({"choices": [{"index": 0, "delta": delta}]})
