# Residual risk (F05-T35)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A short, common question word that isn't on Snowball's stop list ("can", "let") is an asked stem, so a claim word that only starts like it ("candidate" from "can") is marked when the passages state neither. | Decision 3 accepted that a word sharing only a beginning may be marked, and Decision 2 takes the stop words from Snowball's list as it is; the claim is marked only when the word is also missing from its passages. (code review, 2026-12-24) | `question_word` lines in the logs or an eval run whose marked words are such prefixes, removing claims the passages back. |
