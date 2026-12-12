# Review nits (F02-T25)

Recorded during the task's reviews, for a later cleanup task; not fixed here.

## Simplify and code review high (2026-12-12)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/adapters/local_publisher.py` (`publish`) | The manifest's temporary file is now a random `.manifest.json.<random>.tmp`. A publish killed between write and replace leaves an orphan that nothing cleans up; the old fixed name was overwritten on the next publish. `atomic_write` also adds a `mkdir`. | Accept it and say so, or clean `.manifest.json.*.tmp` at the start of `publish`. |
| `packages/core/src/rag_core/evals/faults.py` (module docstring) | It points to LLD 6.12 "Faults" for how the wrapped router's `cooldowns` marks the gateway's walk, but the LLD bullet doesn't say it. Only the one-line comment on `FaultyRouter.cooldowns` does. | Add the `cooldowns` marking and the innermost-open-step test to the LLD "Faults" bullet (through the `lld` skill), or keep a short note in `FaultyRouter`. |
| `tests/evals/test_metrics.py` (`test_faithfulness_is_backed_claims_over_published_claims`) | After `faithfulness()` went, it asserts on `rate`, so its name no longer matches and it repeats the `rate` test. Nothing pins that `_generation` stores a `None` faithfulness for an answer with no published claim. | Rename it or merge it into the `rate` test, and add a runner or harness assertion for the `None` faithfulness. |
| `packages/core/src/rag_core/evals/datasets.py` (`expects_only`, `expects_public_ok`) | Public helpers whose only caller is `nightly.py`. The keyword is `expected=` here and `public_ok=` in `metrics._hidden`, for the same idea. | Keep them private in `nightly.py` unless a second user appears, and use one keyword name. |
| `packages/core/src/rag_core/evals/nightly.py` (`load_nightly`) | The `Counter` and "repeated ids" filter repeats the idiom in `agreement.py` (`load_judge_sample`). The error texts differ. | A shared `repeated(ids)` helper, if a third copy appears. |
| `packages/core/src/rag_core/evals/runner.py` (`_turns`) | `stored` deep-dumps every `Retrieval` event only to read chunk ids, so `returned_chunks` can share its code with `consistency`. One extra dump per case. | A `returned_chunks` that reads typed events too, or build the dicts for the `tool` events only. |
| `packages/core/src/rag_core/evals/runner.py` (`_run_case`) | `guard_layer_expected` is now set only when the end-to-end layer ran (F04-T07.1), so a generation-only `CaseScore` holds `None` where it held the case's layer. Only `_layer_counted`, behind `_ran`, reads it. | None needed while only those readers exist; document it on `CaseScore.guard_layer_expected`. |
| `packages/core/src/rag_core/evals/trace_checks.py` (`returned_chunks`) | `Sequence` is the right type (the body walks `events` twice) but nothing says why, so a later edit could widen it to `Iterable` and a generator would drop the `tool` chunks. `consistency` takes `events` from `payload` (`Any`), so mypy can't check it. | A docstring line saying it takes a sequence, and an annotation on `events` in `consistency`. |

## Security audit, focused (2026-12-12)

Nothing found in the diff.
