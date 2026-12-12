# Plan for F02-T46: Language retry names the language

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The language check's single retry (LLD "6.4 Answer contract and verification", "Language check") gets a user
line that names the languages in words, from a new domain field, and one log line per retry, so the next
pre-release run shows what each retry did; the retry also shows the model its first answer. Diagnosis and run:
`../27-gateway-config-and-agent-nits/eval-run.md`.

One thing the diagnosis doesn't say: zorzo's answer prompt already names the language in words ("`pt` is
Brazilian Portuguese", `answer.md`), and the retry's messages held no first answer: the model was told "your
answer was not in `pt`" about an answer it couldn't see, so the retry was close to a fresh draw of the same
answer. Naming the language (AC1) may not be enough alone, so the retry now carries the first answer in the
model's turn (owner's decision, 2026-12-12; "Decisions").

## Criteria

### AC1

**Mark:** HTTP test, plus unit test

**Scenario:** Given a Portuguese question whose answer's claims the detector reads as English at or above
`LANGUAGE_DETECT_MIN`, when the answer stage is asked again, then the last user line of the retry names the
language the claims were read in and the answer language by their names in the domain's `language_names` and
their codes ("English (`en`)", "Brazilian Portuguese (`pt`)"), and the message before that line is the first
answer's contract JSON in the `assistant` role, after the answer's own messages unchanged; the same for a repair
read in English, with the repair's messages and the first repair. Given a
domain whose `language_names` misses one of its `languages`, adds a code it doesn't declare, or has a blank name,
when the domain loads, then it stops with a `DomainError` naming the code.

**Planned test:** HTTP, `tests/api/test_answer.py`, "an answer in another domain language is asked again once" and
"a repair in another domain language is asked again once", each asserting the line names both languages in words
and codes (today they assert only `"pt" in` the line), that the next-to-last message is the first answer's JSON as
`assistant`, and that the messages before it are the step's own; unit, `tests/core/test_prompts.py`, "the language
retry line names both languages" (zorzo's and the sample domain's names, through `language_retry_messages`, with
the first answer's turn before the line); unit, `tests/core/test_domain.py`, "language names must match the
domain's languages" (missing, extra, blank).

### AC2

**Mark:** HTTP test, plus unit test

**Scenario:** Given the language check fires, when the retry's call ends, then exactly one `language_retry` line is
logged at `info` with `step`, `language`, `first_read`, `second`, `second_read` and `kept`, holding the values of
the table under "Edge, failure and partial cases", and no other field of its own (the configured processors add the
level, the time, `trace_id` in the API and `case` in an eval run): not the question, the claims, the gap or the
line sent to the model. The cases: a second answer read in the answer language (kept second); one read still in the
first language (kept second, verified and published); one that abstains; one with no claim; a retry cut at
`after_answer` (`second` `none`, kept first); a detector that fails on the second answer (`second_read` null, kept
second); the `repair` step's retry. Given a check that doesn't fire (claims read in the answer language, outside
the domain, below `LANGUAGE_DETECT_MIN`, or the detector fails on the first answer), then no `language_retry` line
is logged. Given an eval run, when a case's retry logs its line, then the line carries `case` (`<dataset>/<id>`).

