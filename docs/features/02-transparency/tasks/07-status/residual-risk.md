# Residual risk (F02-T07)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A failing Router read logs `cooldowns_unreadable` at warning on every degraded question, `/healthz` call and refresh (T32-110). | The review's "or accept it": each line is a real failed read, and the read is in-process. | A flood of `cooldowns_unreadable` lines in the API's log. (F02-T32) |
