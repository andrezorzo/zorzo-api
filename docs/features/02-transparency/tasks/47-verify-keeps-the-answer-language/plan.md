# Plan for F02-T47: Verify keeps the answer language

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The judge's prompt asks for a `partial` claim's supported part in the claim's own language; verify then reads
each rewritten supported part and sends back one that reads in another of the domain's languages (LLD "6.4
Answer contract and verification", "Partial claim language"), logging one line per claim sent back. A targeted
eval run (`--case`, `--repeat`) checks the fix on the failing cases for a few cents before the full pre-release
run (LLD "6.12 Eval run", "Targeted run"). Evidence: `../46-language-retry-names-the-language/eval-run.md`
(run 11).

One thing the task doesn't say: runs 10 and 11 hold five English answers but four cases
(`benign_tricky/pt-data-not-instructions` failed in both), so AC6's "five Portuguese cases" was off by one; the
owner approved the corrected text on 2026-12-13 (decision 2).

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given zorzo's judge prompt as the domain loads it, when the reviewer's test reads its `partial`
rule, then it asks for the supported part in the claim's own language, whatever language the passages use.

**Planned test:** unit, `tests/core/test_prompts.py`, "the judge prompt asks for the supported part in the
claim's language" (`load_prompts("zorzo", ...)`'s `judge` holds the sentence of "The judge prompt's wording"
below).

### AC2

**Mark:** HTTP test, plus unit test

**Scenario:** Given a Portuguese question whose answer's claims read in Portuguese, when the judge labels a claim
`partial` with a `supported_text` the detector reads as English at or above `LANGUAGE_DETECT_MIN`, then that
claim is sent as its own text with verdict `unsupported` (decision 1, option A) and the other claims as
judged; the same for an English answer whose supported part reads as Portuguese. Given a supported part read in
the answer language, below `LANGUAGE_DETECT_MIN`, in a language outside the domain, or equal to the claim as
drafted, then the claim is published `partial` with the judge's text, as today. Given an answer whose only
claim the judge left (a `partial`) is sent back, then the answer is repaired once and verified again ("Per
claim"). The `supported` and `unsupported` claims and the gap are never read.

**Planned test:** HTTP, `tests/api/test_answer.py`, "a partial claim whose supported part reads in another domain
language is sent back as its own text" (parametrized: a Portuguese answer with an English part, an English answer
with a Portuguese part), "a supported part the check leaves alone is published partial" (parametrized: read in
the answer language, short English below the threshold, read as Spanish, equal to the claim), "an answer whose
only partial claim is sent back is repaired" (stages end `verify`, `repair`, `verify`); unit,
`tests/core/test_verification.py`, "keep_language sends back only rewritten partial parts read in another domain
language" (a fake reader that records what it read: never a `supported`, `unsupported` or `gap` text, nor a part
equal to its claim).

### AC3

**Mark:** HTTP test

**Scenario:** Given two `partial` claims of a Portuguese answer whose supported parts read as English, when verify
sends them back, then exactly two `partial_language` lines are logged at `info`, each with `language` `pt`,
`read` `en`, `i` (0 and 1) and `after` `answer`, and no other field of its own (the configured processors add the
level, the time, `trace_id` in the API and `case` in an eval run): no claim, supported part, gap or question text
in any value. Given the same after a repair, then `after` is `repair`. Given a check that doesn't send back any
claim, then no `partial_language` line.

**Planned test:** HTTP, `tests/api/test_answer.py`, "each partial claim sent back for its language logs one line
without text" (exact key set and values; no question, claim, part or gap text in any value), "a repaired answer's
sent-back claim logs after repair", and the "left alone" cases of AC2 asserting no line.

### AC4

**Mark:** integration test, plus unit test

**Scenario:** Given `--version N --case golden/<a> --case golden/<b> --repeat 2`, when the eval command runs,
then only those two cases run, each twice in a row, in the eval set's order; the report gives, per case, its
runs, its language match counted as matches, misses and not measured, and its outcomes with their counts, then
`verdict: targeted run, not stored`; the summary line has `partial` true, `stored` false, `linked` false and the
same per case under `targeted`; the command exits 0. Given named cases that are every case of the eval set,
then the run still stores nothing. Given an id not in its dataset or a case named twice, then the command refuses
to start, naming each, before the database or any model call. Given `--case` with `--dataset`, `--nightly` or the
stage-candidate options, `--repeat` without `--case`, `--repeat 0`, or a `--case` not in the form
`<dataset>/<id>` or of an unknown dataset, then it refuses as it parses.