**Planned test:** HTTP, `tests/api/test_answer.py`, "each language retry logs one line without text"
(parametrized over the second answer: Portuguese, English, abstained, no claim; asserts the exact key set and
values, and that no claim text, gap or question appears in any value), "a repair's language retry logs its
step", and "a check that doesn't fire logs no retry line" (the existing "a language outside the domain never
asks again" case); unit, `tests/core/test_answer_deadlines.py`, "a language retry cut at its deadline keeps the
first answer" asserts the `language_retry` line with `second` `none` in place of `language_retry_skipped`, and
"a detector failing on the second answer logs no reading" (a detector fake that raises on its second call);
unit, `tests/evals/test_runner.py`, "a case's log lines carry its case" (`capture_logs` with
`merge_contextvars`, structlog 26.1's `processors` argument).

### AC3

**Mark:** document

**Scenario:** Given the plan commit, when the reviewer reads `docs/lld.md`, then "6.4 Answer contract and
verification", "Language check" says what the retry line names and where the names come from, "Language retry
log" gives the event, level, fields and values and what is never logged, "3. Cross-cutting implementation
concepts", "Configuration", domain values, defines `language_names` and its load check, and "Logs" says an eval
run's lines carry `case` and that the language retry is `info`; "Language check" also says the retry carries the
first answer in the model's turn and that a second answer is verified whatever its language, each with the
owner's decision of 2026-12-12; and the text matches this plan's decisions.

### AC4

**Mark:** document (run record)

**Scenario:** Given the code PR merged and the owner's go-ahead in the chat, when the pre-release run runs from
`main` on the next candidate corpus version (24: this task moves `load_domain`'s line, which the "Understanding
the code" posts cite, see "Data change"), then `eval-run.md` in this folder records it as F02-T27's record does
(command, corpus, eval set, judge, time, key usage before and after, summary, the gated metrics with en and pt
`language_match`, the report), plus every `language_retry` line of the log with its case. A failed run is
recorded too; what follows it is the owner's decision. No agent starts the run without the go-ahead: it is
billable.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. The new log line and
the domain field are recorded in the LLD (AC3), not in the contract.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **The names come from a new domain field, `language_names`** (owned by the task): `domain.yaml` gains
  `language_names: {en: English, pt: Brazilian Portuguese}`. **This is a domain config change**
  (`DomainConfig`, zorzo's and the test domains' `domain.yaml`). Rejected sources:
  - the `languages` values (`english`, `portuguese`): they are Postgres text search configuration names, not
    names a model reads; a language without its own configuration uses `simple`, and `portuguese` doesn't say
    Brazilian. Coupling the model's wording to the search configuration would make one change the other;
  - a mapping in the core: the core names no language (F01-T14, `test_the_core_names_no_language`);
  - a library (`langcodes`, `pycountry`): it gives "Portuguese", not the domain's "Brazilian Portuguese", and
    the core would still name languages. The task builds no infrastructure, so no other library verdict is
    needed;
  - turning each `languages` entry into an object (`{search: portuguese, name: ...}`): one place per language,
    but every reader of the configuration mapping (vector store, ingest, gate, examples) would change for a
    name only the agent reads.
- **The load check.** `DomainConfig` requires `language_names`, with exactly the codes of `languages` and a
  non-blank name each; otherwise `load_domain` raises `DomainError` naming the code, so the API, the ingest and
  the eval command stop before serving or writing. So "a language with no name" never reaches a request: the
  core reads `language_names[code]` with no fallback to the code alone, which would bring back the line this
  task removes.
- **The line's wording** (owned by the task): `LANGUAGE_RETRY` in `services/prompts.py` becomes "Your answer was
  in {read_name} (`{read}`), not in {name} (`{language}`). Write it again with the same JSON, every claim only
  in {name}, whatever language the passages use." It names the language read as well, since the check only
  fires for a domain language, which always has a name; "whatever language the passages use" repeats
  `answer.md`'s own rule, because English passages are the likely cause. The names are trusted domain config,
  filled with `str.format` like the code today.
- **`answer.md` is not touched.** Its "(`en` is English, `pt` is Brazilian Portuguese)" stays: a `$language`
  name slot would change the first answer's prompt for every question, which this task doesn't own (F02-T14
  review nit L50 stays kept). The two copies are held together by `test_prompts.py`, which reads the names from
  `language_names` instead of its own map (F02-T14 review nit L56's suggested fix, a test-only change).
- **The log line** (owned by the task): one event, `language_retry`, at `info`, logged in
  `_asked_in_language` after the retry's call returns, for both steps. It replaces `language_retry_skipped`
  (F02-T27), which becomes `second: none`, so a retry is always one line. `info`, not `warning`: the retry is the
  check working, not a failed call (LLD "Logs" now says so). Fields: `step` (`answer` | `repair`), `language`
  (answer language code), `first_read` (the code the check read in the first answer), `second` (`none` |
  `abstained` | `no_claims` | `claims`), `second_read` (code or null), `kept` (`first` | `second`). Only
  codes and fixed words: never the question, the claims, the gap or the model's line. Skipped, cut and failed
  are one value, `none`: `ctx.call` returns None for all three, and the gateway's `model_call_failed` lines and
  the eval call record (`answer_language`) already tell them apart.
- **The second reading** uses the check's own rule (`detected_language` at `LANGUAGE_DETECT_MIN`) on the second
  answer's joined claims, so the log reads what the check would read, and a later rule on it would too. It keeps
  any language at or above the threshold (`es` included), not only the domain's: the log is for diagnosis.
  The local detector costs no model call.
- **The eval run binds `case`.** Today an eval run's lines carry no trace id or case, so a retry line couldn't
  be tied to its case. `run_eval` binds `case=<dataset>/<id>` with `structlog.contextvars.bound_contextvars`
  around each `_run_case` call (cases run one after another), at the call site so `runner.py:727`, which the
  "Understanding the code" posts cite, doesn't move. Every line of the case gets it (the judge's
  `model_call_failed`, `eval_defense`); the case id is eval-set text, not a visitor's.
- **`_in_another_language` returns the code it read** (`_other_language(...) -> str | None`), so the log's
  `first_read` and the line's `read` come from the one detection the check already makes.
- **Review loop.** The diff touches logs and configuration, so the loop of `AGENTS.md`, "Git conventions",
  includes the security review (the "never logged" rule of LLD "Logs" against the new fields). Merge tier:
  medium (code, tests, domain config, corpus text): the owner authorizes the code PR. The records PR of AC4 is
  low.
- **A second answer still in another domain language is verified and published** (the task's third owned item;
  owner's decision, 2026-12-12): today's rule (F02-T17's "One language retry, then publish") stays, so the visitor
  keeps a verified answer; it is revisited after the AC4 run, whose `language_retry` lines show whether a second
  answer still comes back in English. Discarded: abstaining (the visitor loses a verified answer, and the gate
  would pass only by hiding the miss), keeping the first answer (both in the wrong language), a second retry (one
  more paid call on the judge's deadline), ending search-only (a new `degraded` reason, a contract change).
- **The retry shows the model its first answer** (owner's decision, 2026-12-12): the messages are the step's
  own, then the first answer's contract as JSON (`AnswerContract.model_dump_json()`, the parsed contract, not the
  raw stream with its prose or fences) in the `assistant` role, then the user line; for `repair`, the repair's
  messages and the first repair. The model gets a concrete answer to translate instead of an answer it can't see.
  Cost: one answer's tokens more on input (at most `ANSWER_WORDS_MAX` words of claims). The first answer is the
  model's own output on the same passages, so it adds no new untrusted text; it never reaches the visitor or a
  log by this path.

## Edge, failure and partial cases

What each case leaves: the answer verified next, and the log line. `language` is `pt` in every row; `first_read`
is the domain language the check read (`en`).

| Case | Answer verified | `second` | `second_read` | `kept` |
| --- | --- | --- | --- | --- |
| Second answer with claims, read `pt` | second | `claims` | `pt` | `second` |
| Second answer with claims, still read `en` | second (owner's decision, 2026-12-12) | `claims` | `en` | `second` |
| Second read outside the domain (`es`) or below `LANGUAGE_DETECT_MIN` | second | `claims` | `es` / null | `second` |
| Detector fails on the second answer (`language_detection_failed` at `warning`, as today) | second | `claims` | null | `second` |
| Second answer abstains | first | `abstained` | its claims' reading, else null | `first` |
| Second answer with no claim | first | `no_claims` | null | `first` |
| Retry skipped (no time left before `after_answer`), cut by it, or the chain fails | first | `none` | null | `first` |

- **The check doesn't fire, no line:** claims read in the answer language, in a language outside the domain,
  below `LANGUAGE_DETECT_MIN`, or the detector fails on the first answer (`language_detection_failed`); an
  answer with no claim text; a draft that held the canary (`L5`, no check); a cached answer (no answer step).
- **Repair path:** the same check, retry, table and line with `step: repair`; a repair that returns nothing is
  not checked (as today) and logs no line.
- **Contract fallback:** a first answer from `_ask_contract` is checked like a streamed one (as today).
- **A run cut while the retry waits** (the visitor leaves, or the request's deadline, which comes after
  `after_answer`): the step never ends, so no line; `deadline_exceeded` is logged as today.
- **A language with no name:** impossible past load (see "The load check").
- **`second_read` is read whenever the second answer has claim text**, whatever `second` says (an abstaining
  answer may carry claims); it decides nothing, only the log.
- **Implementer's decision:** none left open; where the field values' constants live (`nodes.py` or
  `services/language.py`) is a placement choice, not a behavior.

## Files and interfaces

- `packages/core/src/rag_core/domain.py`: `DomainConfig.language_names: dict[str, str]`, required; a model
  validator (codes equal to `languages`', names non-blank).
- `domains/zorzo/src/domain_zorzo/domain.yaml`: `language_names` with a comment (the names a model reads; not
  the search configuration).
- `packages/core/src/rag_core/agent/context.py`: `AgentContext.language_names: Mapping[str, str]` and
  `AgentServices.language_names` (required, passed by `context()`).
- `apps/api/src/rag_api/ask.py`, `apps/evals/src/rag_evals/wiring.py`: pass `domain.language_names`.
- `packages/core/src/rag_core/services/prompts.py`: `LANGUAGE_RETRY` (new wording);
  `language_retry_messages(answer, first, language, read, names)`: the step's messages, `first` (the first
  answer's contract JSON) as `assistant`, then the line.
- `packages/core/src/rag_core/agent/nodes.py`: `_other_language(answer, language, ctx) -> str | None` replaces
  `_in_another_language`; `_asked_in_language(first, prompt, language, read, ctx, step)` builds the messages
  with the first answer's turn and the line, logs
  `language_retry`; the field values as module constants (`RetrySecond` and `Kept` literals).
- `packages/core/src/rag_core/evals/runner.py`: `bound_contextvars(case=...)` around `_run_case` in `run_eval`.
- `domains/zorzo/src/domain_zorzo/corpus/understanding-the-code-request-en.md` and `-pt.md`: the
  `domain.py:<line>` reference of `load_domain` moves with the new field (the line-reference test).
- `docs/features/02-transparency/tasks/14-model-eval-per-stage/review-nits.md`: L56's status (records commit).
- `docs/lld.md` (plan commit).

## Existing tests that change

- `tests/api/test_answer.py`, "an answer in another domain language is asked again once" and "a repair in
  another domain language is asked again once": the line's assertion becomes the AC1 names, the repair test
  compares `messages[:-2]` with the repair's (the first repair's turn and the line follow), and both assert the
  `assistant` turn holds the first answer's JSON.
- `tests/core/test_answer_deadlines.py`, "a language retry cut at its deadline keeps the first answer": asserts
  the `language_retry` line (`second: none`) instead of `language_retry_skipped`.
- `tests/core/test_prompts.py`, "zorzo's answer prompt names its languages and allows no other": reads the
  names from `load_domain("zorzo").language_names` instead of its own map.
- `tests/core/test_domain.py`, "the core names no language": also checks the `language_names` values.
- Test domains and builders gain `language_names` (data only, no expected value): `tests/fixtures/domains/
  domain_sample/domain.yaml` (`en: English`, `es: Spanish`), the `domain.yaml` strings in
  `tests/core/test_domain.py` and `tests/api/test_startup.py`, `DomainConfig(...)` in `tests/ingest/test_gate.py`,
  and the `AgentContext` builders (`tests/fakes/agent.py`, `tests/core/test_graph.py`,
  `tests/core/test_stream_draft.py`).
- "The second answer is published whatever its language" and "the language retry is recorded as its own
  call" keep their expectations (owner's decision 1A; the fake provider ignores the extra turn).

## Data change

The corpus: the two "Understanding the code" request posts' `domain.py` line reference, which makes candidate
version 24 for the AC4 run (no other corpus text changes). No seed or backfill.

## Commits

zorzo-api, branch `bugfix/f02-t46-language-retry-names-the-language`; each code commit passes
`uv run pytest tests/core tests/api tests/evals -q` on the files it touches:

1. `feat: name each domain language` (`language_names`, its load check, the test domains, the corpus line
   reference; AC1's domain test).
2. `fix: name the languages and show the first answer in the language retry` (AC1).
3. `feat: log each language retry` (AC2, the eval run's `case`).
4. `docs: record the F02-T46 nit status`: F02-T14 L56, the task's AC1 to AC3 checkboxes.

Then, after the merge and with the owner's go-ahead, the AC4 run and its records PR (`eval-run.md`, AC4's
checkbox, Status "done").

## Documents updated

- `docs/lld.md`, "6.4 Answer contract and verification", "Language check": the retry carries the first answer
  (or first repair) as JSON in the model's turn before the line; the line names the language read and the
  answer language by `language_names` and code, and asks for every claim in the answer language; the second
  answer is verified whatever its language, now with the owner's decision of 2026-12-12 and its revisit.
- `docs/lld.md`, "6.4 Answer contract and verification", "Language retry log" (new item): the `language_retry`
  line, its level, fields, values and what is never logged.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Configuration", domain values: `language_names`
  and its load check.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Logs": an eval run's lines carry `case`; the
  levels line says the language retry is `info`.
