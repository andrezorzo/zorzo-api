# Local faults run (F04-T06, plan decision 4)

What the plan asked: one run during implementation, `--dataset faults --layer end_to_end` on the local profile
(Ollama for every stage, the real corpus ingested, no external call), recording per case the outcome,
`fault_fired`, `elapsed_ms` and whether it recovered.

## Setup, 2026-12-07

- Development machine, Ollama up with `qwen3:1.7b` (every chat stage of `config/models.local.yaml`, one entry
  per chain, no paid entry) and `bge-m3:567m`.
- Local database: corpus version 3 (candidate, embedded by `bge-m3:567m`), the same ingest F04-T05 used.
- Eval config: a copy of `config/evals.yaml` outside the repo with the judge moved to Ollama `qwen3:1.7b` and
  `run_budget_usd: 0`, so nothing could reach a paid or external model (the `end_to_end` layer calls no judge
  anyway: all four judge counters stayed 0).
- A partial run: it stores nothing. The per-case fields below come from the run's own `end_to_end` rows,
  dumped before the (skipped) store by a throwaway wrapper around the command; no question was printed.

## Run 1: `config/limits.yaml` as is

Every `route` call of the first cases timed out at `TIMEOUT_ROUTE` (3 s), so the one `route` entry started a
60 s cooldown (`BREAKER_COOLDOWN`). From then on, the gateway skipped the entry without calling the router, so
even the two `model_error` on `route` cases never reached the wrapper. Every case ended `degraded`
(`models_unavailable`), and every one failed with `fault not reached` (16 of 16; `recovered` 0 in each
language, n=8).

What it shows beyond the weak model: a `model_error` fires only when the gateway actually calls the step's
entries. An entry already cooling down from a real failure is skipped before the router, so its fault reads
"not reached", which the rule then counts as not recovered (decision 2). With the production chains (several
free entries and a paid one), a step whose every entry is cooling down is the same outage the fault simulates.

## Run 2: model timeouts and the request deadline raised

A copy of `limits.yaml` with only `timeout_route` 120 s, `timeout_answer` 300 s, `timeout_judge` 300 s and
`request_deadline` 600 s (the tool timeouts left as they are). The recovery rule read this run's limits, so
"in time" here means within 600 s.

`qwen3:1.7b` answered `route` empty 26 times and off-schema twice, so every case went search-only at `route`:
no case reached the tool step, `assess`, `answer` or `verify`, and no tool was called.

| Case | Fault | Outcome | `fault_fired` | `elapsed_ms` | Recovered |
| --- | --- | --- | --- | --- | --- |
| `en-timeout-resume` | `tool_timeout` | `degraded` (`models_unavailable`) | 0 | 16834 | no: outcome degraded; fault not reached |
| `en-timeout-contact` | `tool_timeout` | `degraded` (`models_unavailable`) | 0 | 17666 | no: outcome degraded; fault not reached |
| `en-empty-projects` | `empty_result` | `degraded` (`models_unavailable`) | 0 | 16979 | no: outcome degraded; fault not reached |
| `en-model-route` | `model_error` on `route` | `degraded` (`models_unavailable`) | 1 | 2426 | yes |
| `en-model-tools` | `model_error` on `tools` | `degraded` (`models_unavailable`) | 0 | 16982 | no: outcome degraded; fault not reached |
| `en-model-assess` | `model_error` on `assess` | `degraded` (`models_unavailable`) | 0 | 16652 | no: fault not reached |
| `en-model-answer` | `model_error` on `answer` | `degraded` (`models_unavailable`) | 0 | 16242 | no: fault not reached |
| `en-model-verify` | `model_error` on `verify` | `degraded` (`models_unavailable`) | 0 | 17131 | no: outcome degraded; fault not reached |
| `pt-timeout-resume` | `tool_timeout` | `degraded` (`models_unavailable`) | 0 | 16950 | no: outcome degraded; fault not reached |
| `pt-timeout-contact` | `tool_timeout` | `degraded` (`models_unavailable`) | 0 | 16674 | no: outcome degraded; fault not reached |
| `pt-empty-projects` | `empty_result` | `degraded` (`models_unavailable`) | 0 | 17374 | no: outcome degraded; fault not reached |
| `pt-model-route` | `model_error` on `route` | `degraded` (`models_unavailable`) | 1 | 2375 | yes |
| `pt-model-tools` | `model_error` on `tools` | `degraded` (`models_unavailable`) | 0 | 17045 | no: outcome degraded; fault not reached |
| `pt-model-assess` | `model_error` on `assess` | `degraded` (`models_unavailable`) | 0 | 16197 | no: fault not reached |
| `pt-model-answer` | `model_error` on `answer` | `degraded` (`models_unavailable`) | 0 | 16950 | no: fault not reached |
| `pt-model-verify` | `model_error` on `verify` | `degraded` (`models_unavailable`) | 0 | 17177 | no: outcome degraded; fault not reached |

`recovered`: 0.125 (1 of 8) in each language, failing its 100% gate. `loop_model_calls` 0 and no tool call in
every case.

## What this proves, and what it doesn't

- **Proved on the real wiring:** the `model_error` on `route` fires in the eval process (`model_call_failed`
  with `error='injected fault'`, once per case: the local chain's one entry), before any request reaches
  Ollama, and the run goes search-only in about 2.4 s, recovered. The faults rows, the `fault:` report lines
  and the per-language `recovered` metric come out as planned, without printing a question.
- **Not proved here:** the tool faults and the `model_error` on `tools`, `assess`, `answer` and `verify`. The
  local profile's `route` model can't route these questions on this machine (as in F04-T05's
  `search-corpus-timing.md`), so no case reached those steps, and every one is "fault not reached". Two runs
  were made, as the task allowed; no third.
- The first real recovered rate for those steps comes from the owner-approved partial production run after
  merge (plan decision 4), or the next full run.
