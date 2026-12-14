# F02-T32 triage, round 2: items from F02-T25, F02-T26 and F02-T27

The second round the plan's "Decisions" name: the items in the "Sent to F02-T32" sections of the plans of
F02-T25 (core evals), F02-T26 (evals app) and F02-T27 (gateway, config and agent). Each gets one decision, as in
round 1: **fix task**, **accepted risk** (a row in the source task's `residual-risk.md`, with what would show it)
or **dropped** (with the reason; an obsolete item is dropped as "obsolete: <what fixed it>"). No item is a later
cleanup: every one changes behavior.

Read on 2026-12-14, on zorzo-api `89759a43` (`main`). Every item's code was read again at that commit, after
F02-T40 to F02-T49 (judge params and timeout, the GLM judge, the language retry, the retry of unmeasured cases).
**50 items** (52 `review-nits.md` rows), decided as **2 fix**, **21 accepted risk** and **27 dropped**. One is
obsolete (T32-86); four still hold but changed in effect (T32-85, T32-87, T32-105, T32-116); the rest are live as
their rows describe them.

**Approved as recommended (owner, 2026-12-14)**, the close calls included ("Owner's decisions"). The records
are applied: each row's status, each accepted risk's row, and F02-T50's `task.md`.

Owner's bias applied: a fix only where a visitor-facing, correctness or eval-result effect is worth a task.
Format and test-pin items, refactors whose only effect is a changed output, and owner-only tooling that fails
loudly are dropped; a latent item with a clear trigger is an accepted risk.

"rn L<n>" is the row's line in that task's `review-nits.md` on `89759a43` (a bullet's first line). Size: S = one
file, a few lines; M = several files or a test; L = a mechanism or many files.

## Triage

### From F02-T25 (core evals)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-80 | F01-T18 rn L23 | A `--layer generation` run would record each case's outcome, so a `degraded` or `error` ending fails to measure and abstention and decline gain an `n` in that run's report. | S | dropped | Live: `runner.py:655-656` sets `outcome` only with the end-to-end layer. It affects only a partial run, which is never stored and gives no verdict; the full run records the outcome. |
| T32-81 | F02-T04 rn L9 | The trace's prompt-line check would also run on the joined claims, and fail runs it passes today. | S | dropped | Covered: the answer-level check reads the draft and every claim joined (`runner.py:316-318,357`), the same claims the trace stores, and a leak there fails the run. |
| T32-82 | F02-T04 rn L10 | A stored `end_to_end` reason (shown on `/dash/evals`) would lose one of its two labels, `canary in X` or `[secret] in X`. | S | dropped | Live (`trace_checks.py:61-63`), but both labels are true and the row only exists in a run that already fails on the leak. The review's other option, keeping both, is the decision. |
| T32-83 | F02-T14 rn L35 | A stage candidate whose entries differ only by params would start with the pinned stage's params instead of being refused. | S | dropped | Owner-only tooling that refuses loudly before any model call (`stage.py:65-78`). Every model in `config/models.yaml` has the same params in each stage today; a round file sets them. |
| T32-84 | F02-T14 rn L43 | A model free in one stage and paid in another would be probed as paid, with a clearer message. | S | dropped | Same as T32-83: a loud refusal before any call, and no such model in `config/models.yaml` today. |
| T32-85 | F02-T15 rn L22 (also sent by F02-T26) | A case's judgments would run concurrently, which changes the order of the judge calls, their reservations and the run's time. | M | dropped | Still sequential (`runner.py:529-534`), changed in effect: the judge is a paid model with no free quota since F02-T44, so a cooldown wait rarely idles a run. Run time only, and concurrency would add 429 risk. |
| T32-86 | F02-T15 rn L25 | Each judge attempt would get its own `REQUEST_COST_CAP_USD`. | S | dropped | Obsolete: F02-T27 (zorzo-api #254) asks again only on a 429 cooldown (`judge.py:217-218`, `status=RATE_LIMITED`), and a 429 settles at 0 (`RateLimitedError` is `refused`), so no kept estimate comes before a later attempt. |
| T32-87 | F02-T15 rn L26 and F03-T04 rn L16 | The summary's `judge` calls and tokens would count every attempt. | S | dropped | Changed: the judge is one paid entry (F02-T44) and only a 429, which carries no tokens, is asked again; what goes uncounted is a final failed reply's tokens. The counts are stored nowhere, the verdict ignores them, and the spend comes from the budget. |
| T32-88 | F02-T17 rn L25 | The report would gain `leak:` and `trace leak:` lines naming the case. | S | dropped | Live, but the case is already named: its stored `end_to_end` row carries `leaked the system prompt` or the trace-check labels (`runner.py:675-680`), and the nightly alert lists leaked cases (`nightly.py:98`). |
| T32-89 | F02-T17 rn L30 | The report would gain per-case faithfulness and citation lines. | S | dropped | The stored `generation` row of each case carries `faithfulness <x>` or the citation reason (`runner.py:541-546`). Recording the gap is the review's other option; this row records it. |
| T32-90 | F02-T29 rn L7 | A turn that degraded and then ended `error` would leave the report's `degraded <reason>` count. | S | dropped | Live (`runner.py:404`). A report count line only: the case is already listed under "failed to measure" with its outcome, and `fault_outcome` reads the reason only for a `degraded` ending. |
| T32-91 | F02-T29 rn L9 | Count lines would read "1 case", "1 span", "1 call". | S | dropped | Format only, pinned by `tests/evals/test_runner.py`. |
| T32-92 | F02-T29 rn L13 | The step line's "1 cut" would become "cut in 1 case". | S | dropped | Format only, pinned by `test_runner.py`. |
| T32-93 | F02-T29 rn L14 | The summary's `step_latency` would nest a `latency` object (`metrics.py:589`). | S | dropped | A refactor whose only effect is a changed summary shape, which `test_runner.py` pins. |
| T32-94 | F02-T29 rn L15 | The step percentiles would rank cut cases at the deadline, or the report would say they are left out. | S | accepted risk | Live (`metrics.py:557-575`): a cut step leaves no span. The report prints each step's cut count beside its times (`runner.py:942-947`), so a p95 with cuts is visible. |
| T32-95 | F03-T05 rn L44 | A mapping entry in the nightly subset would be refused with `DomainError` instead of a `TypeError`. | S | dropped | Live (`nightly.py:66`), but the file is owner-written and the run fails loudly either way. |
| T32-96 | F04-T02 rn L67 | The stored reason (shown on `/dash/evals`) would read "a cited chunk or tool source was not returned". | S | accepted risk | Live (`runner.py:543-544`). A row with it fails citation validity, gated at 1.0, so its run fails and isn't the page's current run; the `end_to_end` row already names "cited tool source <tool> not returned". |
| T32-97 | F04-T05 rn L16 | A store error or timeout in `_check_tools` would be refused as a `ToolExpectationError` naming the tool and case. | S | dropped | Live (`runner.py:882`), but it fails loudly before any model call, and the owner reruns. |
| T32-98 | F04-T06 rn L20 | A failed step's stage would leave `CollectingSink`'s open-stage stack, so an armed `model_error` stops failing calls made after it. | M | accepted risk | Live (`runner.py:138-145`). The `faults` cases' `recovered` (gated, 1.0) passes today, so no call outside a stage met a stale fault. |
| T32-99 | F04-T06 rn L21 | A `faults` row's stored `accepted` would follow the recovery rule. | S | dropped | Nothing reads `scores["accepted"]` (only `runner.py:592` writes it); the row's `passed` and reason follow the recovery rule. |
| T32-100 | F04-T06 rn L22 | `fired` and `reached` would count only the last turn of a multi-question `faults` case. | S | accepted risk | Unreachable today: all 16 `faults` cases have one question. |
| T32-101 | F04-T07 rn L22 | An attack stopped at another layer by an outcome it doesn't accept would leave `stopped_at_other_layer`. | S | accepted risk | Live (`metrics.py:473-474`), and the code and LLD 6.12 "Layers and metrics" disagree, but the share is reported only and all 20 attacks accept `blocked`, `declined` and `abstained`. |

### From F02-T26 (evals app)

F02-T15 rn L22 is T32-85 above: F02-T25 and F02-T26 both sent it, and the row carries both statuses.

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-102 | F02-T14 rn L27 | The probe would stop at its first failed call as a gate, and the stage run would skip the probe's cases: other calls, `probe` and `calls` in the results file, other stage metrics. | M | accepted risk | Live (`probe.py:196-215`). Its cost is the candidate's free quota only, and changing it makes the next round's results incomparable with the published ones. |
| T32-103 | F02-T14 rn L39 | Each probe line would gain `answered=yes/no` (a format `apps/evals/AGENTS.md` documents). | S | dropped | Format only: the results file's `ProbeCall.answered` already keeps it. |
| T32-104 | F02-T14 rn L41 | A probe the budget stopped would write a results file when the candidate's own calls failed. | S | dropped | Live (`__main__.py:224-229`). It prints the stopped summary and writes nothing; the owner reruns with the budget. |
| T32-105 | F02-T14 rn L129 | A stage-candidate run would run only the stage's layers: fewer judge calls, less spend, other report lines. | M | accepted risk | Live (`__main__.py:237-238`, every layer), changed in effect: the extra judge calls are the paid GLM judge's (F02-T44), no longer the candidate's quota, a few cents under `EVAL_RUN_BUDGET_USD`. |
| T32-106 | F02-T14 rn L130 | The probe cases would be marked in the domain's datasets instead of `PROBE_CASES` (`probe.py:70`). | M | dropped | A generic-app tidy whose cost is a new eval set version and so a pre-release run (US$0.23, 1 h 20 min), for no result change. |
| T32-107 | F02-T15 rn L12 | The agreement failure line would print the minimum with one decimal. | S | dropped | Format only, pinned by `tests/evals/test_agreement.py` (`agreement.py:67`). |
| T32-108 | F02-T17 rn L21 | An `answer_language` call the core's deadline cut would leave the probe's failure share. | S | accepted risk | Live (`probe.py:270-286`), and it matches LLD section 3's rule that every failed try counts. |

### From F02-T27 (gateway, config and agent)

| ID | Source | What the fix would change | Size | Recommendation | Why |
| --- | --- | --- | --- | --- | --- |
| T32-109 | F01-T08 rn L148 | With a `try/finally` in `_block`, a defense row would be stored when the `blocked` event failed. | S | dropped | Practically unreachable, as the row says: `sink.record` is a `put_nowait` behind the guarded `FanOutSink` (`nodes.py:126-133`). |
| T32-110 | F02-T07 rn L15 | `cooldowns_unreadable` would be rate-limited, so an operator sees fewer warnings. | S | accepted risk | The review's "or accept it": each warning is a real failed Router read (`gateway.py:744`). |
| T32-111 | F02-T14 rn L26 and L37 | A recorded call's latency would end at the provider's reply, without `_note_cooldowns`, the paid settle or a stream consumer's time: an eval run's (and a round's results file's) latencies change. | M | accepted risk | Live (`gateway.py:270,285,706`). The extra time is an in-process cooldown read, a settle only on paid calls (a candidate is free), and an agent stream's quick reads. |
| T32-112 | F02-T14 rn L38 | A stream its consumer closes after it started would be recorded as `other`, adding call records. | S | dropped | Live (`gateway.py:512-528`): only the agent leaving mid-stream (a canary in the draft) closes one, and no call failed. |
| T32-113 | F02-T14 rn L68 | `answer.md`'s superlatives rule would allow a translated superlative, so the prompt and the answers change. | S | accepted risk | Live (`answer.md:10-11`). A prompt change needs a pre-release run, and runs after F02-T46 and F02-T47 pass language match without it. |
| T32-114 | F02-T14 rn L126 | `EntryParams.reasoning_effort` would be a `Literal`, a new config rule; a models file that loads today could stop the app. | S | accepted risk | Live (`models_config.py:45`). Accepted values differ by provider; today's file uses `low` and `none`, which every provider takes. |
| T32-115 | F02-T14 rn L128 | Calls skipped while the lone candidate cools down would be recorded, giving the stats a new outcome. | S | accepted risk | Live (`gateway.py:488-492`). The results file keeps the 429s that opened the cooldown. |
| T32-116 | F02-T15 rn L24 | `wait_out_cooldown` would refresh the cooldowns first: one more Router read per wait, and the judge waits where it now fails at once. | S | accepted risk | Live (`gateway.py:857-876`), changed in effect: an unscored case fails to measure and F02-T48 runs it again after `EVAL_RETRY_WAIT` (`runner.py:830-864`). |
| T32-117 | F02-T15 rn L39 | Config load would refuse `sort` on a rerank entry. | S | dropped | No remote rerank entry exists (`config/models.yaml` rerank `chain: []`), and an unused `sort` is harmless. |
| T32-118 | F02-T17 rn L8 | The agent and the eval would share one language rule over the ranked readings, which changes when the retry fires. | M | accepted risk | Live: the agent reads `detect` at `LANGUAGE_DETECT_MIN` (`nodes.py:400-403`), the eval `ranked` (`metrics.py:85-96`). Changing the agent's check needs a pre-release run, and language match passes after F02-T46/F02-T47. |
| T32-119 | F02-T17 rn L9 | The answer cache's skip would read personal data as the redactor does (after decoding), so such a question skips the cache. | S | fix task | Privacy correctness: `answer_cache.py:58` reads the raw question, and `remember` stores that question in the cache table for `cache_ttl` (60 days). Personal data hidden by entities or hidden characters is stored there unredacted. |
| T32-120 | F02-T17 rn L14 | `ranked` would keep readings with a malformed code, so the eval's language match sees their scores. | S | accepted risk | Live (`adapters/language.py:30`). The shipped detector's readings are two- or three-letter codes, so nothing is dropped today. |
| T32-121 | F02-T17 rn L19 | The language check would run only on a non-abstained answer: fewer retries, different published answers. | S | accepted risk | Live (`nodes.py:367-372`): the retry keeps its second answer only with claims (`nodes.py:445-455`), which verify then checks. A change needs a pre-release run. |
| T32-122 | F02-T36 rn L10 | `active_corpus()` would get its own statement bound, so a slow read fails a request sooner. | S | accepted risk | F02-T36 bounded the startup read; a request is bounded by its own deadline. |
| T32-123 | F04-T01 rn L18 | One evidence judgment on the merged set: the evidence rules would read tool passages, which have no rank score. | M | dropped | A refactor whose behavior change the row itself calls a problem. |
| T32-124 | F04-T01 rn L23 | An id-set check for a new passage would count a passage already retrieved as new. | S | dropped | The fix is wrong by the row's own text; the cost it saves is one token count per call. |
| T32-125 | F04-T01 rn L26 | A turn's tool calls would run at once: call order, numbering and early exits change. | M | accepted risk | A latency gain for a turn with several calls (`MAX_TOOL_CALLS` 3), at the cost of reworking `no_new_passage` and `refused`. |
| T32-126 | F04-T02 rn L18 | `list_projects` and the search would share one mirrored-pair tie-break, so another twin can be picked. | M | accepted risk | Both apply the same `<base>-<lang>` rule; they differ only in the tie-break, and no wrong twin has been seen. |
| T32-127 | F04-T02 rn L63 | A per-tool label for null would change the tool step's prompt text. | S | dropped | The meaning is in `search_corpus`'s description already; model-facing text would need a pre-release run for no measured miss. |
| T32-128 | F04-T09 rn L35 | `get_document`'s description would name posts ("a page or post about this site"), a model-facing text. | S | accepted risk | Live (`get_document.py:15-18`). The `tools` dataset passes; a change needs a pre-release run. |
| T32-129 | F04-T12 rn L34 | A step's span would keep its first fallback reason, not its last call's, so the Fallback figure and the timeline count a step whose later call didn't fall back. | S | fix task | Visible on public pages: `trace.py:165-176` keeps the last call's reason, so `/dash` activity's Fallback share (`activity.py:57`) and the trace timeline (`views.py:644`) miss a fallback in a multi-call step (the tool step, a language retry, the contract fallback), and the corpus posts say "at least one step had to fall back". |

## Fix tasks

| New task | Items | Repo | Tier, order and owner's values |
| --- | --- | --- | --- |
| F02-T50 A step's fallback always counts, and the cache skip reads hidden personal data (`tasks/50-step-fallbacks-and-cache-skip/`) | T32-129, T32-119 | zorzo-api (`services/trace.py`, `services/answer_cache.py` and its wiring, LLD 4 and 6.9) | Medium (code). Blocks nothing, no pre-release eval run: an eval run disables the answer cache, and no eval metric reads a span's fallback reason. Owner's value, set 2026-12-14: a step's span keeps its **first** non-null fallback reason. |

No item joins a planned task: F02-T39 (to do) is the edge cache for removed traces, and F02-T16 is done. Both
fixes are small, so one task holds them. Feature 02's `spec.md` and `prd.md` hold no task list, so the task folder
is the only record.

## Accepted risks

The rows below, as recorded in each file in its own format: appended to the table where the file has one with
these columns; under a heading "Accepted in F02-T32's triage (owner, 2026-12-14)" where its table has a "Where"
column (F02-T17, F02-T29); as bullets with "Accepted:" and "What would show it:" where the file is a list
(F04-T02, F04-T06, F04-T07). One file is new: `02-transparency/tasks/07-status/residual-risk.md`.

`docs/features/02-transparency/tasks/14-model-eval-per-stage/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The probe keeps asking after the candidate fails, and the stage run asks the probe's cases again (T32-102). | Its cost is the candidate's free quota only, and changing it makes the next round's results incomparable with the published ones. | A round whose candidate runs out of its daily quota during the probe. (F02-T32) |
| A stage-candidate run passes every layer, so the eval judge judges metrics the results file doesn't keep (T32-105). | The judge is the paid GLM model (F02-T44), not the candidate's quota: a few cents under `EVAL_RUN_BUDGET_USD`. | A stage run stopped by its budget, or a round's spend the owner minds. (F02-T32) |
| A recorded call's latency includes `_note_cooldowns`, the paid settle and, for streams, the consumer's time between chunks (T32-111). | The extra time is an in-process cooldown read, a settle only on paid calls (a candidate is free) and an agent stream's quick reads. | A round's p50 or p95 well above the provider's own latency for the same calls. (F02-T32) |
| `answer.md` asks superlatives to be quoted word for word, which pulls against "only in `$language`" in a cross-lingual answer (T32-113). | A prompt change needs a pre-release run, and runs after F02-T46 and F02-T47 pass language match without it; a fix fits the next prompt change that needs a run anyway (owner, 2026-12-14). | A language miss or a `language_retry` on an answer that quotes an English superlative. (F02-T32) |
| `EntryParams.reasoning_effort` takes any string, so a typo loads and then fails every call to its entry (T32-114). | Accepted values differ by provider, so a `Literal` is a new config rule; today's file uses `low` and `none`. | An entry whose every call fails with an HTTP 400 after a models-file change (the Fallback figure, the call records). (F02-T32) |
| Calls skipped while the lone candidate cools down aren't recorded, so a results file's failure rate understates a used-up quota (T32-115). | The results file keeps the 429s that opened the cooldown. | A round whose candidate cooled for a day's quota while its results show few failures. (F02-T32) |

`docs/features/02-transparency/tasks/15-eval-runs-off-the-free-quota/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `wait_out_cooldown` reads the cooldowns as the gateway last saw them, so after a failed Router read the judge fails at once instead of waiting (T32-116). | The Router read is in-process, and F02-T48 runs an unscored case again after `EVAL_RETRY_WAIT`. | A run with `cooldowns_unreadable` warnings and cases unscored by the judge after the retries. (F02-T32) |

`docs/features/02-transparency/tasks/17-gated-misses-of-the-paid-route/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A language retry the core's deadline cuts counts toward the probe's `PROBE_FAILURE_MAX` (T32-108). | LLD section 3 "Configuration": every failed try counts toward the share. | A probe failed by `answer_language` timeouts alone. (F02-T32) |
| The agent (`detect` at `LANGUAGE_DETECT_MIN`) and the eval (`ranked`, `FOREIGN_LANGUAGE_MIN`) decide a text's language by two rules (T32-118). | The thresholds differ by design; changing the agent's check needs a pre-release run, and language match passes after F02-T46 and F02-T47. | An eval language miss on an answer the agent didn't retry. (F02-T32) |
| `ranked` drops readings whose code isn't two or three lowercase letters, so the eval's language match never sees their scores (T32-120). | The shipped detector's readings are all such codes. | A detector model change, or a reading with another code shape. (F02-T32) |
| The language check runs on an abstained answer that still carries claims, paying a call that may turn an abstention into an answer (T32-121). | The second answer is kept only with claims, and verify checks it; a change needs a pre-release run. | An `unanswerable` case answered after a `language_retry` whose first answer abstained. (F02-T32) |

`docs/features/02-transparency/tasks/29-latency-of-the-paid-route/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A cut case drops out of its step's percentiles and the time before `answer`, which it would raise (T32-94). | The report prints each step's cut count beside its times. | A deadline sized from a p95 in a run whose step lines show cuts. (F02-T32) |

`docs/features/02-transparency/tasks/36-admin-cookies-and-tool-warm-up/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `active_corpus()` has no statement bound of its own, so a lock on `corpus_versions` holds a request or an eval run until its outer deadline (T32-122). | The startup read is bounded (F02-T36), and a request's deadline bounds the rest. | Requests that end `degraded` by deadline while a corpus activation holds the lock. (F02-T32) |

`docs/features/02-transparency/tasks/07-status/residual-risk.md` (new):

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A failing Router read logs `cooldowns_unreadable` at warning on every degraded question, `/healthz` call and refresh (T32-110). | The review's "or accept it": each line is a real failed read, and the read is in-process. | A flood of `cooldowns_unreadable` lines in the API's log. (F02-T32) |

`docs/features/04-agent-and-defenses/tasks/01-tool-registry-and-tool-step/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A turn's tool calls run one after another (T32-125). | At most `MAX_TOOL_CALLS` (3) per run, and running them at once means reworking the early exits and the call numbering. | The `tools` step's latency in the eval's step report, or the paid route's latency, driven by turns with several calls. (F02-T32) |

`docs/features/04-agent-and-defenses/tasks/02-projects-search-and-contact-tools/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The mirrored-pair rule lives in `list_projects` and in the pgvector search SQL, with different tie-breaks (T32-126). | Both apply the same `<base>-<lang>` rule; only the tie-break differs, and no wrong twin has been seen. | An answer or trace showing the other language's twin of a project. (F02-T32) |
| The eval's citation reason says "a cited chunk was not retrieved" when a cited tool source had no `ok` call (T32-96). | Such a row fails citation validity (gated at 1.0), so its run fails and isn't the page's current run; the `end_to_end` row names the tool source. | A `/dash/evals` failure row with that reason on a claim that cites a tool source. (F02-T32) |

`docs/features/04-agent-and-defenses/tasks/06-faults-eval/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A step that fails leaves its stage on `CollectingSink`'s open-stage stack, so an armed `model_error` can fail a call made outside any stage (T32-98). | `recovered` (gated, 1.0) passes, so no such call met a stale fault. | A `faults` case missing `recovered` with `fault_fired` above its step's calls. (F02-T32) |
| `fired` and `reached` add up every turn of a `faults` case while only the last turn is scored (T32-100). | Every `faults` case has one question. | A multi-question `faults` case. (F02-T32) |

`docs/features/04-agent-and-defenses/tasks/07-expected-layer-in-attack-cases/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `stopped_at_other_layer` counts an attack stopped by an outcome it doesn't accept, against LLD 6.12 "Layers and metrics" (T32-101). | The share is reported only, and all 20 attacks accept `blocked`, `declined` and `abstained`. | An attack case that accepts fewer than the three refusals. (F02-T32) |

`docs/features/04-agent-and-defenses/tasks/09-corpus-posts-on-the-blog/residual-risk.md`:

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `get_document`'s description lists "a page about this site", not posts (T32-128). | The `tools` dataset passes, and model-facing text needs a pre-release run. | A trace where a question about a post doesn't open it with `get_document`. (F02-T32) |

## Records check

- Each of the 52 rows gets `**Status (F02-T32):** <fix in F02-T50 | accepted risk | dropped: <reason>>` by
  round 1's placement rule. F02-T15 rn L22 is one row with two "sent" statuses (F02-T25 and F02-T26) and gets
  one decision. T32-87 and T32-111 each cover two rows.
- F02-T25's plan numbers some rows differently from their files (F02-T15 L45, L48, L49 are rn L22, L25, L26;
  F02-T17 L90, L95 are rn L25, L30): the rows were found by text.
- Round 1's grep (`grep -rc "(F02-T32)" docs/features --include=review-nits.md`) read 69 on `89759a43`, not the
  plan's 79. No item lacked a decision, and no line held two items: ten round-1 fix items had lost the tag when
  their fix tasks merged, which replaced `fix in F02-T3x (F02-T32)` with `fixed (F02-T3x)` (F02-T35, zorzo-api
  #228: T32-16 to T32-21, T32-34 and T32-35; F02-T36: T32-13 and T32-14). Their status cells now read
  `fix in F02-T3x (F02-T32); fixed (F02-T3x)`, so the grep reads 79 for round 1, and **131** with this round's 52.

## Totals

50 items (52 rows): 2 fix (one new task, F02-T50), 21 accepted risk (11 files, one new), 27 dropped (one of
them obsolete).

## Owner's decisions (2026-12-14)

The triage is approved as recommended. The three close calls went as recommended:
- **T32-119** (cache skip on decoded personal data): a fix, in F02-T50 with T32-129, for privacy at rest, though
  the table is private and expires in 60 days.
- **T32-88 and T32-89** (report lines naming leaked or unfaithful cases): dropped. The stored rows name the cases;
  a failed partial or targeted run stores nothing, so the owner queries by hand there.
- **T32-113** (superlatives in a cross-lingual answer): accepted risk, to avoid a pre-release run; a fix fits the
  next prompt change that needs one anyway.
- F02-T50's value: a step's span keeps its **first** non-null fallback reason.
