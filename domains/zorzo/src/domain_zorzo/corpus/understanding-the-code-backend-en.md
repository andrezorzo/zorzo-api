---
doc_key: understanding-the-code-backend-en
title: "Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/understanding-the-code-backend/
updated: 2026-12-23
reviewed_by_owner: true
series: Understanding the code
part: 2
---
# Tools

The tool step lets the agent call read-only tools when the question's intent declares them. The core runs them and
never names one.

`ToolRegistry` at `zorzo-api/packages/core/src/rag_core/tools.py:171` holds the tools the domain built at startup
and runs a request's calls:

- it checks each argument against the values the corpus version allows,
- reuses a repeated call's result,
- applies a timeout and retries a transient failure with tenacity.

`run_tool_step` at `zorzo-api/packages/core/src/rag_core/services/tool_loop.py:111` is the loop: each turn asks the
model, through the gateway's structured output, which tools to call, and their passages join the ones assess,
answer and verify read. A run makes at most three tool calls.

It is our own loop, not LangGraph's `ToolNode`, which sends an unknown tool's error back to the model and runs
every call at once with no cap (LLD "1. Code structure", ADR 0006). The domain's tools, `search_corpus`,
`get_document`, `list_projects` and `contact_options`, are in `zorzo-api/domains/zorzo/src/domain_zorzo/tools/`,
and each intent lists the ones it may call.

# Ingest

The ingest turns the corpus folder into a new corpus version. The pipeline is in
`zorzo-api/packages/core/src/rag_core/ingest/`, driven by `run_ingest` at
`zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:64`. A gate checks the whole folder before anything is
embedded:

- valid front matter,
- the owner's review,
- no image,
- and no secret or personal data, through gitleaks and our own pass.

Each document is then split by its headings and by size, embedded and written as a candidate.

> In production, activation is gated: `activation_refusal` at
> `zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:238` refuses a version without a passing eval run made
> with the live models config and the repository's eval set.

Then the publisher writes the brain and corpus data for the front, each chunk placed by a 3D PCA of its embedding,
as a content-addressed folder and then its manifest (ADRs 0013, 0010, 0020). `zorzo-api/apps/ingest/` is the
one-shot command that wires it.

# Evals

The eval harness is in `zorzo-api/packages/core/src/rag_core/evals/`. `run_eval` at
`zorzo-api/packages/core/src/rag_core/evals/runner.py:879` runs each case of the domain's datasets through the same
agent graph the API runs, in process, against one corpus version, then computes the metrics and the verdict per
language.

The metrics are plain Python, the judge is our own schema-bound call per case and judgment, and two pass-through
wrappers inject faults into the model router and the tools. Each case's trace is built in memory, as the API would
store it, to check the redaction and look for leaks.

Why our own metrics, not DeepEval, is in LLD "1. Code structure": it judges a claim against every passage, not the
ones it cites, and its import loads `.env` files and sends telemetry.

`zorzo-api/apps/evals/` is the eval command, with the probe and the judge agreement check, and it stores each run
for the activation gate and the dashboard. The posts about the evals explain the eval set, the metrics and the
runs.

# The dashboard

The public dashboard is a Django app in `zorzo-api/apps/dashboard/`. It never imports the core: it reads what the
API writes, in Postgres (ADR 0015). Its data app owns the database schema, with the models starting at
`CorpusVersion` in `zorzo-api/apps/dashboard/data/models.py:47`, and its migrations are the one schema the other
apps reflect.

The pages app holds the views under /dash/: activity, traces, evals, defenses and sources. Its charts are SVG
written by the templates, with the geometry computed in Python, so they need no JavaScript and pass a strict
Content Security Policy.

The data app's commands run the retention and pull the outside snapshots, each started by a systemd timer. The
owner's admin is Django's own, reached only through an SSH tunnel. The posts about the dashboard teach how to read
each page.

# The domain package

Everything specific to André is in `zorzo-api/domains/zorzo/src/domain_zorzo/` (ADR 0011): the corpus, as Markdown
with front matter, the prompt of each step, the question intents, the example questions, the eval datasets and the
tools. `zorzo-api/domains/zorzo/src/domain_zorzo/domain.yaml` declares:

- the languages with their Postgres text search configurations,
- the document kinds,
- the contact options,
- the hosts an answer may link to,
- and the public contact details the personal-data check lets through.

The core checks it all at startup: an intent with an undeclared kind, a prompt with the wrong slots or a tool the
registry lacks stops the API before it serves. The domain implements the core's `Tool` protocol and reads through
the ports the app hands it, never through an adapter.

# Configuration, contracts and infrastructure

`zorzo-api/config/` holds the versioned configuration: the model chains, the rule values in
`zorzo-api/config/limits.yaml` (rate limits, timeouts, budget, retention), and the eval targets and judge in
`zorzo-api/config/evals.yaml`. A test holds every rule value a corpus document states to its owner there.

`zorzo-api/contracts/sse-v1.schema.json` is the stream's schema, generated from the events, and zorzo-site's tests
check their recorded streams against a copy of it that the stream recorder refreshes.

`zorzo-api/infra/` holds the Dockerfile, one target per image, the compose file, the systemd units and timers for
the retention, the snapshots, the nightly eval and the weekly full eval, and the Terraform for the Cloudflare edge.

The backend runs on one VPS, reached only through a Cloudflare Tunnel, and the front is on Cloudflare Pages, on the
free plan (ADRs 0018, 0019, 0020). The project documents live in `zorzo-api/docs/`; the series "How this was built"
walks through them.

# Tests

`zorzo-api/tests/` holds the suite, run with pytest against a real Postgres and never a paid model. The fakes in
`zorzo-api/tests/fakes/` stand in for OpenRouter, Turnstile, the alerter, LangSmith and UptimeRobot:
`FakeOpenRouter` at `zorzo-api/tests/fakes/openrouter.py:86` is a local server the LiteLLM Router calls as if it
were the provider, scripted per model.

The tests cross the real seams: the ask route over the fake provider, the ingest and eval commands as subprocesses,
the dashboard through Django's test client, and every stream event against the committed schema. An architecture
test runs the import contracts. Real model calls happen only in eval runs.
