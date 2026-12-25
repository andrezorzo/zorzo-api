# F05-T36 residual risk

Accepted risks found in review, each with why it stays.

## The blog's extra decimals stop at six

zorzo-site `src/lib/results.mjs`, `metricCell`: a value or an interval end that misses its target gets more
decimals until it no longer prints as the target, up to `MAX_DECIMALS` (6). An end within 1e-6 of the target
(for example a Wilson high of 0.8999999 against 0.9) still prints as `0.9` beside `failed`. The cap was already
there for the value before F05-T36; a Wilson end that close to a target is far rarer than the noise this task
measures. Accepted in review on 2026-12-25.
