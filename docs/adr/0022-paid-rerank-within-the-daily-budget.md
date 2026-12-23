---
status: accepted
---

# 0022 · Rerank chain: a paid reranker within the daily budget, then local, then none

On the VPS's CPU the local cross-encoder took 3.5 s a call at p50 and 5.8 s at p95, so the first production
pre-release run (2026-12-23) lost 23 of its 238 cases to the request's deadline. Voyage AI's rerank-2.5, reached
through OpenRouter's `/rerank`, answered 20 passages from the VPS in 0.5 s and ranked better on the eval set
(recall at `RERANK_TOP_N` 1.0 in both languages against 0.974, reciprocal rank 0.899 and 0.868 against 0.764 and
0.731). So the `rerank` stage's chain holds one paid entry, called first, reserved against the daily budget and
the request's cost cap like every paid entry (ADR 0016); the local cross-encoder answers when the paid entry
fails, cools down, has no time left or doesn't fit the budget, and the fused order when both fail. Owner's
decisions, 2026-12-23: this chain, rerank-2.5 rather than its lite version, and the shared daily budget, unchanged,
reviewed at the product brief's 90-day cost review.

Discarded: the local level alone, made cheaper (fewer candidates, thread settings, a smaller model: still
CPU-bound on a shared VPS, with a quality loss nobody has measured); a longer `REQUEST_DEADLINE` (the visitor
waits longer, and the p95 stays); a bigger VPS (its monthly price breaks the cost goal); rerank-2.5-lite (cheaper
and as fast, but its quality was not measured); a daily rerank cap apart from the chat entries' (a second
value, state and gauge) or a raised shared budget (more spend before any traffic is known); Cohere or Voyage
reached directly (another key and provider for a call OpenRouter already serves); OpenRouter's free Nemotron rerank (HTTP 422 in November and 400 "DEGRADED
function cannot be invoked" on 2026-12-23); ADR 0009's free provider level, kept empty since no free reranker
allowed in production passed a probe.

Cost accepted: each rerank spends about US$0.0004 of the same daily budget as the paid chat entries, one or two
per question, so busy days reach the paid cutoff sooner; past the cutoff the rerank is local and slow on the VPS
again until 00:00 UTC; LiteLLM drops the provider's reported cost from a rerank response, so a paid rerank
settles at its estimate, which counts more than OpenRouter bills; visitor questions now also reach Voyage AI by
MongoDB, which the site's privacy text names.
