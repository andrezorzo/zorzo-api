# Residual risk (F05-T35)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A short, common question word that isn't on Snowball's stop list ("can", "let") is an asked stem, so a claim word that only starts like it ("candidate" from "can") is marked when the passages state neither, which counts in the `question_word` lines (the check only logs, owner's decision, 2026-12-24). | Decision 3 accepted that a word sharing only a beginning may be marked, and Decision 2 takes the stop words from Snowball's list as it is; the claim is marked only when the word is also missing from its passages, and a mark changes no answer. (code review, 2026-12-24) | A later task that acts on the marks (a repair) reading such prefixes as additions. |
