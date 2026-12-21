# 10: The eval judge kept off 4-bit builds

**Status:** done

**What to build:** F03-T09 gave the eval judge's config OpenRouter's provider filters and recorded which provider
serves each judge call, but its agreement check on a judge of 8 bits or more (Hyperbolic, bf16) failed on
conciseness (0.833 against `JUDGE_AGREEMENT_MIN`; the same items in both languages, and correctness's item 3 in both),
so the judge kept its 4-bit-capable config (09's `judge-agreement.md`, owner's decision 2026-12-21). The conciseness
prompt was fitted to Wafer's nvfp4 build in F03-T08.

- Find why the full-precision judge disagrees on those items and reword the conciseness prompt (and the correctness
  prompt, if its miss has the same cause) without fitting it to the sample alone.
- Adopt 09's filter (`quantizations: [int8, fp8, fp16, bf16, fp32]`, ceiling 0.10 / 0.50, checked against the
  endpoints that day) once the agreement check passes on it, and record the check.

**Blocked by:** 09 The eval judge's provider pinned and recorded.

- [x] **AC1** · The agreement check on the filtered judge passes, every picked judged metric at or above
  `JUDGE_AGREEMENT_MIN`, recorded with the providers that served it.
- [x] **AC2** · `config/evals.yaml`'s judge holds the filter and the measured agreement.
- [x] **AC3** · A failed item's report line names the missed claim number(s) and the judge's and the label's value,
  never the text (added by the plan).
