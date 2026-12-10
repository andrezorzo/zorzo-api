# Plan for F05-T06: Home page below the brain

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

Every test below is in zorzo-site, against the fixture build (`npm test`; zorzo-site LLD "Development data and
tests"), at 1440 × 900 unless a viewport is named.

### AC1

**Mark:** Playwright test

**Scenario:** Given the home page in each language, when it is laid out at 1440 px, then the right edge of
every section's text box (the lede, the narrative, the projects list, the FAQ, the contact text) sits within
2 px of the career strip's right edge; and when it is laid out at 390 px, the document is no wider than the
viewport.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "section text reaches the career strip's edge" and
"nothing scrolls sideways on a phone".

### AC2

**Mark:** Playwright test

**Scenario:** Given the home page in each language, when the visitor follows each link of the hero's
navigation, and the "See projects" and "Get in touch" links of the brain's cards, then the URL's hash is that
section's id and that section's heading is at the top of the viewport.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "every internal link lands on its section" (the hero
links clicked; the card links checked for their `href` and followed by `dispatchEvent`, as `blog.spec.ts`
does, since the card moves with the brain).

### AC3

**Mark:** Playwright test

**Scenario:** Given the home page, when it loads, then the narrative shows its first paragraph and hides the
rest; when the visitor activates "Read more" with a click, and again with the keyboard (focus, Enter), the
rest shows; activating it again hides it.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "the narrative opens and closes under read more".

### AC4

**Mark:** Playwright test

**Scenario:** Given the built home page in each language, then it has no `#work` section and none of
selected work's titles.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "selected work is gone".

### AC5

**Mark:** Playwright test

**Scenario:** Given the home page in each language, then `#projects` lists prosa, zorzo.dev.br, Battle of the
Bits and ArtesCalc, each with its line and language; prosa and zorzo.dev.br link to their repositories, Battle
of the Bits to `https://botb.run`, ArtesCalc to nothing; each opens and closes its details like AC3.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "projects lists every project".

### AC6

**Mark:** Playwright test

**Scenario:** Given the home page in each language, then `#faq` has one heading (its section heading) and no
document title, and each question is a closed control whose answer shows when it is activated.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "the FAQ has one heading and opens each answer".

### AC7

**Mark:** Playwright test

**Scenario:**
- Given the page with motion allowed, when a closed part opens or closes, then it runs an animation; and when
  a section scrolls into view, it runs its entrance.
- Given `prefers-reduced-motion: reduce`, when the same happens, then no animation runs and every section is at
  rest (no transform, full opacity).
- Given JavaScript off, then every section is visible, and every closed part opens with a click on its
  control.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "opening and entering are animated", "reduced motion
moves nothing", "without JavaScript everything can be read" (animations read with `element.getAnimations()`).

### AC8

**Mark:** Playwright test

**Scenario:** Given the home page in English and in Portuguese, when the visitor opens the "How this site
works" card, then it links to `/blog/how-the-site-works/` (or `/pt/blog/how-the-site-works/`), shows no
"coming soon", and the link opens the post; and without the brain, the plain hub list has the same link.

**Planned test:** Playwright, `tests/e2e/blog.spec.ts`, "the how card opens its post", next to the existing
"the blog card" test, and `fallback.spec.ts` for the hub list.

### AC9

**Mark:** human review

**Scenario:** Given this folder, when the owner opens the screenshots (home page at 1440 and 390 px, English
and Portuguese, all parts closed, then the narrative, one project and one FAQ answer open), then they show the
layout of AC1 to AC8; and the zorzo-site PR's CI shows the browser suite passing.

## Contract

The contract doesn't change: no route, event or table. The page structure the corpus sections render into
changes (Decisions), and its rule is in zorzo-api's LLD (Documents updated).

## Contract verification

None (no contract item). The corpus section rule the LLD changes is proved by AC3 and AC6.

## Decisions

- **Width:** `.content`'s 1120 px column stays, and the career strip keeps spanning it. The `--measure` cap
  (68ch) leaves the section text: lede, narrative, FAQ, projects and contact run to the column's right edge, so
  the strip's edge is the limit on every screen. On a phone the column is the screen minus its padding, as now.
- **Open and close:** a native `<details>`/`<summary>` (Baseline widely available): it opens with a click, the
  keyboard and find-in-page, and works without JavaScript. A small module, `ui/disclose.js`, animates it with
  the Web Animations API (height and opacity, 240 ms): on a summary click it animates, then sets `open`. With
  reduced motion or no JavaScript, the native toggle stays. `::details-content` with `interpolate-size` was
  rejected: Chromium only, so Firefox and Safari would get no motion.
- **Entrance on scroll:** `ui/reveal.js` adds the class `reveal` to `<html>` and watches each `.block` with an
  `IntersectionObserver`; a block gets `is-in` the first time 15% of it is visible, and the CSS fades it in
  from 24 px lower over 500 ms. The hiding rule applies only under `html.reveal`, which the module sets only
  without reduced motion, so a page without JavaScript or with a failed module shows everything. CSS
  scroll-driven animations (`animation-timeline: view()`) were rejected: not Baseline widely available.
- **No new dependency:** the platform covers both; GSAP is not vendored and is not needed.
- **Corpus sections into parts:** a new Markdown plugin, `src/markdown/disclosure.mjs`, runs after
  `allowlist.mjs` and `headings.mjs` on the section files only (the mode read from the path, as the other plugins):
  - **FAQ:** the document's title (its `#` heading) is dropped, since `#faq`'s own heading names it; each
    question heading and the blocks under it become `<details><summary><h4>question</h4></summary>…answer…</details>`.
  - **Narrative:** the title and the first paragraph stay; everything after them goes into one
    `<details class="read-more">`, its summary "Read more" / "Ler mais", which changes to "Read less" / "Ler
    menos" while open (the labels from `src/i18n/<locale>.json`, the locale from the file's `lang`).
  - The plugin adds only these two elements (tree nodes, never raw HTML) around the filtered output: the escape, allowlist and link rules
    still run on every text node.
- **Selected work** leaves `HomePage.astro` with its `work` keys in `en.json` and `pt.json` and its styles.
- **Hero navigation:** the single "career · work · faq · contact" link to `#content` becomes a `<nav>` of four
  links (career, projects, faq, contact) to their sections, in each language's words. Every `.block` gets
  `scroll-margin-top` so its heading lands at the top; the cards' `#projects` and `#contact` links keep their
  hashes, and the implementation finds and fixes why they land on `#career` today (the owner's screenshot shows
  `/#projects` on the career section).
- **Projects** become a list of `<details>`, the name, line and language in the summary, the link and the longer
  text inside. Text (English, then Portuguese):
  - **prosa** · Python · [github.com/andrezorzo/prosa](https://github.com/andrezorzo/prosa): "Semantic search over
    technical PDFs that answers with the exact section and page." Inside: "Early stage and local: it indexes the
    PDFs and cites the section and page it read." / "Busca semântica em PDFs técnicos que responde com a seção e
    a página exatas." Inside: "Em estágio inicial e local: indexa os PDFs e cita a seção e a página que leu."
  - **zorzo.dev.br** · Python, JavaScript · [zorzo-api](https://github.com/andrezorzo/zorzo-api) and
    [zorzo-site](https://github.com/andrezorzo/zorzo-site): "This site: an AI agent that answers questions about
    my work from reviewed sources." Inside: "The backend (API, ingest, evals, dashboard) in zorzo-api, the front
    and the 3D brain in zorzo-site; the blog tells how it was built and how it is evaluated." / "Este site: um
    agente de IA que responde perguntas sobre o meu trabalho a partir de fontes revisadas." Inside: "O backend
    (API, ingestão, avaliações, painel) no zorzo-api, o front e o cérebro 3D no zorzo-site; o blog conta como foi
    feito e como é avaliado."
  - **Battle of the Bits** · JavaScript (Three.js) · [botb.run](https://botb.run): "Robot combat in the browser."
    Inside: "A game I build alone, a long-held wish." / "Combate de robôs no navegador." Inside: "Um jogo que eu
    construo sozinho, um desejo antigo."
  - **ArtesCalc** · TypeScript (React) · no public link (private repository): "A quoting system used daily by a
    family-run macramé studio." Inside: "Built with AI-assisted development." / "Um sistema de orçamentos usado
    todo dia por um ateliê familiar de macramê." Inside: "Feito com desenvolvimento assistido por IA."
  - The note "New projects land on GitHub first" stays.
- **"How this site works" card:** its `soon` gives way to `link: ["Read the post", "/blog/how-the-site-works/"]`
  ("Ler o post", `/pt/blog/how-the-site-works/`), and the plain hub list gets the same link, so the path without
  3D (zorzo-site LLD "Without 3D") matches the brain.
- **Folds:** sections are not forced to the viewport's height: with the parts closed, a short section (contact)
  would sit in an empty screen. The fold is the entrance on scroll and the spacing between blocks.

## Files and interfaces

zorzo-site:

- `src/components/HomePage.astro`: the hero `<nav>`, no `#work`, the projects `<details>` list, the `how` link in
  `#hubList`.
- `src/i18n/en.json`, `pt.json`: `hero.nav` (four labels) in place of `hero.more`; `projects.*` (four entries,
  `line`, `details`); `narrative.readMore`, `readLess`; `work.*` removed.
- `src/scripts/i18n.js`: `hubs.how.link` in both languages, `soon` removed.
- `src/markdown/disclosure.mjs` (new) and its registration in `astro.config.mjs`.
- `src/scripts/ui/disclose.js` (new): `initDisclose(root)`; `src/scripts/ui/reveal.js` (new):
  `initReveal(blocks)`; both started from `main.js`, before the brain.
- `src/styles/styles.css`: `--measure` off section text, the nav, the parts, the reveal rules, `scroll-margin-top`.
- `docs/lld.md`: section 2 "Modules" (the two modules and the plugin), section 4 "Without 3D" (the hub list's
  how link), section 6 "Corpus sections" (the parts).
- `tests/e2e/home.spec.ts` (new); `tests/e2e/blog.spec.ts`, `fallback.spec.ts` (AC8).

## Existing tests that change

- `tests/e2e/corpus-sections.spec.ts`, "the FAQ and narrative read with JavaScript off": every element of the
  sections is no longer visible on load; the test opens every `<details>` (a click on each summary, which works
  without JavaScript) before counting what shows. Its floors stay.
- `tests/build/site.test.mjs`, "the home page carries the FAQ and the narrative of its language": the texts are
  still in the HTML, now inside `<details>`; the FAQ fixture's title is no longer expected.
- `tests/e2e/blog.spec.ts`, "the blog card": unchanged; the how card's test sits next to it.
- `tests/e2e/fallback.spec.ts`: the hub list has one more link.

## Data change

None.

## Documents updated

- zorzo-api `docs/lld.md`, section 5 "FAQ and career narrative on the site": the build groups the FAQ into one
  part per question, without the document's title, and the narrative into its first paragraph and a "read
  more" part; the escape, allowlist and link rules apply inside the parts.
- zorzo-site `docs/lld.md` (sections 2, 4 and 6): with the code, in the zorzo-site PR (spec "The site",
  Documents).
