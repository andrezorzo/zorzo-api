# Review nits: F02-T28 infra and site nits

| Where | What | Suggestion | Status |
| --- | --- | --- | --- |
| zorzo-site `tests/build/content.test.mjs` "refuses a corpus post named like a round" | Failed twice in a full `test:build` run on the site branch (the refusal's output didn't name the file) and passed alone and in a third full run, on the branch and on `main` alike: a flaky test, not this task's change | Find what the case shares with its neighbours (the fixture api dir, the rebase of `notes-on-the-site`) and make it independent | open |