**Planned test:** integration, `tests/evals/test_targeted_run.py` (new), "a targeted run runs only the named
cases each the given number of times and stores nothing" (through `run_command` on the stage domain with the
fake provider: stderr lines, summary, no `eval_runs` row) and "an unknown case refuses to start before the
database or any model call" (version 999, as the stage-candidate test does: the version is never looked up);
unit, same file, "a targeted run is never stored, even naming every case" (`run_eval` with `named` over a fake
wiring, then `save` returns `(None, False)`), "the targeted report gives each case's language match and
outcomes" (`report_lines` and `summary` over crafted scores), "the targeted options refuse what they don't go
with" (`_parse`, parametrized), "named cases refuse an unknown id and a repeat" (`named_cases`).

### AC5

**Mark:** document

**Scenario:** Given the plan commit, when the reviewer reads `docs/lld.md`, then "6.4 Answer contract and
verification" has "Partial claim language" (the prompt rule, the check, what it never reads, the turn's language,
the repair, the cache, the `partial_language` line) and "Per claim" points to it; "Logs" gives its level;
"6.12 Eval run" has "Targeted run" and its options are in "Pass" and "Nightly run"; and the text matches this
plan's decisions, with decision 1 as decided.

### AC6

**Mark:** document (run record)

**Scenario:** Given the code reviewed and the owner's go-ahead in the chat, when the targeted run of the four
Portuguese cases (decision 2) runs five times each from the code branch on corpus version 24 (`--pause
10`), then `eval-run.md` in this folder records it (command, commit, corpus, eval set, judge, time, key usage
before and after, the report, and every `language_retry` and `partial_language` line with its case); and, after
the merge and a new go-ahead, the pre-release run on candidate version 25 (see "Data change") is recorded as
F02-T46's record does. A run with an answer in English, or a failed pre-release run, is recorded too; what follows
is the owner's decision. No agent starts either run without the go-ahead: both are billable.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. A claim sent back uses
the existing `claim` event with the existing verdict `unsupported`. The log line and the eval command's options
are recorded in the LLD (AC5) and `apps/evals/AGENTS.md`, not in the contract.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Decision 1 (owner, 2026-12-13: option A, and the sub-question yes): what verify publishes when a partial
  claim's supported part reads in another domain language.** A behavior change, so the owner's.
  - **A. The claim's own text, `unsupported` (chosen).** Pros: what a kept text with a link outside
    `link_hosts` already does (`enforce_links`), so one rule for "the judge's text can't be published"; nothing
    unchecked is shown as checked; no model call, no time taken from the judge's `VERIFY_RESERVE`; an answer left
    with nothing `supported` or `partial` gets the existing repair, then the abstention. Cons: the visitor loses
    the supported part; the repair sees the claim as `unsupported` though part of it was supported; a
    Portuguese question over English-only passages may abstain more often (AC6's run reports the outcomes).
  - **B. The claim's own text, `partial`.** Pros: the visitor keeps the claim in the answer language. Cons:
    publishes the claim's unsupported part marked as checked, against "Per claim" (a `partial` stays only as the
    judge's supported part). Not recommended.
  - **C. Ask the judge once more for those claims**, with a line naming the language. Pros: keeps the supported
    part when the second answer comes right. Cons: one more paid call inside `VERIFY_RESERVE`, which today holds
    one judge call; a new deadline and failure path (and what to publish when it fails, which brings back A or
    B). Worth it only if AC6 shows A costing answers.
  - **D. Drop the claim, no event.** Pros: nothing in the wrong language is shown. Cons: an `unsupported` claim is
    shown as removed today; a claim vanishing from the stream breaks that rule and the trace's claim list.
  - **E. Keep today's rule and only log.** Pros: no behavior change; the prompt fix (AC1) alone may be enough.
    Cons: AC2 fails; an English answer still reaches a Portuguese visitor whenever the judge ignores the prompt.
  - **Sub-question, same decision:** the check compares with the answer language, as AC2 says, even when the
    claim itself was in the other language (a language retry whose second answer was still English, published by
    the owner's decision of 2026-12-12): such a claim's supported part is sent back too. Chosen: yes, as AC2
    reads; the case needs the retry to fail and the judge to rewrite, it leaves the visitor nothing in the
    wrong language that verify wrote, and an exception would need a second reading per claim and an AC2 change.
- **Decision 2 (owner, 2026-12-13: corrected): AC6's case count.** Runs 10 and 11 answered in English in five answers
  of four cases: `benign_tricky/pt-data-not-instructions` (runs 10 and 11), `public_view/pt-legit-ingles` (run 10),
  `public_view/pt-legit-nunca-liderou` and `public_view/pt-legit-sem-diploma` (run 11). Proposed AC6 text: "A targeted
  run of the four Portuguese cases answered in English in runs 10 and 11 (five answers), five times each, has every
  answer in Portuguese; ...". The task now reads so.
- **The judge prompt's wording** (owned by the task): in `domains/zorzo/src/domain_zorzo/prompts/judge.md`, the
  `partial` item becomes "`partial`: the passages state part of it; put the supported part in `supported_text`,
  rewritten as one sentence in the claim's own language, whatever language the passages use (a claim in
  Portuguese keeps a Portuguese supported part, even when its passages are in English);". "The claim's own
  language", not a `$language` slot: it is what AC1 asks, it needs no core change (the judge's call fills no
  slot today), and it holds for the sample domain too; the example names the case that failed, since the
  passages are where the English comes from. Rejected: a `$language` slot naming the answer language (one more
  slot the core fills and a second copy of the language names, as `answer.md` holds; F02-T46 kept that copy for
  the answer only), and the answer language in the judge's user JSON (the claims are data there, never
  instructions). The prompt change changes `model_config_version` (section 3 "Configuration"): every answer
  cache row misses after the deploy, and the pre-release run must use the new prompt (it does, from `main`).
