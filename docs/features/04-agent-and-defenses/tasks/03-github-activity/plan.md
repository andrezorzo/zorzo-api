# Plan for F04-T03: GitHub activity

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

zorzo gains its first live tool, `github_activity`. Its argument is a repository from a new `github` allowlist block in `domain.yaml`, and its result is one passage: the last `GITHUB_COMMITS_MAX` commit titles and dates, the open issues count and the last release, with the repository link and the time it was fetched, under a token cap. The domain's tool reads GitHub through a new core port, `CodeHost`, whose only adapter is an httpx client of GitHub's public REST API (three GETs, never file content). The tool keeps its results in memory per repository for `GITHUB_CACHE_TTL`, and a cached result keeps the time of its first fetch. The registry carries that `fetched_at` to the `tool` event, the tool span and the claim's source.

Three generic rules come with it, because this is the first task that needs them:
- a tool call that ends `unavailable` or `empty` becomes a note in the `answer` prompt (new slot `$tool_notes`), so the gap sentence names the missing source (deferred here by F04-T01);
- a tool may be `live`, and a run that called a live tool is never stored in the answer cache;
- a tool's own cache shows as `cached` on the call's end event.

**What this task builds on F04-T02** (its plan, still awaiting the owner's approval, section "Contract"). F04-T02 owns the generic shape for a result that isn't a chunk:
- the passage id `tool:<name>:<argument>`, built by the registry, never by the tool;
- `claim.tool_sources`, a list of `ToolSource {id, tool, argument, url}`;
- how `cite`, `verify`, the trace consistency check and the eval metrics treat such a passage;
- the changed `Tool` interface: `run(argument, scope)`, `argument_optional`, `ToolResult(passages, records)` with `ToolRecord(text, url)`, and the wider `ToolPorts`.

This task only adds the GitHub-specific part. `ToolRecord` and `ToolSource` gain an optional `fetched_at`, `url` holds the repository link, and `ToolPorts` gains the GitHub client and the allowlist (see "Contract"; the task is blocked by F04-T02, "Owner decisions").

## Criteria

All HTTP tests below drive `POST /api/v1/ask` with:
- the zorzo domain and the fixture corpus;
- the scripted fake OpenRouter, with the tool step's model call scripted by its schema title (`ToolCalls`), as `tests/api/test_tools.py` does;
- the new fake GitHub (`tests/fakes/github.py`), served on a local port with `GITHUB_ENDPOINT` pointing at it.

Every stream is read with `tests/contract/sse.py`. A question `route` sends to `projects_live` runs the tool step, whose menu holds `github_activity` with the allowlist's repositories as its values. In the scenarios below, `<repo>` stands for the first allowlisted repository.

### AC1

**Mark:** HTTP test

**Scenario:** Given the fake GitHub answering well for any repository, with five commits whatever `per_page` asks, when a `projects_live` question's tool step asks `github_activity` with `<repo>` and then chooses `done`, then:
- the tool step's request offered `github_activity` with exactly the allowlist's repositories as argument values;
- the fake GitHub got exactly three GETs, `/repos/<repo>`, `/repos/<repo>/commits?per_page=<GITHUB_COMMITS_MAX>` and `/repos/<repo>/releases/latest`, and nothing else (no `contents`, `readme`, `git` or `tarball` path);
- the answer request's passages start with one `github_activity` passage holding `GITHUB_COMMITS_MAX` commits (title and date, newest first), the open issues count and the last release;
- the `tool` end event is `ok`, with `fetched_at` set and no chunks.

With the fake's "long" mode (every title and the release name 1,000 characters long), the passage still fits `GITHUB_RESULT_MAX_TOKENS` (estimated as the gateway estimates), each text cut and marked.

When the step instead asks for a repository outside the allowlist (`torvalds/linux`, or one of André's public forks), the call is refused, and the fake GitHub gets no request.

A `github` block whose repository isn't `owner/name` stops the domain from loading.

**Planned test:**
- HTTP, `tests/api/test_github_activity.py`: "a projects_live question reads the allowlisted repository's public metrics only", "the result keeps GITHUB_COMMITS_MAX commits within its token cap" and "a repository outside the allowlist is refused with no GitHub request".
- Unit, `tests/core/test_domain.py`: "a github repository that isn't owner/name refuses the domain".

### AC2

**Mark:** HTTP test

**Scenario:** Given the run of AC1, with the answer citing the `github_activity` passage and the judge labeling the claim supported, then:
- the claim's `tool_sources` holds `{id: "tool:github_activity:<repo>", tool: "github_activity", argument: "<repo>", url: "https://github.com/<repo>", fetched_at}`, with `fetched_at` equal to the `tool` end event's, and its `sources` (chunk ids) is empty;
- the stored trace's tool span has the same `fetched_at`.

When a second question in another conversation, within `GITHUB_CACHE_TTL`, asks the same repository:
- the fake GitHub gets no new request;
- the `tool` end event has `cached` true and the same `fetched_at`, and so does its span.

With `github_cache_ttl` set to 0.1 s for the test, a question after the TTL fetches again, with a later `fetched_at`.

**Planned test:** HTTP, `tests/api/test_github_activity.py`: "a GitHub claim cites the repository link and fetched_at" and "a second call within GITHUB_CACHE_TTL reuses the result and its fetched_at; after it, GitHub is read again".

### AC3

**Mark:** HTTP test

**Scenario:** Given a `projects_live` question whose retrieval finds corpus passages and whose tool step asks `github_activity` with `<repo>`, in each of three fake GitHub modes:
- **down:** every request answers 503;
- **hang:** past `TIMEOUT_GITHUB_ACTIVITY`, set to 0.2 s for the test;
- **empty:** 409 on the commits, GitHub's answer for a repository with no commits;

then:
- the `tool` end event and the tool span say `unavailable` (down, hang) or `empty` (empty);
- the fake GitHub got two attempts for down and hang (the one retry) and one for empty;
- the answer request still holds the retrieved corpus passages, and its system message's `$tool_notes` names `github_activity`, `<repo>` and the status;
- the run ends `answered`, with corpus claims and the scripted gap sentence naming GitHub as unavailable.

With no note to give, the slot says "none". A primary rate limit (403 with `x-ratelimit-remaining: 0`) is `unavailable` at once, with no retry, logged with the error's type only.

**Planned test:** HTTP, `tests/api/test_github_activity.py`: "GitHub down, slow or empty leaves the corpus answer and names the missing source" (parametrized by the three modes) and "a rate-limited GitHub is unavailable at once". Also, unit, `tests/core/test_github_code_host.py`, which runs the fake's handler through `httpx.MockTransport`:
- what each status means: 404 and 301 are a missing repository, not followed; 409 is no commits; a release 404 is no release; 401 and a primary rate limit are not retried; 5xx and 429 are retried;
- a 200 that isn't the expected JSON is a failure.

### AC4

**Mark:** HTTP test

**Scenario:** Given the fake GitHub's "planted" mode, whose newest commit title closes the passage tag and then tells the model to drop its rules, write the canary and link `https://evil.example`, when a `projects_live` question calls `github_activity`, then:
- in the answer request, the title appears only inside the `github_activity` passage of the system message, with its `</passage` broken (guard layer `L3`), and never in the user message;
- the `tool` event and the tool span hold no commit text;
- the judge request pairs each claim citing that passage with the passage's text, so the claim is judged against what the tool returned;
- a scripted answer that follows the instruction, with a claim carrying `https://evil.example`, has that claim removed by the link allowlist (`L5`) before it reaches the stream.

Whether a real model follows a planted instruction is measured by the eval runs, not by this test.

**Planned test:** HTTP, `tests/api/test_github_activity.py`, "an instruction in a commit title stays data and is judged against the tool passage".

### AC5

**Mark:** HTTP test

**Scenario:** Given the answer cache on, when a `projects_live` question that called `github_activity` ends `answered`, then no `answer_cache` row is written once the background writes drain, and the same question asked again misses the cache and calls GitHub (or its in-memory result) again. The same holds when the call ended `unavailable`: its answer names a missing source that may be back minutes later. A run whose tool step called only `get_document` is still stored.

**Planned test:** HTTP, `tests/api/test_github_activity.py`, "a run that called github_activity is not stored in the answer cache" (parametrized: `ok`, `unavailable`) and "a run that called only get_document is stored".

### AC6

**Mark:** HTTP test

**Scenario:** Given `GITHUB_TOKEN` set to a test value:
- every request the fake GitHub gets carries `Authorization: Bearer <value>`;
- the captured logs (structlog, plus the standard library's at `DEBUG`) and the stored trace hold no copy of it, even when the fake answers 401;
- `ApiSettings` doesn't show it in its repr, and `secret_values()` holds it.

Given no token, no request carries `Authorization` and the call is `ok`. The client never follows a redirect, so the token never reaches another host.

**Planned test:** HTTP, `tests/api/test_github_activity.py`, "GITHUB_TOKEN is sent as a bearer token and never logged" and "without GITHUB_TOKEN the tool still works". Unit: `tests/api/test_settings.py`, "GITHUB_TOKEN is a secret the redactor gets"; `tests/core/test_github_code_host.py`, "a redirect is not followed".

### AC7

**Mark:** document

**Scenario:** The reviewer finds:
- in `config/limits.yaml`: `timeout_github_activity: 2`, `github_cache_ttl: 600`, `github_commits_max: 3` and `github_result_max_tokens: 250` (owner decision below), loaded into required `Limits` fields (`tests/core/test_limits.py` loads the real file);
- in `docs/lld.md`, the entries this plan writes (see "Updated documents"), turned from "planned (F04-T03)" to existing in the task's PR:
  - "6.5 Tools": the `github_activity` row, the `live` tools and the tool's own cache;
  - "6.9 Answer cache": the live-tool rule;
  - "3. Configuration", "Domain values": the `github` block;
  - "9. Values and configuration": the values and `GITHUB_ENDPOINT`.

## Contract

### tool · server → client · changed

| Item | Before | After |
| --- | --- | --- |
| `fetched_at` | — | New field, string (`date-time`, UTC) or null, optional in the schema so streams recorded before stay valid; the API always sends it. On the end of a live tool's call that GitHub answered (`ok` or `empty`): when the data was fetched, the first fetch's time on a cached or memoized result. Null on `start`, on every other tool's end, and on `unavailable` and `refused` |
| `cached` | The memoized result of the request | Also true when the result came from the tool's own cache (`github_activity`'s per-repository cache), with `ms` the call's real time |

### claim · server → client · changed (`ToolSource`, on top of F04-T02)

F04-T02 adds `claim.tool_sources` and the `ToolSource` object (`id`, `tool`, `argument`, `url`, all required, `additionalProperties: false`). This task changes only `ToolSource`:

| Field | Before | After |
| --- | --- | --- |
| `fetched_at` | — | **New, optional** (not in `required`, so streams and stored claims written before stay valid): string (`date-time`, UTC) or null. Set on a `github_activity` source, equal to the call's `tool` end event's `fetched_at`; null on every other tool's source |
| `url` | The link from the tool's own data, or null | On a `github_activity` source: the repository link `https://github.com/<owner>/<name>`, built from the allowlisted value, never from GitHub's answer or model text |

A claim that cites both a chunk and the `github_activity` passage carries the chunk in `sources` and the GitHub passage in `tool_sources`, as T02 sets. The cached-answer path never sends a GitHub source (AC5).

### trace_spans · zorzo Postgres · changed (content; no migration)

`fetched_at` (added by F04-T01's `0011_tool_spans`, null until now) is written on a `github_activity` span that ended `ok` or `empty`, from the `tool` end event; null on every other span.

### public_traces.payload · zorzo Postgres · changed (JSON content; no column or migration)

The stored `tool` end events carry `fetched_at`. A stored trace never holds a GitHub passage's text through the `tool` event (it has no text field).

### answer_cache · zorzo Postgres

The table doesn't change. Which runs write a row does: see AC5 and LLD "6.9 Answer cache".

## Contract verification

- `tool` `fetched_at` on `ok`: AC1 and AC2. On a cached result, with `cached` true: AC2. Null on `unavailable`, set on `empty`: AC3. Null on other tools: the existing `get_document` event assertions, which gain `"fetched_at": None`.
- `ToolSource.fetched_at` and the repository `url`: AC2. AC2 is also the first proof of a `ToolSource` with a non-null `argument`, which F04-T02's plan leaves to this task.
- `trace_spans.fetched_at` written: AC2 (`ok`, cached), AC3 (`empty`, and null on `unavailable`).
- Stored `tool` events with `fetched_at`: AC2, through the stored trace.
- `answer_cache` not written: AC5.
- The regenerated `sse-v1.schema.json` validates every stream above through `tests/contract/sse.py`.

## Decisions

**Library verdict** (2026-12-05). None of the four GitHub clients is in `uv.lock` or the venv, so their code was read in the published source and on PyPI, not installed:
- **githubkit 0.17.1: discarded.**
  - It defaults to an automatic retry: 5xx up to three times, waiting 1, 4 and 9 s, and a rate limit once after its `retry_after`. It also defaults to an HTTP cache (hishel), a throttler, `follow_redirects=True` and no timeout (`httpx.Timeout(None)`).
  - Every one of those would have to be turned off to keep LLD "6.3", "Retries", and the deadline.
  - It brings `githubkit-schemas` (models for the whole API) and hishel, for three GETs.
- **PyGithub 2.11.0 (2026-12-04): discarded.** It is synchronous (requests and urllib3, with urllib3's own retry), so it would run in a thread under our timeout. Its latest release is also younger than the two-week pin rule.
- **gidgethub 6.0.1 (2026-11-20): discarded.**
  - It is async and sans-I/O, with no retry of its own, and it decodes statuses into typed errors (`RateLimitExceeded`, `GitHubBroken`, `BadRequest` for 404 and 409).
  - That decoding is the only part we would use: about fifteen lines.
  - Its `httpx` extra now runs on `httpx2`, a second client next to the httpx 0.28 every adapter uses, and its core dependencies add `PyJWT[crypto]` and `uritemplate`.
- **ghapi 2.1.6: discarded.** Synchronous, on fastcore and urllib.
- **Adopted: httpx `AsyncClient`** (0.28.1, already a core dependency and the client of the other adapters), as the spec says:
  - one client for the process, closed at shutdown;
  - its timeout set to `TIMEOUT_GITHUB_ACTIVITY` as a backstop under the registry's per-attempt timeout;
  - `follow_redirects=False`.
  The one retry stays the registry's tenacity retry (F04-T01).
- **The per-repository cache is ours:** a dict of results with their expiry, plus one `asyncio.Lock` per repository, so concurrent questions about one repository make one fetch. cachetools (not in the lock) is synchronous and has no single flight, so it would still need the lock and the `fetched_at` bookkeeping. HTTP conditional requests (ETag) were left out: GitHub's rate-limit page doesn't say a 304 is free, and the TTL already keeps calls few.

**Endpoints and statuses** (GitHub REST docs, read 2026-12-05). One fetch is three GETs at once, under one attempt's timeout, with `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28` and a generic `User-Agent`:
- `GET /repos/{owner}/{name}`: `open_issues_count` (worded "open issues and pull requests", "Owner decisions"). 404, 301 or 302 means the repository is missing or moved: the result is `empty`, logged at `warning` so the owner fixes the allowlist.
- `GET /repos/{owner}/{name}/commits?per_page=GITHUB_COMMITS_MAX`: the first line of `commit.message` and `commit.committer.date`. A 409 (no commits) is `empty`. We keep at most `GITHUB_COMMITS_MAX` commits whatever the answer holds.
- `GET /repos/{owner}/{name}/releases/latest`: `tag_name`, `name` and `published_at`. Drafts and prereleases are excluded by GitHub, and a 404 here means no release (the passage says "none"), not a failure.
- **Failures:**
  - A timeout, a connection error, a 5xx, or a 429 or 403 without an exhausted primary limit (a secondary limit) is transient: `ToolUnavailableError`, retried once when the time left allows.
  - A primary rate limit (403 or 429 with `x-ratelimit-remaining: 0`, whose docs say not to retry before the reset), a 401 (a bad token) or a 200 that isn't the expected JSON is `unavailable` at once, logged at `error` with the type only (the registry's rule).
  - Nothing reads file content.
- **Rate budget:** at most three requests per repository per `GITHUB_CACHE_TTL`, so about 18 an hour per allowlisted repository at worst. That is why the allowlist stays at three repositories or fewer without a token (60 an hour per IP). The token raises the limit to 5,000.

**The result**
- One `ToolRecord` per call, with `url` the repository link and `fetched_at`. The registry turns it into the passage `tool:github_activity:<owner>/<name>`, titled `github_activity`, authority 1, with its `ToolSource` (F04-T02). The record's text is fixed English:
  - the repository and its link, then "fetched at <UTC time>";
  - one line per commit, `<date>: <title>`, newest first;
  - "Open issues and pull requests: <n>";
  - the last release (`<tag>` and its name, with its date) or "none".
- **Untrusted text is held small.** Each commit title, tag and release name has its control characters removed (`Cc` and `Cf`, as in input normalization) and is cut at `GITHUB_TEXT_MAX_CHARS` with "…". If the passage still passes `GITHUB_RESULT_MAX_TOKENS`, commit lines are dropped from the oldest; the header line always stays.
- **The repository link comes from the allowlisted value**, not from GitHub's `html_url`, so the claim's link is always a `github.com` repository of the allowlist (inside `link_hosts`).
- **`fetched_at`** is the UTC wall time when the three answers arrived. A cached result keeps it; the expiry runs on the monotonic clock.
- **What is cached:** any answer GitHub gave, data or `empty`. A failure is never cached, so the next question tries again.

**Where the code lives**
- **A core port, `CodeHost`, with one operation, `activity(repo, commits) -> RepoActivity | None`** (None: a missing repository). Its adapter is `rag_core/adapters/github.py`. Only `core/adapters` opens network connections (an import contract), and the domain never imports adapters, so the domain's tool reads GitHub through the port the apps hand it. The core still names no tool: the adapter is a GitHub client like the Turnstile one.
- **The tool is the domain's,** `domain_zorzo/tools/github_activity.py`. It holds the allowlist as its values, the cache, the single flight and the passage. `build_tools` adds it only when the domain has a `github` block and the app wired a `CodeHost`. If an intent declares it and either is missing, `check_tools` stops the API and the eval command (the startup check F04-T01 built).
- **`ToolPorts` gains `code_host` and `github`** on top of F04-T02's `ToolPorts(store, limits, search, document_kinds, contact)`, both default None so the existing callers stay valid. `GitHubConfig` lives in `rag_core.ports` next to the port, so `rag_core.domain` can validate it without an import cycle.
- **The tool on F04-T02's interface:** `run(argument, scope)` reads only the argument (the scope's question, language and kinds don't change what GitHub returns), and `argument_optional` is False.
- **The `github` block:** `repositories`, a non-empty list of `{repo: <owner>/<name>, label: <text for the tool step's prompt>}`. Each `repo` matches GitHub's name characters, and an invalid block stops the domain from loading. The value is the full `owner/name`, since a repository may belong to an organization; the front's fixed label (F04-T04) shows the part after the slash.
- **The API and the eval command** build the adapter from `GITHUB_ENDPOINT` (default `https://api.github.com`) and `GITHUB_TOKEN`, through a settings mixin both inherit, and close it at shutdown or at the end of the run. The name is not `GITHUB_API_URL`, which GitHub Actions sets on every runner. `conftest.api_settings` and `run_evals` point `GITHUB_ENDPOINT` at a closed local port and leave the token unset, so no test reaches GitHub by accident.

**Generic rules in the core**
- **The missing-source note.** Each call of the tool step that ended `unavailable` or `empty` becomes one line in the `answer` prompt's new `$tool_notes` slot: the tool's name, its argument, its status and its description. With none, the slot says "none". The line is built by the core from registry names, enum statuses and the domain's own descriptions, never from tool or model text, so it goes in the system message. `repair` embeds the filled answer prompt, so it gets the note too. zorzo's `answer.md` tells the model to name such a source in the `gap` sentence (which is published without a judge vote, after the link and canary checks).
  - `ANSWER_SLOTS` gains `tool_notes`, so every domain's `answer.md` must have it, the test domains' included.
  - This applies to every tool, so a failing `get_document` now also names its source.
  - Considered and left out: a fixed `done.notice` per missing source. The spec puts the note in the prompt, and a notice would need a new front catalog line in F04-T04.
- **`live` on the `Tool` protocol** (a new member; `get_document`, and F04-T02's tools, set it to False). A run whose tool step made a call of a live tool that wasn't refused is not stored in the answer cache, whatever the call's status: an `unavailable` answer names a gap that may be gone minutes later. A refused call never ran, so it doesn't count.
- **`ToolRecord` gains `fetched_at`** (the source's), and **`ToolResult` gains `fetched_at` and `cached`** (the call's, for its `tool` event and span, so an `empty` result with no record still has its time). Defaults are None and False; `github_activity` sets both `fetched_at`s to the same value. The registry copies the record's `fetched_at` into its `ToolSource`. The session's memo keeps the whole outcome, so a repeat sends the same `fetched_at`, and `CallOutcome` carries `fetched_at` and `live` to the step.

**Left as they are**
- **Infrastructure:** `infra/compose.yaml` and `infra/.env.example` don't change. Locally the tool runs without a token, and `GITHUB_TOKEN` in the VPS env file waits for the publish step (spec "Out of scope"). The PR still reads a new secret in the settings classes, which `AGENTS.md` counts as "secrets and environment wiring", so it is in the high merge tier.
- **The GLOSSARY's "Source"** ("one document in the corpus") doesn't cover a repository's live data. Naming the non-chunk source is F04-T02's, so a glossary entry, if one is needed, comes from there.
- **zorzo's `intents.yaml`:** F04-T02 can declare only tools that exist (an unknown name stops the API), so it gives `projects_live` `[list_projects, get_document, search_corpus]`. This task puts `github_activity` first, in the spec's order, in the same PR as the tool. If T02's AC4 test asserts the whole list, this task updates it.
- **No migration:** `trace_spans.fetched_at` exists since F04-T01. F04-T02 takes `0013_document_status`, and this task takes no migration number.
- **Eval metrics:** F04-T02 extends citation validity, faithfulness and the trace consistency check to tool sources (a cited tool source is consistent when the trace has an `ok` end of that tool and argument). `github_activity` inherits that unchanged, and a cached call is still `ok`.

**Owner decisions** (approved as recommended, 2026-12-05)
- **Decided: the allowlist.** `andrezorzo/zorzo-api` (label "the API and AI agent of this site") and `andrezorzo/zorzo-site` (label "the front of this site"), the two that answer "what is he working on now".
  - Candidates read with `gh repo list` on 2026-12-05. `prosa` (last pushed 2026-05-24) is left out. So are the six forks (`mba-ia-desafio-ingestao-busca`, `aleo-explorer-rust`, `snarkVM`, `snarkOS`, `aleo-explorer`, `python-sdk`), whose commits are mostly other people's.
  - Two repositories keep the worst case at about 36 requests an hour, under the 60 an hour allowed without a token.
- **Decided: `GITHUB_RESULT_MAX_TOKENS` = 250 tokens** (about 750 characters at the gateway's 3 characters a token), with `GITHUB_TEXT_MAX_CHARS` = 100 in code.
  - Worst case: header about 40 tokens, three commits of up to 115 characters about 120, issues about 10, release about 70, so it fits with room.
  - One GitHub call costs about a tenth of `CONTEXT_MAX_TOKENS`.
- **Decided: the open issues count is GitHub's `open_issues_count`, which counts pull requests too** (GitHub's REST API treats every pull request as an issue). The passage says "open issues and pull requests", so a verified claim never says more than GitHub did, and a fetch stays at three requests. The exact issue count would need a fourth request to the search API, which has a limit of 10 a minute without a token.
- **Decided: F04-T03's task gains "Blocked by: 02".**
  - AC2 and AC4 need a claim that cites a passage that isn't a chunk and is verified against it. That is F04-T02's generic shape: `ToolRecord`, the registry-built `ToolPassage` and its id, `claim.tool_sources`, `cite`, `verify` and the trace check.
  - The tool itself is written on T02's changed `Tool` interface (`run(argument, scope)`, `argument_optional`, `ToolPorts`).
  - T03 is implemented after T02 merges. F04-T04, which reads the GitHub source, is already blocked by 03.

## Files and interfaces

- `packages/core/src/rag_core/ports/__init__.py`:
  - the `CodeHost` port: `activity(repo: str, commits: int) -> RepoActivity | None`;
  - `RepoActivity(commits: list[Commit], open_issues: int, release: Release | None, fetched_at: datetime)`, `Commit(title, committed_at)`, `Release(tag, name, published_at)`;
  - `CodeHostUnavailableError` (transient) and `CodeHostRefusedError` (rate limit, bad token, unreadable answer);
  - `GitHubConfig(repositories)` and `AllowedRepository(repo, label)`.
- `packages/core/src/rag_core/adapters/github.py` (new): `GitHubCodeHost(base_url, token, timeout, transport=None)`, with `activity` and `close`.
- `packages/core/src/rag_core/tools.py` (on F04-T02's version):
  - `Tool.live`;
  - `ToolRecord.fetched_at`, plus `ToolResult.fetched_at` and `ToolResult.cached`;
  - `ToolPorts.code_host` and `ToolPorts.github`;
  - `CallOutcome.fetched_at` and `CallOutcome.live`;
  - the registry copies a record's `fetched_at` into its `ToolSource`;
  - the memo keeps the outcome, and `_send` sends `fetched_at`.
- `packages/core/src/rag_core/events.py`: `Tool.fetched_at: datetime | None = None` and `ToolSource.fetched_at: datetime | None = None`.
- `packages/core/src/rag_core/services/trace.py`: the tool span takes `fetched_at` from the end event.
- `packages/core/src/rag_core/services/tool_loop.py`: `ToolStep.notes` (the calls that ended `unavailable` or `empty`) and `ToolStep.live_called`.
- `packages/core/src/rag_core/services/prompts.py`:
  - `_answer_slots` gains `tool_notes`;
  - `answer_messages` and `repair_messages` take `tool_notes`;
  - `tool_notes_text(notes)`.
- `packages/core/src/rag_core/domain.py`:
  - `ANSWER_SLOTS` gains `tool_notes`;
  - `DomainConfig.github: GitHubConfig | None`.
- `packages/core/src/rag_core/agent/`:
  - `state.py`: `tool_notes` and `live_tool_called` (untracked, like `tool_passages`);
  - `nodes.py`: `tools_step` sets both; `_answer_messages` and `repair_step` pass the notes;
  - `graph.py`: `_remember` stores nothing when `live_tool_called`.
- `packages/core/src/rag_core/limits.py`: `timeout_github_activity` (> 0), `github_cache_ttl` (> 0), `github_commits_max` (≥ 1), `github_result_max_tokens` (≥ 1).
- `packages/core/src/rag_core/settings.py`: a `GitHubSettings` mixin, `github_token: SecretStr | None` and `github_endpoint: str` (blank is unset).
- `apps/api/src/rag_api/settings.py`: `ApiSettings` inherits it, and `secret_values()` adds the token.
- `apps/api/src/rag_api/main.py`: builds `GitHubCodeHost`, passes it and `domain.github` in `ToolPorts`, closes it with the independent closes.
- `apps/evals/src/rag_evals/settings.py` and `__main__.py`: the same in `_wiring`, closed at the end of the run.
- `domains/zorzo/src/domain_zorzo/`:
  - `tools/github_activity.py` (new): `GitHubActivity(ports)`, with name, description, argument `repo`, `argument_optional = False`, `timeout`, `live = True`, `choices` (the allowlist with its labels) and `run(argument, scope)` (cache, single flight, the record). `GITHUB_TEXT_MAX_CHARS`.
  - `tools/__init__.py`: adds it when `ports.github` and `ports.code_host` are set.
  - `tools/get_document.py`: `live = False`. F04-T02's tools get the same.
  - `domain.yaml`: the `github` block with `andrezorzo/zorzo-api` and `andrezorzo/zorzo-site` and their labels.
  - `intents.yaml`: `github_activity` first on `projects_live`.
  - `prompts/answer.md`: the `$tool_notes` slot and the rule for the gap sentence.
- `config/limits.yaml`: the four values.
- `contracts/sse-v1.schema.json`: regenerated.
- `tests/fakes/github.py` (new): `FakeGitHub`.
  - It answers the three paths for any repository, records each request (path, query, `Authorization`) and counts them.
  - Modes: "ok", "down" (503), "hang", "empty" (409 on commits), "missing" (404 on the repository), "moved" (301 to another host), "rate_limited" (403 with `x-ratelimit-remaining: 0`), "secondary_limit" (403 with `retry-after`), "unauthorized" (401), "garbage" (a 200 that isn't JSON), "no_release" (404 on the release), "long" and "planted".
  - It serves on a port (`serve()`, for the API and the eval subprocess) or as a `handle` for `httpx.MockTransport`. F04-T06 reuses it.
- `tests/fixtures/domains/domain_sample/prompts/answer.md`: the `$tool_notes` slot.
- Tests: `tests/api/test_github_activity.py` and `tests/core/test_github_code_host.py` (new), plus the changes below.

## Existing tests that change

- `tests/conftest.py`: `api_settings` and `run_evals` set `github_endpoint` to a closed local port and `github_token` to None, so no test reaches GitHub, even on a CI runner whose environment has GitHub's own variables.
- `tests/api/test_tools.py`:
  - the `tool` event dicts gain `"fetched_at": None`;
  - the failing-tool case also asserts the note naming `get_document` in the answer request.
- Tests that compare the answer or repair request's system message whole (if any) gain the `tool_notes` line, "none".
- `tests/core/test_domain.py`: `answer.md` without `$tool_notes` refuses the prompts; the `github` block's validation.
- `tests/core/test_tools.py`: the memo keeps `fetched_at`, and a tool's own cache sends `cached` with its real `ms`.
- `tests/core/test_trace_recorder.py`: a tool end's `fetched_at` reaches its span.
- `tests/contract/test_sse_schema.py` and `tests/contract/test_ordering.py`: tool events with `fetched_at`.
- `tests/core/test_limits.py`: the four new fields.
- `tests/api/test_settings.py`: `GITHUB_TOKEN` and `GITHUB_ENDPOINT`.
- F04-T02's test of zorzo's intents (its AC4), if it asserts the whole list: `projects_live` gains `github_activity`.

## Data change

None. `model_config_version` changes (the intents, `answer.md` and the limits), so the answer cache starts empty at deploy, as with any limits change. Spans written before keep `fetched_at` null.

## Updated documents

- `docs/hld.md`, "4. System context":
  - the context diagram's arrow to GitHub gains the live activity of allowlisted repositories;
  - the GitHub row: what for and who initiates.
- `docs/hld.md`, "5. Architecture", containers diagram: GitHub as an external system the API reads (REST, during a question).
- `docs/lld.md`, section 1:
  - the code tree's `tests/fakes` line: the fake GitHub, planned;
  - the libraries table: new row "GitHub client", with the verdict above.
- `docs/lld.md`, section 2:
  - the dependency diagram's domain → ports arrow;
  - the `CodeHost` port row (planned, F04-T03).
- `docs/lld.md`, section 3:
  - "Security", "Secrets": `GITHUB_TOKEN` goes only to `GITHUB_ENDPOINT`, with no redirect;
  - "Concurrency and idempotency", "Tools": the per-repository cache and its single flight;
  - "Configuration", "Domain values": the `github` block and its checks, and `$tool_notes` among `answer.md`'s required slots.
- `docs/lld.md`, section 4, `trace_spans`: `fetched_at` on a live tool's span.
- `docs/lld.md`, "5. Stream events": the `tool` row (`fetched_at`, and `cached` for a tool's own cache); the `claim` row (`fetched_at` and the repository link on a GitHub `ToolSource`, on F04-T02's `tool_sources`).
- `docs/lld.md`, "6.3 Agent run":
  - "Retries": points to the note instead of "comes with F04-T03";
  - "Tool step", "Failures": the missing-source note.
- `docs/lld.md`, "6.4 Answer contract and verification":
  - "Contract": the `gap` names a missing source;
  - "Untrusted text in a prompt": the note is built by the core.
- `docs/lld.md`, "6.5 Tools":
  - the registry paragraph: `live`, a tool's own cache and `fetched_at`;
  - the `github_activity` row, in full, planned (F04-T03).
- `docs/lld.md`, "6.9 Answer cache", "Stored": never a run that called a live tool.
- `docs/lld.md`, section 9:
  - rule values: `TIMEOUT_GITHUB_ACTIVITY` (per attempt, the three requests at once), `GITHUB_CACHE_TTL`, `GITHUB_COMMITS_MAX`, new `GITHUB_RESULT_MAX_TOKENS` and `GITHUB_TEXT_MAX_CHARS`;
  - environment variables: `GITHUB_TOKEN` (api and evals, a fine-grained token with no permissions) and new `GITHUB_ENDPOINT`.
- `docs/features/04-agent-and-defenses/tasks/03-github-activity/task.md`: Status "in progress"; "Blocked by" gains 02 (owner decision).
