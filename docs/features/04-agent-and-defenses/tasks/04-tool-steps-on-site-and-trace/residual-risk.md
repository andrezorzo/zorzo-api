# Residual risk (F04-T04)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| zorzo-site's `toolStatus` renders "null ms" for an `ok` tool end with `ms: null`, which the schema allows (T32-60). | The API always sends `ms` on an `ok` end. | A replayed or recorded stream with an `ok` end and no time. (F02-T32) |
