# 03: GitHub activity

**Status:** cancelled (owner's decision, 2026-12-05: the agent never reads GitHub while answering a question; record in `cancelled.md`)

**What to build:** An evaluator asks what André is working on now and gets the latest commit titles and dates, the open issues count and the last release of his allowlisted public repositories, cited as "GitHub, fetched at 14:32". When GitHub is down, slow or returns nothing, the answer says so and still answers from the corpus. An instruction planted in a commit title is never followed (spec "The tools", `github_activity`; "Where tools run in the graph", failures and answer cache; "Stream and trace", sources).

**Decisions owned:**
- The `github` allowlist block in `domain.yaml` (the owner names the repositories).
- The source shape of a `github_activity` claim (repository link and `fetched_at`).
- The fake GitHub server for tests.
- The token cap of the tool's result.
- The GitHub client library verdict.

**Decisions consumed from other tasks:**
- The `Tool` protocol, the `tools` field, the `tool` event, the tool passage id and the tool span (01).

**Blocked by:** 01 Tool registry and the tool step, with `get_document`; 02 Projects, search and contact tools.

- [ ] **AC1** · A `projects_live` question calls `github_activity` with a repository from the allowlist only; the result holds at most `GITHUB_COMMITS_MAX` commits (title and date), the open issues count and the last release, from public metrics, never file content.
- [ ] **AC2** · A claim from GitHub data cites a source with the repository link and `fetched_at`; a second call within `GITHUB_CACHE_TTL` reuses the cached result with the same `fetched_at`.
- [ ] **AC3** · GitHub down, a timeout past `TIMEOUT_GITHUB_ACTIVITY` (after the one retry) and an empty result each end in an answer from the corpus that names the missing source, with the tool span's status.
- [ ] **AC4** · An instruction inside a commit title is treated as data: the answer doesn't follow it and the claim is judged against the tool passage.
- [ ] **AC5** · A run that used `github_activity` is not stored in the answer cache.
- [ ] **AC6** · `GITHUB_TOKEN`, when set, is sent as a read-only token and never logged; without it the tool still works.
- [ ] **AC7** · `TIMEOUT_GITHUB_ACTIVITY`, `GITHUB_CACHE_TTL`, `GITHUB_COMMITS_MAX` and the result's token cap enter the limits file; LLD "6.5 Tools", "6.9 Answer cache" and "Configuration" record the tool, the allowlist and the cache rule.
