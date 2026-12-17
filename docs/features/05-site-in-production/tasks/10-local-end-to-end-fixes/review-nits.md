# F05-T10: review nits

Nits from the task's reviews, not fixed in the task (AGENTS.md, "Review findings"): file, problem, suggested fix.

## zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/dashboard/pages/format.py` | `DEFAULT_PORTS` repeats the schemes `WEB_SCHEMES` already lists. | One mapping, scheme to default port, used for both the scheme check and the port check. **Status (F05-T17):** fixed in zorzo-api #298 |
| `packages/core/src/rag_core/services/gateway.py` (`_failed`) | The log line's optional fields are built in three steps with mutation. | Build them in one dict and drop the absent ones in one filter. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/dashboard/test_sources_page.py` (`on_this_origin`) | The test re-derives the expected links with a small copy of the production rule. | Literal expected links per stored URL of the domain corpus. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/core/test_litellm_models.py` (`test_a_providers_error_code_is_kept_and_its_message_isnt`) | Each case reloads the models file and rebuilds the `openai`-kind config. | A module-level config built once; only the fake's script differs per case. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/dashboard/conftest.py` (`insert_public_trace`) | It takes no whole payload, so `test_trace_page.py` repeats raw `INSERT INTO public_traces` (also the new tool-source test). | A `payload=` parameter, used by those raw inserts. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/dashboard/test_home_link.py` | Its module-scoped database and client fixtures repeat the same pair in several page-test modules. | A shared plain-database client fixture in `tests/dashboard/conftest.py`. **Status (F05-T17):** obsolete: only `test_home_link.py` has that pair now; the other modules bind other databases. |
| `packages/core/src/rag_core/adapters/litellm_models.py` (`_provider_error`) | Only the generic `http <status>` branch carries the provider's code; a 429 (`RateLimitedError`), also logged as `model_call_failed`, logs none. | Pass `code=_error_code(exc)` to `RateLimitedError` too. **Status (F05-T17):** dropped (owner, 2026-12-17): the `model_call_failed` line of a 429 gains a field (LLD "Logs") |

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/scripts/ui/hubs.js`, `place()` | With a card open and the answer panel visible, it reads the panel's and the stage's `getBoundingClientRect()` on every frame, to keep the card right of the panel. | Compute the panel's right edge once when the card opens (beside `cardSide`), and again on a resize. **Status (F05-T17):** dropped (owner, 2026-12-17): caching them misplaces the card while the answer panel opens or moves |
| `src/scripts/ui/ask.js`, `placeCite()` | It reads `#ansBody`'s rect on every frame to hide the line of a source that has scrolled out of view, though the body's box changes only on a resize or when the panel opens. | Cache the body's rect, or use an `IntersectionObserver` on the hovered item with `#ansBody` as root. **Status (F05-T17):** dropped (owner, 2026-12-17): caching or an `IntersectionObserver` changes when a source's line hides |
| `src/scripts/scene/scene.js` and `src/scripts/ui/hubs.js` | "Faces away" is two numbers: `FRONT_Z` (-0.1, picking) and the hub labels' literal `z < -0.2` (`.back`). | Name the label threshold as a constant beside `FRONT_Z`, or say why it differs. **Status (F05-T17):** fixed in zorzo-site #45 |
| `src/scripts/ui/hubs.js`, `fillChunk` | The relation line's text is picked by a nested ternary on `rel.kind`. | Use a lookup keyed by kind (the cited entry takes `n`). **Status (F05-T17):** fixed in zorzo-site #45 |
| `tests/e2e/brain-answer.spec.ts` and `tests/e2e/blog.spec.ts` | The clock freeze (`CLOCK_LEAD_MS`, `pauseAt(Date.now() + lead)`) is written twice. | A `freezeClock(page)` helper in `fixtures.ts`, used by both. **Status (F05-T17):** fixed in zorzo-site #45 |
| `tests/e2e/answer-layout.spec.ts`, `home.spec.ts`, `career.spec.ts` | Each defines its own 1440 × 900 and 390 × 844 viewports. | Export `DESKTOP` and `PHONE` from `fixtures.ts`. **Status (F05-T17):** fixed in zorzo-site #45 |
| `tests/e2e/brain-answer.spec.ts`, `tapChunk` | `tappable` makes two `page.evaluate` calls, and each drag waits a fixed 300 ms (`TURN_SETTLE_MS`). | Use one evaluate that returns the point and the `elementFromPoint` check, and replace the fixed wait with a short `expect.poll`. **Status (F05-T17):** fixed in zorzo-site #45 |
| `tests/e2e/answer-layout.spec.ts` | Per viewport, both tests (AC1 and AC2) load the page and ask the long answer, so the same setup runs twice. | One `describe.serial` per viewport with a shared page, or one test per viewport. **Status (F05-T17):** fixed in zorzo-site #45 |
| `src/styles/styles.css`, `.card` (screenshot `brain-card-desktop.png`) | Since F05-T10 the card draws above the panels. With the answer open on desktop, a chunk card can cover the steps panel (telemetry), and the panel's text shows through the card's glass and makes it hard to read. | A more opaque card background, or keep the card clear of the steps panel's box. **Status (F05-T17):** moved to F05-T18 |
