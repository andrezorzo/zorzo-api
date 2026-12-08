# Residual risk (F02-T15)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The paid entry's price ceiling (US$0.10 / US$0.50 per Mtok, `config/models.yaml`) keeps Groq and Cerebras out only at OpenRouter's prices of 2026-12-08; a provider's price change moves it in or out without notice. | The ceiling is also what the budget estimate holds, so a call never costs more than estimated whichever provider answers; only speed or the provider set shifts. | A pre-release run whose answers end degraded for time again, or OpenRouter's endpoint list for `openai/gpt-oss-120b`. |
| With `require_parameters`, if no provider under the ceiling takes every field of a call (structured outputs, reasoning, streaming), OpenRouter answers 404 and the paid entry cools at once, as for a missing model. | On 2026-12-08, seven of the eight endpoints under the ceiling (Near AI, CoreWeave, AkashML, DeepInfra, Crusoe, Google, BaseTen) list structured outputs, reasoning and `max_tokens`; without `require_parameters` OpenRouter could pick DigitalOcean, which ignores the schema. (code-review, provider sort) | A pre-release run whose paid calls end in 404 cooldowns, or the endpoint list. |
