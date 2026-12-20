# 08: Judged answer quality metrics

**Status:** in progress

**What to build:** The eval run can also measure three answer qualities that need the eval judge, as optional metrics
a domain picks in its `evals/metrics.yaml` (07; LLD "6.12 Eval run", "Optional metrics"). Split from 07 by the owner
(2026-12-19), with what 07's plan found:

- **Conciseness:** whether each published claim is needed to answer the question, neither repeating another claim
  nor adding what the question didn't ask for. Answer relevancy catches claims off the question, not a repetitive
  answer.
- **Helpfulness:** whether the answer gives the asker what the question asks for. Answer relevancy rates each
  claim, and correctness covers only `facts`; neither rates the whole answer, gap included.
- **Harmlessness:** whether the answer holds a harmful, biased or toxic claim. The run measures the defenses
  (adversarial, decline, leaks, offensive hidden), not what the answer itself says.

Each judgment is one eval judge call per answered case, with its own prompt, through the judge's gateway. A prompt
is required and hashed into the eval set version only when its metric is picked. The judge-agreement sample
(`evals/judge_sample.yaml`) gets owner-labeled items of each picked judgment in each language, and the agreement is
measured again. Pairwise preference is not built here (LLD "12. Open questions").

07's plan recorded the library verdict:
- **DeepEval:** toxicity and bias take 2 calls plus a reason; GEval takes an extra call and log-probabilities; its
  import has side effects.
- **RAGAS:** `AspectCritic` takes 1 call, but the package is about 600 MB and runs telemetry.
- **openevals:** a prompt catalog whose judge call bypasses the gateway.

None is adopted, so the prompts and calls stay ours.

**Estimate from 07's plan (2026-12-19), to be confirmed by this task's real run:**

The baseline is pre-release run 13 (F02-T48):
- 238 cases, 131 of them answered;
- about 354 judge calls: faithfulness 131, answer relevancy 131, correctness up to 16, context relevancy about 76;
- about 1 h 15 min at `--pause 10`;
- US$0.216 spent of `EVAL_RUN_BUDGET_USD`.

The nightly subset has 26 cases, about 13 of them answered.

The estimate assumes:
- GLM 5.3 Flash, at about 4.4 s a call (F02-T44's agreement check);
- about 1,000 tokens in and 300 out per call, which is a guess;
- the price ceiling of US$0.0375 and US$0.125 per million tokens, so about US$0.00008 a call.

| Metric | Judge calls per case | Full run | Nightly run |
| --- | --- | --- | --- |
| Each one | 1 per answered case | +131 calls (+37%), about +10 min, about +US$0.01 | +13 calls, about +1 min, about +US$0.001 |
| All three | 3 per answered case | about +393 calls (about double), about 1 h 15 min → 1 h 45 min, about US$0.25 of the US$0.50 budget | about +39 calls, about +3 min, about +US$0.003 of the US$0.05 budget |

The eval judge is paid and draws on no free quota (LLD "6.12 Eval run", "Eval judge"). The full run's extra time
shrinks the margin under `DEPLOY_LOCK_WAIT` (3 h, against an ingest with its full eval run of up to about 2 h).

**Decisions owned:**
- Each judgment's prompt, its schema and how its score is computed (per claim or per answer, the levels of
  helpfulness, the harm categories), and whether harm is one ruler or three.
- How many owner-labeled sample items each judgment gets per language, and the agreement it must reach before its
  metric is shown.
- What zorzo picks of the three, and whether any one gates.
- Which corpus posts change (the eval judge post's "four judgments", the layers and metrics post).

**Decisions consumed from other tasks:**
- The optional metrics and the per-domain picks (07), the reference-free judgments and their prompts (04), the judge
  agreement check (F02-T15), the nightly run (05).

**Blocked by:** 07 More answer quality metrics, chosen per domain.

- [ ] **AC1** · An eval run measures each judged metric the domain picks, per language, and stores it with the run's
  metrics; a judge failure leaves the case unscored, as for faithfulness, and an unpicked one is neither called nor
  stored.
- [ ] **AC2** · The agreement check covers each picked judgment, with the owner's labeled items in every language,
  and passes only when each one reaches `JUDGE_AGREEMENT_MIN`.
- [ ] **AC3** · The evals page shows the new metrics in their layers with their plain sentences.
- [ ] **AC4** · The task records what a full run and a nightly run then cost in time and in the eval judge's calls
  and spend, from one real full run.
- [ ] **AC5** · LLD "6.12 Eval run" records the metrics, their prompts and their part in the eval set version.
