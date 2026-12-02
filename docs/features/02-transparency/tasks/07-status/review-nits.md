# Review nits left for later

Findings the F02-T07 reviews rated as nits, left out of the PR on purpose: none of them changes the state the
API writes or the rule the page shows. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/views.py` | A cooldown whose `until` has passed is still shown as cooling while the row is fresh (60 s) and the page is cached (`DASH_CACHE_TTL`), up to about 2 minutes. | Skip cooldowns whose `until` is before the database's `now()` when building the panel, or confirm the spec's "shown as written" covers it. | open |
| `packages/core/src/rag_core/services/status.py` | `take()` clears `cooldowns_changed` after `mode()`'s look; if a question's look overlaps and finishes first, the reporter's older snapshot wins and the newer change waits for the next refresh (`_note_cooldowns` is last-writer-wins). | Clear the event before calling `mode()`, or drop the comment's claim. | open |
| `apps/dashboard/data/models.py` | PEP 8 house rule: `GATEWAY_MODES`/`GATEWAY_REASONS` sit after `AlertState`, and the single row's id is a bare `1` (`Q(id=1)`, `db_default=1`). | Move the tuples next to `OUTCOMES`; name the id (`GATEWAY_STATE_ID`). | open |
| `packages/core/src/rag_core/adapters/status_store.py`, `apps/dashboard/data/snapshots.py` | Two "UTC ISO with Z" formatters (seconds vs microseconds); the dashboard can't import core (ADR 0015) (simplify). | Accepted duplication; align the precision if one changes. | open |
| `apps/dashboard/rag_dashboard/settings.py` | The dashboard repeats the API's models-file path rule (ADR 0015); a mismatch shows the chain as unknown (simplify). | Accepted; keep the settings comment pointing at the API's rule. | open |
| `apps/dashboard/rag_dashboard/settings.py` | A blank `MODELS_FILE` gives the default in the dashboard, while the API turns it into `Path(".")` and fails at start (review fix). | None while no API starts with a blank value; align if the API's rule changes. | recorded |
| plan deviation | The status panel lists providers from the dashboard's models file only when the chain is shown (hash matches); otherwise only the providers the state's cooldowns name (simplify/altitude). | Recorded in LLD "Dashboard pages", "Status". | recorded |
