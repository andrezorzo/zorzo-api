# F04-T11 review nits

Recorded for a later cleanup task; never fixed in this task (AGENTS.md, "Review findings").

## Simplify (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/evals/test_zorzo_eval_set.py:41` | The comment on `"golden": 23` lists the tasks that added a case, so every post task edits it, and its wording already drifted from the earlier one. | Drop the history and keep the "written out from the plan" note above the dict; or, in a task that may change F01-T11's contract, derive the size or keep only a floor plus the per-language parity check. **Status (F02-T22):** fixed. |
| `tests/ingest/test_corpus_posts.py:41-43, 145-148` | Three slug constants and three `Ref(..., "zorzo-api/AGENTS.md")` rows differ only in the slug; the "(F04-T11)" comment will rot like the size comment. | Build the rows with one comprehension over the slugs, or let a `Ref` name several posts. **Status (F02-T21):** fixed: one comprehension over the slugs; the "(F04-T11)" comment is gone, in zorzo-api #<n>. |
| `corpus/how-this-was-built-code-to-merge-{en,pt}.md` | "Building: implement" is the only heading in part 3 that is neither a noun phrase nor a question, which weakens it as a retrieval anchor. | Rename it to a noun phrase at the owner's text review. **Status (F02-T19):** fixed: the heading is "Building: the implement skill" / "Construindo: a skill implement"; no figure of zorzo-site names it. |

## Code review, high, round 1 (2026-12-09)

One important finding, fixed: part 2 said `plan-task` "never commits", while its step 6 makes the plan commit after
André approves. Both languages now say the skill stops without committing and makes the plan commit only after
approval. The finding that the six posts are `reviewed_by_owner: false` is expected until André's review (AC2).

| File | Problem | Suggested fix |
| --- | --- | --- |
| `how-this-was-built-idea-to-spec-{en,pt}.md:19` | "Each step is run by a skill" overstates it: the merge and the status flips aren't skills, as part 3 says. | "Most steps are run by a skill", or name them. **Status (F02-T19):** kept: waits for the next corpus task, because the changed sentence moved `pt-distributed` out of the top six of the retrieval run (its expected `faq-pt` chunk sits at the sixth slot, and recall fell from 1.0 to 0). |
| `how-this-was-built-code-to-merge-{en,pt}.md:17` | `implement` "calls `tdd`" always, but skips it for a task with no test-marked criterion. | Add "when the plan has test-marked criteria". **Status (F02-T19):** fixed: the sentence adds "when the plan has test-marked criteria". |
| `how-this-was-built-code-to-merge-{en,pt}.md:21` | The `implement` account omits the escalation "needs to change something another task in progress uses" and the roadmap flip on a feature's last task. | Add both, if the section budget allows. **Status (F02-T19):** fixed: both the escalation and the roadmap flip are added. |
| `how-this-was-built-idea-to-spec-{en,pt}.md:77` | `domain-modeling` "writes … ADRs the moment they settle", but it only offers an ADR when the three tests pass. | "writes glossary terms the moment they settle, and offers an ADR only when a decision passes the three tests". **Status (F02-T19):** fixed: "writes glossary terms the moment they settle, … and offers an ADR only when a decision passes the three tests". |
| `how-this-was-built-code-to-merge-{en,pt}.md:64` | "CI must pass before a merge" as a general rule; AGENTS.md ties CI to the low tier only. | State the rule as AGENTS.md "Merge, by risk" does, or drop the clause. **Status (F02-T19):** fixed: the CI clause is dropped; "Merge by risk tier" states the rule. |
| `golden.yaml:101` | Part 1's opening may compete with `en-ai-written-code`, `pt-claude-code` and `pt-built-alone` for their top slots. | In `eval-run.md`, compare those cases' recall before and after; raise any loss with André. **Status (F02-T19):** obsolete: F04-T11's `eval-run.md` compared the three cases (recall 1.0), and this task's retrieval run holds recall 1.0 for every golden case. |

## Code review, high, round 2 (2026-12-09)

Clean on the fix `16d7dae`. One nit:

| File | Problem | Suggested fix |
| --- | --- | --- |
| `how-this-was-built-tasks-and-plans-en.md:50, 53` | The edited paragraph wasn't rewrapped: two lines run to 120–122 characters, past the file's 113. | Rewrap to the file's width. **Status (F02-T19):** fixed: the paragraph is rewrapped. |

## Security review (2026-12-09)

Not run: the diff touches only corpus text, eval cases and test tables, none of logs, secrets, configuration,
errors or authentication (AGENTS.md, "Review before push"). The posts name no key, path to a secret or private
detail.
