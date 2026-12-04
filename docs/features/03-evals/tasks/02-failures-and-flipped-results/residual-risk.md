# Residual risk — F03-T02

## A hidden question's answer stays on the page

A `public_view` case expecting `public_ok` false shows its question as the hidden placeholder, but the row's
expected and given answer stay on `/dash/evals`, folded. An answer could repeat or paraphrase what the hidden
question held.

Accepted by André on 2026-12-04 (code review, round 1), for consistency with the trace page, which hides a
hidden question and still shows its claims (LLD "Dashboard pages", `/dash/t/<id>`). The stored answer is the
published claims only, which passed the publish checks of LLD "6.4 Answer contract and verification", the same
text a visitor sees.
