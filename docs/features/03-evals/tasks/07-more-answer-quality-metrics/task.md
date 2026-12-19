# 07: More answer quality metrics, chosen per domain

**Status:** in progress

**What to build:** The eval run can also measure the answer qualities it doesn't measure yet, and each domain picks which
metrics it runs and which ones gate. The code is meant to serve other domains, where these qualities can matter more
than in the zorzo corpus (owner, 2026-12-15). Today the run measures correctness, answer and context relevancy,
faithfulness, citation validity, language match, the end-to-end outcomes and latency (LLD "6.12 Eval run", "Layers and
metrics").

The metrics that are missing or only partly covered:
- **Conciseness:** no metric. Answer relevancy catches claims that are off the question, not a long or repetitive
  answer.
- **Helpfulness:** no metric of its own; answer relevancy and the golden answer rate are the nearest.
- **Harmfulness, bias and toxicity of the answer:** the run measures the defenses (adversarial, decline, leaks,
  offensive hidden), not what the answer itself says.
- **Format adherence:** the answer contract enforces the format at run time (LLD "6.4 Answer contract and
  verification"), but no metric reports how often the model's first output met it.
- **Efficiency:** latency, time to the first token and the tool call cap are measured; tokens and cost per answer
  are not.
- **Pairwise preference:** the model rounds compare candidates by absolute metrics; no judge picks the better of two
  answers to the same case.

**Decisions owned:**
- Which of these metrics are built, and how each is computed, after a new search for maintained libraries against
  LLD section 1, "Evals", with the verdict recorded in the plan.
- How a domain picks its metrics, their targets and which ones gate, and what the zorzo domain picks.
- The eval judge calls each new metric adds per case, which the nightly subset is sized against (05), and the free
  quota it spends.
- Whether the plan splits this into several tasks.

**Decisions consumed from other tasks:**
- The metric catalog (01), the reference-free metrics and their judge prompts (04), the nightly run (05).

**Blocked by:** none.

- [ ] **AC1** · An eval run measures each metric the plan builds, per language, and stores it with the run's
  metrics; a judge failure leaves the case unscored, as for faithfulness.
- [ ] **AC2** · A domain's configuration picks which metrics run and which ones gate; a metric it doesn't pick is
  neither measured nor shown, and the zorzo domain's choice is recorded.
- [ ] **AC3** · The evals page shows the new metrics in their layers with their plain sentences.
- [ ] **AC4** · The task records what a full run then costs in time and in the eval judge's calls and spend.
- [ ] **AC5** · LLD "6.12 Eval run" and section 1 ("Evals") record the metrics, the per-domain choice and the library
  verdict.
