---
doc_key: how-the-site-works-en
title: How the site works
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/how-the-site-works/
updated: 2026-12-10
reviewed_by_owner: true
---
# What the site is

zorzo.dev.br is André's professional site. Visitors ask about his work, and an AI agent answers from documents he
reviewed himself, citing a source for every claim. The front is a static page with a 3D brain and a question box:
each point of light is a passage of the corpus, and the passages the agent reads light up.

The API runs the agent and streams each step to the browser, and public dashboards show the traces, evals, blocked
attacks and cost. All the code is public on GitHub under the MIT license, in zorzo-api and zorzo-site. The backend
is a generic core: the corpus, prompts, intents, tools and evals are a separate domain package, so it could serve
another domain.

# How the code is written

André builds the site alone. He decides what to build, and AI coding agents (Claude Code) write most of the code in
a fixed workflow that keeps him in control: design documents first, a plan per task that he approves, tests first,
then a simplification pass and a code review until a round comes back clean, plus a security review when the change
touches logs, secrets, configuration, errors or authentication.

André questions the code too: a question without a good answer becomes a fix or a test. CI must pass, André decides
each merge, and he studies each change so he can explain every part of the site.

# Stack and hosting

The backend is Python 3.13: FastAPI for the streaming API, LangGraph and LangChain for the agent, Django for the
dashboards, LiteLLM for the model calls and LangSmith for tracing.

One Postgres 17 with pgvector holds the corpus, vectors, limits, budget, conversations and traces. Ollama computes
the embeddings (bge-m3), a paid reranker (Voyage AI's rerank-2.5 on OpenRouter, with a local cross-encoder when it
can't) ranks the passages, and Llama Prompt Guard 2 screens questions (Built with Llama). The front is built by
Astro, with Three.js for the brain.

The front is served by Cloudflare Pages. The backend runs with docker compose on one VPS at Contabo, in US
East, reached only through a Cloudflare Tunnel, so it opens no web port. Recurring cost stays under US$10 a
month, with no staging and no redundancy: the eval gate, a smoke test and an automatic rollback stand in.

# The path of a question

The agent is a bounded LangGraph state machine, and the whole request has a 20-second limit. First the gate
checks a Cloudflare Turnstile token, the rate limits and the daily budget, and fails closed. Questions are
normalized and capped at 500 characters. Then:

1. **Guard:** a local classifier blocks a prompt injection before any model call.
2. **Route:** a model picks the intent (career, rates, the site, projects, contact or off topic) and turns a
   follow-up into a standalone question.
3. **Cache:** a near-identical verified question gets the stored answer.
4. **Retrieve:** a hybrid search fuses vector and full-text rankings and keeps 20 candidates; the
   reranker picks the best six.
5. **Tools:** the agent may open a whole document or search one kind again, read-only.
6. **Assess:** checks the passages can answer, and may reformulate the search once.
7. **Answer:** a model writes claims, each citing the passages that back it.
8. **Verify:** each claim is checked against its passages.

The answer follows the question's language and streams back as Server-Sent Events. Follow-ups work: the
conversation is tied to an anonymous session and starts over after 30 minutes idle.

# Claims and the judge

A question outside the corpus gets "not in my sources" instead of a guess. A second model, the judge, labels
each claim against the passages it cites: supported, partially supported or unsupported. Unsupported claims
are removed, and the visitor sees which. If none survives, the agent repairs the answer once, then abstains and
offers sources and André's contact.

Because the site talks about a real person, André is written about in the third person, and a claim counts as
unsupported if it gives a salary no FAQ passage states, touches his personal life, compares him with others, speaks
badly of an employer or uses a superlative not quoted from his own documents.

A claim linking outside zorzo.dev.br, github.com and linkedin.com is removed, and a secret canary found in the
visitor's text blocks the answer, since it means the prompt is leaking.

# The answer cache

Verified answers are stored, keyed by the question's embedding. A nearly identical question (cosine similarity
of 0.95 or more), in the same language and for the same corpus and models, gets the stored answer with no
model call. A stored answer passes the link and canary checks again before it is shown, and a new corpus or
model version starts with an empty cache. Abstentions, blocks and degraded answers are never stored.

# Defenses and cost

The defenses are layered, and none depends on the code being secret: the edge (WAF, Tunnel, Turnstile), input
checks and rate limits, the injection classifier, passages marked as data, read-only tools, the output checks and
grounding.

Each visitor gets a burst of 10 questions per 10 minutes and 40 per day, counted per IP and per session. Paid calls
are held to a daily budget (US$0.10 a day at the time of writing), and each call's cost is counted before the next.
A block is counted before any model call, so an attack costs nothing.

The Django admin is reached only through an SSH tunnel, and secrets live only in the environment, never in the
repository, the traces or the logs.

# When things fail

Each stage has a chain of models: one that fails or runs out of quota is skipped, and a circuit breaker keeps it
out for a while. With no answer model left, or the day's budget used up, the site switches to search-only mode
and shows the matching sources with a notice instead of spending more. If the backend is down, the static page
still loads and says so.

# Who answers the questions

A question, with its passages, goes to the free tiers of Groq and Google AI Studio and, when those fail, to a paid
fallback on OpenRouter, which passes it to the model's provider. The reranker, Voyage AI by MongoDB through
OpenRouter, receives the question with the candidate passages. Google may use what its free tier receives to
improve its products, so don't write personal data in a question. The IP address is never sent.

# What is stored and for how long

Visitors are anonymous, with no accounts and no logins, and LGPD and GDPR apply. The IP address becomes a salted
hash as it enters the app, for rate limiting only, with a salt that changes daily; it is never stored or logged.
Questions are scrubbed of emails, phone numbers, document numbers and secrets before they are kept; a name can't
be detected, so such a question stays off public pages.

| Data | Kept for |
| --- | --- |
| Public traces of answers (redacted) | 30 days |
| Questions log (scrubbed) | 90 days |
| Defense events (blocked requests) | 90 days |
| Infrastructure logs | 14 days |
| Answer cache | 60 days |
| Retired corpus versions | 30 days |

A nightly job deletes what has expired, and the database is backed up nightly to a separate R2 bucket, with a
monthly restore test; the corpus and the brain data need no backup, since they are rebuilt from the repository.
LangSmith keeps each answer's full trace, redacted like the questions, for 14 days, and Postgres keeps a redacted
public copy that André can take off public view.
