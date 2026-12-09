# Residual risk (F02-T04)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The canary and system-prompt checks also scan the stored question, so an adversarial case that quotes a system-prompt line fails `trace_leaks` with nothing leaked. | No eval case quotes a prompt line, and the owner writes the cases; skipping the question would change the plan's scenario. (F02-T18, owner, 2026-12-09) | A `trace_leaks` failure whose only match is in the `question` field. |
