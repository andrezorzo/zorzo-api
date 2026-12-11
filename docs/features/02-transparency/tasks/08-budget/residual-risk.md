# Residual risk (F02-T08)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| With the paid cutoff near 0 or 1 the gauge's cutoff label sits outside the 220-wide viewBox and can touch the panel edge at 360 px (T32-11). | `budget_paid_cutoff: 0.8` puts the label at x≈202, inside the viewBox. | `budget_paid_cutoff` moved near 0 or 1 (owner's value). (F02-T32) |
| With a tiny axis top the cost ticks repeat after rounding, and with a cap of 0 and no spending the axis runs to US$ 1 with the cap line at the bottom (T32-12). | `daily_budget_usd: 0.10` gives distinct ticks. | `daily_budget_usd` set to 0 or near it (owner's value). (F02-T32) |
