---
doc_key: site-code-map-en
title: How this site works — code map
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api
updated: 2026-12-09
reviewed_by_owner: true
---
# How this site works — code map

The site's code lives in two public GitHub repositories, both MIT-licensed: zorzo-api
(github.com/andrezorzo/zorzo-api) for the backend, the infrastructure and the design documents, and
zorzo-site (github.com/andrezorzo/zorzo-site) for the static front. The brain reads the corpus data the
backend publishes, so a new corpus reaches it without a site build. The pages, such as the posts and the FAQ,
come from the zorzo-site build, and a corpus change merged in zorzo-api starts that build on its own.

## zorzo-api: the backend

A uv workspace with one shared core package and four apps, built into three images (the evals job runs on the
API's), run with docker compose on one VPS that is reached only through a Cloudflare Tunnel.

| Folder | What lives there |
| --- | --- |
| `packages/core/` | The generic core, `rag_core`: the agent graph (`agent/`), the services (gate, guard, route, retrieval, verification, answer cache, redaction, the model gateway), the ingest pipeline (`ingest/`: front matter, gate, chunking, publish), the eval harness (`evals/`), and adapters to Postgres and pgvector, Ollama, the rerankers, the injection classifier, LiteLLM, LangSmith, Turnstile, gitleaks and Telegram |
| `apps/api/` | The FastAPI app: the HTTP routes (`/api/v1/ask`, health), the SSE stream and the request gate; it wires the core and the domain together at startup |
| `apps/dashboard/` | The Django app: the public `/dash` pages, the database schema and its migrations, and the nightly retention command |
| `apps/ingest/` | The one-shot ingest job: corpus to a new corpus version, then activation and publishing |
| `apps/evals/` | The one-shot eval job: runs the eval harness on a corpus version |
| `domains/zorzo/` | Everything specific to André: the corpus, the prompts, the question intents, the example questions, the eval datasets and the domain settings (languages, document kinds, contact, allowed link hosts) |
| `config/` | Versioned configuration: the model chains, the limits (rate limits, timeouts, budget, retention), the eval targets |
| `contracts/` | The JSON Schema of the SSE stream, which the front tests against |
| `infra/` | The Docker compose file, the Dockerfile and the systemd units and timers, and in `infra/terraform/` the Terraform for the Cloudflare edge (Pages, the WAF, DNS) |
| `tests/` | The test suite, with fakes for OpenRouter, Turnstile and the alerter |
| `docs/` | The product brief, the HLD, the LLD, the ADRs (decision records), the roadmap and each feature's PRD, spec and tasks |

Choosing another domain is one setting (`DOMAIN`), which picks the folder under `domains/`; the core
doesn't change.

## zorzo-site: the front

Static pages built by Astro, one URL per language, and JavaScript modules, served by Cloudflare Pages.

| Path | What lives there |
| --- | --- |
| `src/pages/`, `src/components/`, `src/layouts/` | The pages in each language (home, blog, not found) and their parts |
| `src/content.config.ts`, `src/markdown/` | What the build reads (the blog's rounds, and the FAQ, narrative and posts from zorzo-api's corpus) and the Markdown rules it keeps |
| `src/i18n/` | The page text in English and Portuguese |
| `src/scripts/main.js` | Boot: intro, published data, then the brain when it can run |
| `src/scripts/scene/` | The 3D brain: where each chunk sits, the shaders, rendering and impulses |
| `src/scripts/ui/` | The interface: intro, navigation cards, the question box with its steps and answer panel, the backend health indicator, the Turnstile token |
| `src/scripts/data/` | The published-data loader and the API client, with its own small SSE reader |
| `public/assets/data/` | `brain.json` (the brain's surface points, built from a 3D mesh) and `entities.json` (companies, technologies and projects that light up when named) |
| `src/vendor/three/`, `public/assets/fonts/` | Three.js and the JetBrains Mono font, served from the site itself |
| `functions/`, `edge/` | The edge function in front of the API, the dashboard and the published data |
| `tools/` | Python scripts that build the brain data and the still poster, serve the site locally and record test streams |
| `tests/` | Build tests on fixture content, Playwright browser tests against recorded streams and the published data of the test corpus, and edge tests |

In the brain, each chunk's region comes from its document kind: résumé, narrative and FAQ in the frontal
lobe, projects in the temporal lobe, site documents in the parietal lobe, posts in the occipital lobe. Chunks close in meaning sit close
on the surface. Without WebGL, or with reduced motion, a still image replaces the brain and everything else
works the same. The brain model is derived from "Brain Model" by Nevit Dilmen (NIH 3D), under CC BY-SA 4.0.
