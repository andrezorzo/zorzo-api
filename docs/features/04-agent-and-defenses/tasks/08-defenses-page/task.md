# 08: Defenses page

**Status:** in progress

**What to build:** A technical evaluator opens `/dash/defenses` and sees the blocks per layer and per category over the last 7 and 30 days, one plain sentence per layer, examples taken only from the `adversarial` cases of the latest pre-release run with their expected layer, and the false-block rate measured on `benign_tricky` next to the counts; a blocked visitor's link on the site lands there. In English and Portuguese, readable on a phone and without JavaScript (spec "The defenses page", "Block message").

**Decisions owned:**
- The layer list and its plain sentences as the dashboard's interface data.

**Decisions consumed from other tasks:**
- The stored ended layer and expected layer of each result (07).

**Blocked by:** 07 Expected layer in attack cases.

- [ ] **AC1** · The page shows `defense_events` counts per layer and category over 7 and 30 days, gate refusals included, every layer `L0`–`L6` listed (zero when none), each with its sentence linking to LLD "Guard layers".
- [ ] **AC2** · Examples come only from the `adversarial` rows of the active version's latest `pre_release` run, with question, expected layer and outcome; a question judged `public_ok` false shows as hidden.
- [ ] **AC3** · The false-block rate is the share of `benign_tricky` cases blocked or declined in the same run, per language, with the run's date and the target when one exists; with no run, the counts still show with a line saying the rates come with the first run.
- [ ] **AC4** · Caching, language and rendering as the other pages: edge cache header, `lang` in the URL with the fallback to English, every number in the HTML.
- [ ] **AC5** · The site's block message link reaches `/dash/defenses`; the page is checked at 390, 820 and 1536 px with screenshots in the task folder.
- [ ] **AC6** · LLD "Dashboard pages" records `/dash/defenses` as existing.
