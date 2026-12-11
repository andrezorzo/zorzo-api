# Residual risk (F02-T10)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The plain-text 400/403/404/500 carry no `Cache-Control`, so an edge that caches by default could store a passing 500 (T32-15). | F05-T03's edge function never caches an answer without a public `max-age` (its plan, the edge cache rule). | A change to the edge's cache rule that caches by default. (F02-T32) |
