# zorzo-api

Backend of [zorzo.dev.br](https://zorzo.dev.br), the professional site of André de Castro Zorzo. Visitors ask
questions about his work and an AI agent answers from a curated, reviewed corpus, citing its sources. The
known AI risks (hallucination, prompt injection, abuse, cost) are contained in public, with numbers.

This repository holds the API (FastAPI and LangGraph), the public dashboards (Django), corpus ingestion, evals,
infrastructure and the system-wide design docs. The static front, built by Astro, lives in
[zorzo-site](https://github.com/andrezorzo/zorzo-site). The features and their status are in the
[roadmap](docs/roadmap.md).

## Layout

| Folder | What it holds |
| --- | --- |
| `packages/core/` | The generic core, `rag_core`: the agent graph, the services, the ingest pipeline, the eval harness and the adapters |
| `apps/api/` | The FastAPI app: the routes, the gate and the SSE stream |
| `apps/dashboard/` | The Django app: the public `/dash` pages, the database schema and migrations, the retention job |
| `apps/ingest/` | The ingest job: from the corpus to a new version, then activation and publishing |
| `apps/evals/` | The eval job: runs the eval harness on a corpus version |
| `domains/zorzo/` | Everything specific to André: the corpus, prompts, intents, eval datasets and domain settings |
| `config/` | Models, limits and eval settings |
| `infra/` | Docker Compose, the image, the systemd units and the Terraform for the Cloudflare edge |

The full map is in the LLD, "1. Code structure".

## Run it locally

The whole system runs without the owner's accounts: Ollama stands in for the model providers and Turnstile uses
Cloudflare's test keys. You need Docker and [uv](https://docs.astral.sh/uv/).

1. Copy `infra/.env.example` to `infra/.env` and start Postgres and Ollama:
   `docker compose -f infra/compose.yaml up -d postgres ollama --wait`.
2. Ingest and activate the corpus: see `apps/ingest/AGENTS.md`.
3. Run the API: see `apps/api/AGENTS.md`. The front runs from zorzo-site (its `AGENTS.md`, "Serve the site
   locally").

Each app's `AGENTS.md` has its commands, its tests and its "Full verification".

## Docs

- [Product brief](docs/product-brief.md): what the site is and for whom.
- [HLD](docs/hld.md): how the system is organized and why.
- [LLD](docs/lld.md): how each part works inside.
- [ADRs](docs/adr/): the decisions, with the alternatives discarded.
- [Roadmap](docs/roadmap.md): the features, their order and status; each has a PRD and a spec in `docs/features/`.
- [Glossary](GLOSSARY.md): the project's vocabulary.
- [AGENTS.md](AGENTS.md): conventions for agents and contributors.

## License

[MIT](LICENSE)
