---
doc_key: site-pipeline-en
title: How this site works — the path of a question
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/hld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# How this site works — the path of a question

When a visitor asks something, the question goes through a fixed sequence of steps. The agent is a bounded
LangGraph state machine, not a free loop: it can rewrite the query once and repair an answer once, and the
whole request has a 20-second limit, so it can't run up cost or time.

## The gate

Before any model is called, the API checks a Cloudflare Turnstile token (proof the visitor is not a bot),
the rate limits (per hashed IP and per session) and the daily budget. It fails closed: if a check can't be
made, the question is refused. Questions are normalized (hidden characters removed) and capped at 500
characters.

## The agent's steps

1. **Guard:** a local classifier scores the question for prompt injection; an attack is blocked here,
   before any model call, so it costs nothing.
2. **Route:** a model classifies the intent (career, the site itself, projects, contact or off topic) and
   turns a follow-up into a standalone question using the conversation so far. Off-topic requests get a
   polite decline; contact requests get André's contact options.
3. **Cache:** a near-identical question that was already answered and verified, for the same corpus and
   models, is served from the answer cache.
4. **Retrieve:** a hybrid search in Postgres combines vector similarity (pgvector, bge-m3 embeddings from
   Ollama) with full-text matching, fuses the two rankings with reciprocal rank fusion, and keeps 20
   candidates. A reranker then picks the best six passages: a provider's rerank model first, a local
   cross-encoder if that fails, and no rerank as a last resort.
5. **Assess:** checks whether the passages can answer the question, and may reformulate the search once.
6. **Answer:** a model writes the answer as a list of claims, each citing the passages that back it,
   streamed as it is written.
7. **Verify:** each claim is checked against the passages it cites; unsupported claims are removed, the
   answer is repaired once if needed, or the agent abstains with "not in my sources".

The answer follows the language of the question, English or Portuguese, and the corpus exists in both.

## Live steps

The answer comes back as a Server-Sent Events stream. Each step sends an event as it happens, and the front
lights the matching passages in the 3D brain; a heartbeat keeps quiet steps alive.

## When things fail

The site degrades instead of going blank. Each stage has a chain of model providers: when one fails or runs
out of quota it is skipped, and a circuit breaker keeps it out for a while. If no answer model is
available, or the day's budget is used up, the site switches to search-only mode: it shows the matching
sources with a notice instead of a written answer. If the backend is unreachable, the static page still
loads and says the backend is offline.

## Conversations

A visit keeps its context, so follow-up questions work. The conversation is tied to an anonymous session
and starts over after 30 minutes idle.