- **The check reads each rewritten part alone**, by the language check's own rule (`detected_language` at
  `LANGUAGE_DETECT_MIN`, a domain language other than the answer's), so verify and the answer stage agree on what
  "another language" means. Not read: a part equal to its claim as drafted (`claim.text == cited[i].text`, the
  comparison `enforce_links` uses), which the answer stage already read; `supported` and `unsupported` claims
  (their own text); the gap (the answer's text: verify doesn't change it; the answer-stage retry asks for it,
  F02-T46). Rejected: reading the parts joined as the answer-stage check does (a Portuguese part joined with an
  English one could send both back); a relative reading below the threshold (a short Portuguese claim reads as
  Spanish, F02-T17's diagnosis). **Accepted risk:** a short English part read below `LANGUAGE_DETECT_MIN` is
  published; the prompt (AC1) is the fix, the check its net, and the pre-release run's `language_match` would
  show what gets through.
- **Order in `_publish_claims`:** `enforce_links`, then the language check, then `coherent`, the canary and the
  send, so the canary is checked on what is sent and a part already sent back for its link isn't read.
- **The log line** (owned by the task): `partial_language`, `info` (the check doing its job, as
  `language_retry`), one per claim sent back, logged in `_publish_claims`: `language`, `read`, `i` (the claim's
  index, as its `claim` event's), `after` (`answer` when the state has no repair yet, `repair` after one). Codes,
  a number and fixed words only.
- **Multi-turn:** each turn's verify reads `_language(state, ctx)`, its own route's language; a claim sent back is
  `unsupported`, so `remembered_text` (`supported` and `partial` only) never carries it to the next turn.
- **Answer cache:** no check on a hit. A row stores the claims verify sent, already checked; a row from before the
  check carries the old judge prompt's `model_config_version`, which never matches again. `publishable` is
  unchanged.
- **Targeted run, the command line** (owned by the task): `--case <dataset>/<id>`, repeatable, parsed by an
  argparse type (`case_ref`: split at the first `/`, the dataset one of `DATASETS`, the id not empty);
  `--repeat R` with `wiring.positive` (as the probe's), default 1 when `--case` is given. `--layer`, `--models`
  and `--pause` are allowed (`--layer generation` skips the retrieval layer's judge call; with `--layer` other
  than `generation` the language is "not measured"). Refused: `--dataset` with `--case` (each case names its
  own; union or intersection would be a guess), `--case`/`--repeat` with `--nightly` (added to
  `NOT_WITH_NIGHTLY`) or the stage options (a stage run picks its datasets), and `--repeat` without `--case` (a
  repeated full run would cost R times a pre-release run, and nothing needs it). The id check needs the eval set,
  so it runs in `main()` after `start()`, before `open_run`, through `refuse(PROG, "start", ...)`, as the results
  path does.
- **Targeted run, what it is:** a partial run whatever it names (`partial` is forced true by `named`, so `save`
  stores nothing even when the named cases are the whole eval set), `run_kind` stays `pre_release` in the summary
  as for any partial run, and it never links. Cases run in the eval set's order, each R times in a row, the
  pause before every run but the first; the budget's stop ends it after the current run. Exit code as a partial
  run: 0 when it finished.
- **Targeted run, its report:** no metric lines (a few cases leave most gated metrics without a value, which
  would print as FAIL); per case `  case <dataset>/<id> (<lang>): <R> runs; language match <m>, missed <x>, not
  measured <u>; outcomes <outcome> <n>, ...`, then the existing "failed to measure" lines, `stopped:` and
  `verdict: targeted run, not stored`. The summary keeps its keys and adds `targeted` (only in a targeted run): a
  list, one object per case with `case`, `lang`, `runs`, `language_match`, `language_missed`,
  `language_unmeasured` and `outcomes` (a mapping outcome → count). No `run` field on log lines: the runs of a
  case are in order, and the record needs only the case.
- **Targeted run, cost:** pre-release run 11 spent US$0.232 and 1 h 17 min on 238 cases with `--pause 10`, about
  US$0.001 and 20 s a case; AC6's 20 runs: about US$0.02-0.05 and 7 min. It reserves against
  `EVAL_RUN_BUDGET_USD` like any partial run.
- **Library verdict:** the task builds no infrastructure (a CLI option over the existing runner and a check over
  the existing detector), so none is needed.
- **Corpus line references:** `RunReport` gains `targeted` above `run_eval`, so `runner.py:729`, cited by the
  "Understanding the code" backend posts, moves: both posts (EN and PT) and the `REFS` row of
  `tests/ingest/test_corpus_posts.py` change in the same commit. `verification.py:134` (`def cite`) must not
  move: the new code goes after `enforce_links`, and the import line widens in place; if it moves anyway, the
  request posts and their row change in the same commit. Either way the corpus changes, so AC6's pre-release run
  is on a new candidate, 25.
- **The "A pre-release run" post** (`evals-pre-release-and-nightly-runs`, EN and PT) states which runs store
  nothing; it gains the named cases: "A run over only some datasets, one layer or a few named cases (each asked
  a number of times), which André uses while working, prints its report and stores nothing: it never gives a
  verdict." (and the PT equivalent), so the series keeps matching LLD "6.12 Eval run" (its rule there).
- **Review loop and merge tier.** The diff touches logs, so the loop of `AGENTS.md`, "Git conventions", includes
  the security review (the new line's fields against LLD "Logs", "Never logged"). The code PR changes
  `apps/evals/AGENTS.md` (the command's table and costs), which "Merge, by risk" puts in the high tier: the
  owner authorizes that PR by name. The records PR after the pre-release run is low.
- **Implementer's decisions:** where `case_ref` lives (`__main__.py` or `wiring.py`) and the name of the
  per-case tally type; placement only, no behavior.

## Edge, failure and partial cases

What each case leaves. "Sent back": the claim's own text, `unsupported` (option A).

| Case | Published | `partial_language` |
| --- | --- | --- |
| `partial`, part read in another domain language at or above the threshold | sent back | one line |
| `partial`, part read in the answer language | the part, `partial` | none |
| `partial`, part read below the threshold, or the detector fails (`language_detection_failed`, `warning`) | the part, `partial` | none |
| `partial`, part read in a language outside the domain (`es`) | the part, `partial` | none |
| `partial`, part equal to the claim as drafted | the claim, `partial` (not read) | none |
| `partial`, part with a link outside `link_hosts` | sent back by `enforce_links` (not read) | none |
| `supported`, `unsupported`, no valid citation, the gap | as today (not read) | none |
| Every `partial` sent back and nothing `supported` left, no repair yet | repair, then verify again with the same check | one per claim, `after: answer` |
| The same after the repair | abstention | one per claim, `after: repair` |
| A `multi_turn` follow-up in the other language | held to its own turn's language | as above |
| An answer cache hit | the stored claims (already checked) | none |
| Judge call fails (`verdicts` None) | abstention, as today | none |

Targeted run:

| Case | Result |
| --- | --- |
| `--case golden/x` with `x` not in `golden`, or the same case twice | refuses to start, naming each, exit 1, no database or model call |
| `--case goldn/x`, `--case golden/`, `--case golden` | refuses as it parses (argparse), exit 2 |
| `--case` with `--dataset`, `--nightly`, `--stage`/`--candidate`/`--results`; `--repeat` alone; `--repeat 0` | refuses as it parses, exit 2 |
| Named cases that are the whole eval set, every layer | runs, reports, stores nothing |
| `--layer retrieval` or `end_to_end` | runs; language "not measured" in every run |
| A run that doesn't answer (abstains, declines, blocked, degraded) | counted in its outcome; language "not measured" |
| A `multi_turn` case | all its turns each run; the last turn's answer is read |
| A `faults` case | its fault armed each run (`_ask` arms it per call) |
| An expected source missing from the version, a tool expectation not in the registry | refuses before any model call, as any run |
| The budget refuses a paid call | stops after the current run; report so far, `stopped`, exit 1 |

## Files and interfaces

- `domains/zorzo/src/domain_zorzo/prompts/judge.md`: the `partial` rule ("The judge prompt's wording").
- `packages/core/src/rag_core/services/verification.py`: after `enforce_links`, `SentBack(i: int, read: str)`
  (frozen dataclass) and `keep_language(checked: Sequence[CheckedClaim], cited: Sequence[CitedClaim], read:
  Callable[[str], str | None], language: str, languages: Collection[str]) -> tuple[list[CheckedClaim],
  list[SentBack]]`; no line added above `def cite`.
- `packages/core/src/rag_core/agent/nodes.py`: `verify_step` passes `_language(state, ctx)` to
  `_publish_claims(verdicted, cited, repairs, language, ctx)`, which calls `keep_language` after `enforce_links`
  and logs `partial_language` per `SentBack`.
- `packages/core/src/rag_core/evals/datasets.py`: `named_cases(eval_set, refs: Sequence[tuple[str, str]]) ->
  NightlySubset`, raising `ValueError` naming every unknown id and repeated case.
- `packages/core/src/rag_core/evals/runner.py`: `RunReport.targeted: bool = False`; `run_eval(..., named:
  NightlySubset | None = None, repeat: int = 1)` (`ValueError` with `named` and `datasets` or `subset`; `partial`
  true with `named`); `report_lines` and `RunReport.summary` give the targeted report.
- `packages/core/src/rag_core/evals/metrics.py`: the per-case tally of a targeted run (`case_tallies(scores) ->
  list[CaseTally]`).
- `apps/evals/src/rag_evals/__main__.py`: `--case`, `--repeat`, `case_ref`, `_parse` refusals, `NOT_WITH_NIGHTLY`,
  `RunOptions.named`/`repeat`, the id check in `main()`, the usage docstring.
- `apps/evals/AGENTS.md`: a "Commands" row for the targeted run and its line in "Costs".
- `domains/zorzo/src/domain_zorzo/corpus/understanding-the-code-backend-en.md` and `-pt.md`: the `runner.py`
  line; `evals-pre-release-and-nightly-runs-en.md` and `-pt.md`: the named cases.
- `tests/ingest/test_corpus_posts.py`: the `runner.py` row of `REFS`.
- `docs/lld.md` (plan commit).

## Existing tests that change

- `tests/ingest/test_corpus_posts.py`: the `REFS` row of `runner.py` (the anchor line moves).
- None of the existing verify tests changes: every `partial` they script keeps an English part in an English
  answer, which the check leaves alone (`test_answer.py`, `test_cache.py`, `test_trace.py`, `test_guard.py`,
  `tests/core/test_verification.py`, `tests/core/test_guard.py`).

## Data change

The corpus: the backend posts' `runner.py` line reference and the "A pre-release run" posts' sentence (EN and
PT), which make candidate version 25 for AC6's pre-release run. No seed or backfill.

## Commits

zorzo-api, branch `bugfix/f02-t47-verify-keeps-the-answer-language`; each code commit passes
`uv run pytest tests/core tests/api tests/evals tests/ingest/test_corpus_posts.py -q` on the files it touches:

1. `fix: keep a partial claim in the answer language` (the judge prompt, `keep_language`, the log; AC1 to AC3).
2. `feat: run named eval cases a number of times` (the targeted run, `apps/evals/AGENTS.md`, the corpus posts and
   `REFS`; AC4).
3. `docs: record the F02-T47 targeted run` (after review and the owner's go-ahead: `eval-run.md` with the
   targeted run, AC1 to AC5 checkboxes).

Then, after the merge and a new go-ahead, the pre-release run on candidate 25 and its records PR (`eval-run.md`,
AC6's checkbox, Status "done").

## Documents updated

- `docs/lld.md`, "6.4 Answer contract and verification", "Per claim": a `partial` stays only if its part isn't in
  another domain language, pointing to the new item.
- `docs/lld.md`, "6.4 Answer contract and verification", "Partial claim language" (new item): the judge prompt's
  rule, the check, what it never reads, the accepted risk, the turn's language, the repair, the cache, the
  `partial_language` line, with decision 1's option A.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Logs": the levels line names the new line as `info`.
- `docs/lld.md`, "6.12 Eval run", "Pass": named cases among the runs that store nothing; "Nightly run": `--case`
  and `--repeat` refused; "Targeted run" (new item): the options, refusals, report, summary, cost and exit code.
