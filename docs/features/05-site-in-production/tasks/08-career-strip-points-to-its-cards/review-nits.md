# Review nits — F05-T08

Nits from the review rounds of the code PR (simplify, code-review high, security), for a later cleanup task.

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/scripts/ui/career.js` | Each card gets four listeners in a loop. | Two delegated listeners on the roles list (`pointerover`/`pointerout`, `focusin`/`focusout`). **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `src/scripts/ui/career.js` | The document `pointerdown` listener stays attached even when nothing is shown. | Attach it when a tap shows the pop-up and remove it on clear. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `src/scripts/ui/career.js`, `hubs.js`, `ask.js` | The same clamp is written inline three times. | A `clamp` helper in `util.js`. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `tests/e2e/career.spec.ts`, `home.spec.ts`, `corpus-sections.spec.ts` | The "wait until animations stop" poll is repeated. | A shared `settled(locator)` helper in `fixtures.ts`. **Status (F02-T21):** fixed: `settled(locator)` in `tests/e2e/fixtures.ts`, in zorzo-site #<n>. |
| `tests/e2e/career.spec.ts` | The phone test also checks the pop-up's y, which the clamp doesn't touch. | Assert x only. **Status (F02-T21):** fixed: the phone test asserts x only, in zorzo-site #<n>. |
| `src/styles/styles.css` | The `is-lit` transition names three properties on each of three selectors. | One property per selector. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
