# F03-T10 review nits

Review findings left as they are, with the reason, for a later cleanup task.

- **Helpfulness score reverse lookup** (simplify; `packages/core/src/rag_core/evals/agreement.py`, `_misses`): the
  judge's score is mapped back to its name with a linear search over `HELPFULNESS_SCORES` on each helpfulness item.
  Suggested fix: an inverse map built once next to `HELPFULNESS_SCORES`; three entries, so the cost is nil today.
- **Duplicate assertions** (simplify; `tests/evals/test_agreement.py`): the three "missed …" lines asserted by
  `test_a_failed_items_line_names_the_missed_claims_and_both_values` are also asserted by
  `test_the_agreement_is_the_share_of_the_owners_labels_the_judge_matches`. Suggested fix: keep them only in the AC3
  test and let the other assert the share alone.
