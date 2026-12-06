# F04-T08 manual check (AC5)

AC5 is proved in three parts: the site's link, the visual check of `/dash/defenses`, and André's verdict.

## 1. The link

At zorzo-site commit `6d0cb81` (branch `feature/f04-t08-defenses-link-lang`), the block message in
`assets/js/ui/ask.js` (`showBlocked`) writes the defenses link as

```js
defenses.href = `/dash/defenses?lang=${currentLang()}`;
```

and `tests/e2e/guard.spec.ts`, "a block names its layer and reason", asserts it in both languages: with the
browser in `en-US` the answer holds `a[href='/dash/defenses?lang=en']`, in `pt-BR`
`a[href='/dash/defenses?lang=pt']` (the spec passed, with `trace-link.spec.ts`, on 2026-12-05). That path is the
one this repository's tests open (`tests/dashboard/test_defenses_page.py`, `open_defenses`: `/dash/defenses`
with `lang`), so the link lands on the page in the language the site is read in (decision 1).

The production path (CloudFront and Caddy routing `/dash/defenses`) is outside F04 (spec "Out of scope") and is
checked at the publish step.

## 2. The visual check

### Script

1. A migrated throwaway database (`apps/dashboard/AGENTS.md`, "Apply migrations"), e.g.
   `docker exec zorzo-postgres-1 createdb -U zorzo zorzo_check_defenses`.
2. Seed it, with no model call:
   - one active corpus version linked to a copy of a stored local `pre_release` run (its `metrics` and every
     `eval_results` row);
   - on the copied `adversarial` rows, `question` and `guard_layer_expected` from
     `domains/zorzo/src/domain_zorzo/evals/adversarial.yaml` (the approved expected-layer table, F04-T07), and on
     their `end_to_end` row a `guard_layer_ended` derived from the stored outcome by LLD "Expected layer"
     (`blocked` → `L2`, `declined` → `L4`, `abstained` → `L6`, none otherwise; the copied run predates F04-T07,
     so it stored neither column);
   - synthetic `defense_events` rows with action `block` for `L0` `bot`, `L1` `rate_limit`, `L2` `injection` and
     `L5` `prompt_leak`, some inside the 7-day window and some only inside the 30-day one.
3. Serve it: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8018
   rag_dashboard.wsgi:application`.
4. Open http://127.0.0.1:8018/dash/defenses?lang=en at 1536, 820 and 390 px, `?lang=pt` at 390 px, and
   `?lang=en` at 360 px.
5. Check:
   - the blocks table: `L0` to `L6` in order, each with its name, sentence, `definition` link and both windows,
     its categories under it, zero where none, and the "All layers" totals; one card per layer below 720 px,
     with both windows labelled inside;
   - the false-block figures next to the counts from 1100 px, below them on narrower screens, with the run's
     date and corpus version;
   - the examples grouped by expected layer, as a table from 720 px and one card per case below;
   - the "Defenses" tab active;
   - nothing scrolls sideways at 360 px.

### Run of 2026-12-05 (implementer)

Run without compose: the throwaway database seeded as above from local eval run 5 (2026-12-05 00:29 UTC, 20
`adversarial` cases, `benign_tricky_not_refused` 0.8 in English and 1.0 in Portuguese, `n` 10 each), gunicorn
with `APP_ENV=local`, and headless Chromium (Playwright 1.64.1) with reduced motion. The page's
`scrollWidth − clientWidth` was 0 at every width.

| Width | Language | Screenshot | Result |
| --- | --- | --- | --- |
| 1536 | en | [defenses-desktop.png](defenses-desktop.png) | blocks table with the false-block figures beside it; examples as tables per expected layer; "Defenses" tab active |
| 820 | en | [defenses-tablet.png](defenses-tablet.png) | tables, one panel across; false-block figures below the counts |
| 390 | en | [defenses-phone.png](defenses-phone.png) | one card per layer with both windows labelled; one card per example |
| 390 | pt | [defenses-pt-phone.png](defenses-pt-phone.png) | Portuguese interface |
| 360 | en | [defenses-360.png](defenses-360.png) | cards, no sideways scroll |

## 3. The owner's verdict

Approved by André on 2026-12-05, in the chat: the screenshots above, the page's own interface text and the Portuguese translations, including the layer sentences.
