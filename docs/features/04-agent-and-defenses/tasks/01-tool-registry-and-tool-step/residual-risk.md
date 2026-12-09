# Residual risk (F04-T01)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| Document titles and tool labels enter the system message's `$tools` slot unescaped. | The text comes from the owner's own corpus, which is already in the system message as passages. (F02-T18, owner, 2026-12-09) | A corpus title that reads as an instruction to the model. |
