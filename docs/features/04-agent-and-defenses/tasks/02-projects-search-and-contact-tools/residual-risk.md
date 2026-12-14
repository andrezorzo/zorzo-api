# Residual risk (F04-T02)

Accepted risks the reviews found and this task doesn't close.

- **`search_corpus` under its timeout, unmeasured.** The tool search reranks with the local cross-encoder only
  (owner decision of 2026-12-05) under `TIMEOUT_SEARCH_CORPUS` (1.5 s), with `RETRIEVAL_TOP_K` hits. The local
  rerank runs in a thread that keeps going after a timeout and holds one of `RERANK_SLOTS`, and the registry's
  one retry starts a second rerank; on a cold start or a loaded CPU both attempts can time out, the call ends
  `unavailable` (the answer keeps the retrieved passages), and a concurrent visitor's rerank waits for the
  abandoned threads. Production's rerank chain was already local only, so this is the same exposure the
  retrieval has. To measure: the local rerank of `RETRIEVAL_TOP_K` hits on the target CPU against 1.5 s, with
  the tool use eval (F04-T05); if it doesn't fit, size the timeout or the rerank input, or skip the retry on a
  timeout.
  F04-T05 (owner's decision, 2026-12-06): the eval stores each tool call's time and prints per-tool latency
  lines, and one partial run on the development machine (warm reranker, one case at a time) is recorded in
  `../05-tool-use-eval/search-corpus-timing.md`; the target CPU, the cold start and the concurrent load are
  measured at the publish step, on the VPS.

- **`list_projects` reads the version's documents on every call (T32-75).** It reads every document of the
  version and filters `status` in Python; a kept read per version would also let it answer when the store fails.
  Accepted: one query per call, with no latency measured (F04-T15's nit: "if it shows in latency"). What would
  show it: `list_projects` showing in a tool call's latency. (F02-T32)

- **The mirrored-pair rule has two tie-breaks (T32-126).** It lives in `list_projects` (Python) and in the
  pgvector search SQL, which break a tie differently. Accepted: both apply the same `<base>-<lang>` rule, and no
  wrong twin has been seen. What would show it: an answer or trace showing the other language's twin of a
  project. (F02-T32)

- **The eval's citation reason names only chunks (T32-96).** It says "a cited chunk was not retrieved" when a
  cited tool source had no `ok` call. Accepted: such a row fails citation validity (gated at 1.0), so its run
  fails and isn't the page's current run, and the `end_to_end` row names the tool source. What would show it:
  a `/dash/evals` failure row with that reason on a claim that cites a tool source. (F02-T32)
