# 51: The dashboard shows what the answers would cost at the paid price

**Status:** in progress

**What to build:** A visitor reading the dashboard sees an estimated cost beside the real one. Today every cost
figure reads US$ 0, since the free tier charges nothing (`public_traces.cost_usd`, `budget_daily`): true, but it
says nothing about what the system spends in tokens. The estimate prices every model call's tokens at the chain's
paid entry's price, the one the budget already uses (`config/models.yaml`, `price` of the `paid` entry; OpenRouter's
gpt-oss-120b at US$ 0.10 per million input tokens and US$ 0.50 per million output tokens on 2026-12-08):

`estimate = input tokens × input_per_mtok / 10⁶ + output tokens × output_per_mtok / 10⁶`

It answers "what would this cost if every call ran on the paid entry", labelled as an estimate, never as spending.
The tokens are already stored per span (`trace_spans`). Found by the owner in the local end-to-end test
(2026-12-14); he chose the paid entry's price over a list price per model (owner's decision, 2026-12-14: no new
prices to keep, and one number with a plain meaning).

**Decisions owned:**
- Where the estimate shows: the average cost per answer, the daily spending chart and each trace (its header and
  its spans), always beside the real cost and marked as estimated.
- Which price prices a stage whose chain has no paid entry, and how a past trace is priced after the paid entry's
  price changes (at the price now, or at the price stored with the trace).
- The estimate never feeds the daily budget, the paid cutoff or the gauge: they stay the real spending
  (`docs/lld.md` 6.2 "Daily budget").

**Decisions consumed from other tasks:**
- The span's tokens and cost (`docs/lld.md` section 4 "Data", `trace_spans`), the budget figures and the average
  cost per answer (section 8 "Dashboard pages", "Budget figures"), the models config's `price` ("Configuration").

**Blocked by:** none.

- [ ] **AC1** · A trace whose calls ran on free entries shows a real cost of US$ 0 and an estimated cost equal to
  its spans' tokens at the paid entry's price (unit test with known token counts; page test).
- [ ] **AC2** · The overview's average cost per answer and the daily spending show the estimate beside the real
  figure, labelled as estimated in both languages, and the gauge and the cutoff still read the real spending
  (page test).
