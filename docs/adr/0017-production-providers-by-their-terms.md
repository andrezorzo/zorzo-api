---
status: accepted
---

# 0017 · Production model providers by their terms, chain order by measurement

Each stage (route, answer, verify, judge) keeps an ordered chain of free entries, then one OpenRouter paid
entry within the daily budget; each entry is a (model, provider) pair pinned in the versioned models
configuration and reached through an OpenAI-compatible client, so a provider is a line of configuration
(kept from ADR 0007). What changes is which providers may serve visitors and what sets the order. A
provider's free tier enters the production chain only when its terms allow production use: OpenRouter's
`:free` models and Google AI Studio's free tier, and Groq once its entries work (its useful free models
need reasoning turned off or down per entry). NVIDIA's hosted endpoints (build.nvidia.com,
integrate.api.nvidia.com) never enter the production models file: without a paid subscription their API
Trial Terms (§1.2, §1.4) allow "internal testing and evaluation purposes, not in production", so they serve
local tests and evals only. The order within each stage is set by probes now (every call of the stage's
schema, in English and Portuguese, under its `max_tokens` and timeout) and by the per-stage model eval
matrix later (F02-T14), with free entries spread across providers so one provider's rate limit doesn't
stop a stage. A one-time US$10 OpenRouter credit still raises its free daily limit (50 to 1,000 requests a
day).

Discarded: OpenRouter `:free` first, then other providers' free tiers in a fixed order (ADR 0007: the order
was never measured, and OpenRouter's limit of 20 requests a minute stops every stage at once); NVIDIA's
hosted trial in production (against its terms); one paid model, extra accounts to multiply free quotas and
a self-hosted answer model on the VPS (for ADR 0007's reasons: the cost per question, the providers' terms
and André's rule, no GPU for the 3 s target).

Cost accepted: Google may use what its free tier receives to improve its products; the owner accepts it,
and the site's privacy page and footer say so; fewer providers in production, so less spare free quota
until Groq joins; the order is provisional until F02-T14 measures it; quality varies across providers and
over time, so evals run nightly per provider; free-tier terms and limits can change, so a provider's terms
are read again before it joins the production chain; visitor questions reach third-party providers, which
the notice under the input box states.
