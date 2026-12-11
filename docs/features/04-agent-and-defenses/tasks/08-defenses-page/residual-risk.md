# Residual risk (F04-T08)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A stored share that isn't a number shows as is in the rate slot, and a stored target as "target ≤ <raw>" (T32-28). | Only malformed stored data has it. | A raw, non-numeric value on the defenses page. (F02-T32) |
| Block counts print as raw ints, while other pages group digits with `format.count` (T32-48). | Grouping only shows at 1,000 and up, and block counts per window are far below it. | A layer's block count reaching 1,000 in a window. (F02-T32) |
