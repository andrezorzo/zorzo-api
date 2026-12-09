# Residual risk (F02-T14)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| zorzo-site `tests/e2e/data.spec.ts` "keeps the question box when the published data fails" failed once in a full run, then passed 3/3. | One failure with no recurrence; F05-T01 moves the browser suite to a built site, which changes the timing. (F02-T18, owner, 2026-12-09) | The same test failing again in CI or a full local run. |
