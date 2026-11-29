---
doc_key: site-overview-en
title: How this site works — overview, stack and hosting
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/hld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# How this site works — overview, stack and hosting

zorzo.dev.br is André's professional site. Visitors ask questions about his work, and an AI agent answers
from a curated corpus of documents he reviewed himself, citing a source for every claim. The known risks of
an AI on a public page (hallucination, prompt injection, abuse and cost) are not hidden: they are contained
with defenses that the site measures. André builds the site alone, and its code is written in an
AI-assisted workflow, with the rule that he can explain every part of it. All the code is public on GitHub under the MIT license, in two
repositories: zorzo-api (the backend and the design documents) and zorzo-site (the static front).

## Three parts

- **The front:** a static page with an animated 3D brain and a question box. Each point of light in the
  brain is a passage of the corpus; while an answer is produced, the passages the agent reads light up.
- **The API:** where the agent runs. It retrieves passages, writes an answer, checks every claim against
  its sources and streams each step to the browser as it happens.
- **Public dashboards** (planned after the first launch): traces of the answers, eval results, blocked
  attacks, cost and the list of sources.

## Stack

- **Backend:** Python 3.13 in a uv workspace, FastAPI for the streaming API, LangGraph and LangChain for the
  agent, Django for the dashboards, LiteLLM for calls to model providers, LangSmith for tracing.
- **Data:** one Postgres 17 database with pgvector holds the corpus, its vectors and full-text index, rate
  limits, the budget, conversation state and traces.
- **Local models:** Ollama computes the embeddings (bge-m3); a small multilingual cross-encoder reranks
  passages on the CPU, and a local classifier (Llama Prompt Guard 2) screens questions for prompt injection.
  Built with Llama.
- **Answer models:** a chain of providers' free tiers (OpenRouter, Groq, NVIDIA NIM, Google AI Studio), with
  a paid fallback on OpenRouter held to a small daily budget.
- **Front:** plain HTML, CSS and JavaScript modules with no framework and no build step, and Three.js for
  the brain.

## Hosting

The static site lives in a private S3 bucket behind CloudFront, on the CloudFront flat-rate Free plan,
which also brings the WAF. The backend runs on one always-on VPS at Contabo, in US East, with docker
compose: Caddy as the reverse proxy, the API, the dashboard, Postgres, Ollama and a one-shot ingest job.
The browser sees a single origin: CloudFront sends `/api/*` and `/dash/*` to the VPS and everything else to
the bucket. Cloudflare Turnstile checks for bots, UptimeRobot watches availability, and alerts reach André
on Telegram.

The budget is part of the design: recurring cost stays under US$10 a month. There is no staging
environment and no redundancy: the eval gate, a smoke test after each deploy and an automatic rollback take
their place. Deploys run from GitHub Actions, which build the image, push it to GitHub's registry and
update the VPS over SSH.

## Built to be adapted

The backend is a generic RAG and agent core. Everything specific to André (the corpus, the prompts, the
question intents, the evals) is content and configuration in a separate domain package, so the same core
could serve another domain, such as a law firm searching its case files, by swapping those parts instead
of the code. Anyone can run the whole system locally without the owner's accounts: Ollama stands in for the
providers and Turnstile uses its test key.
