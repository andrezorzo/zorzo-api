# Review nits left for later

Findings the F02-T12 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `packages/core/src/rag_core/adapters/pgvector_store.py` | `1 - (c.embedding <=> CAST(:vector AS vector))` is written in the SELECT, the WHERE and (as distance) the ORDER BY. | Compute it once in an inner subquery if the SQL is touched again. | open |
| `packages/core/src/rag_core/services/stream.py` | `excerpt()` splits the whole chunk text for each hit to keep 160 characters. | Bound the input before splitting, keeping the cut rule. | open |
| `packages/core/src/rag_core/services/stream.py` | The hard cut can split a combining sequence or an emoji ZWJ sequence; a cut can leave punctuation before the mark (`foo,...`). | Cut on grapheme boundaries and trim trailing punctuation, if the corpus ever needs it. | open |
| `apps/dashboard/pages/views.py` | `detailed_sources` re-reads the raw hits for `excerpt` though `_sources()` already built each `_Source` with it. | Compute the flag from the built sources. | kept (F02-T24): computing it from the built sources needed a stored `retrieved` flag on `Source`, which the review rejected as derivable state; reading `hits` is the simpler form |
| `apps/dashboard/pages/templates/pages/trace.html` | The detailed and older tables repeat the rank and document cells. | One shared include for the common cells. | fixed (F02-T24) |
| `apps/dashboard/pages/static/pages/styles.css` | Column widths and card grid areas use `nth-child` selectors although the cells have classes; the narrow `.found--detailed td` repeats rules of `.found td`; the label uses literal px. | Target the cell classes; drop the repeats. | fixed (F02-T24) |
| `tests/dashboard/test_trace_page.py` | The two `jsonb_set(… jsonb_array_elements … WITH ORDINALITY)` updates repeat the same SQL skeleton. | A `rewrite_retrieval(conn, trace_id, expr)` helper. | fixed in F02-T20 |
| `tests/dashboard/test_trace_page.py` | The `RERANKED` comment says no hit passes the vector floor, but the AC1 question's trace has one similarity of 0.598. | Fix the comment. | obsolete: the comment is true of QUESTION's four hits (the test expects "—" for each); the 0.598 similarity is in `ask_vector_question`'s trace, which the comment now names (F02-T20) |
| `tests/api/test_trace.py` | The similarity is compared with `pytest.approx` default tolerance against float4-stored vectors. | Set an explicit tolerance. | fixed: the similarity check has an explicit `abs=` (`FLOAT4_ABS_TOLERANCE`), in zorzo-api #<n>. (F02-T21) |
| plan deviation | The plan says no fixture passage is long enough to be cut; the FAQ "Experience" passage (182 characters) is, so the expected literals carry its cut excerpt. The HTML-escaping check of the excerpt is its own test, `test_a_stored_excerpt_is_escaped`, instead of a case in `test_stored_text_is_escaped`. | None; recorded. | Obsolete: a record of a plan deviation whose suggested fix is "None; recorded". (F02-T19) |
