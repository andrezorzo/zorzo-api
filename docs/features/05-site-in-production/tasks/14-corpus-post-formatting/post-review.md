# Post review: F05-T14

The owner reads each reformatted post on the site built from this branch (`manual-check.md`) and records his
verdict here: approved as written, or the changes he asks for, each applied and read again (plan, AC3).

Under each post is every word the reformat added or removed in each language, with the punctuation that changed
beside a list (a period or comma that became a colon), from
`git diff --word-diff=porcelain origin/main -- <file>`, so no claim changes unseen. List markers (`-`, `1.` …) and
callout markers (`>`) are left out: they add no words. Every other word, every `#` heading and the front matter are
unchanged.

## `dashboard-defenses`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `dashboard-overview-activity`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `dashboard-overview-status`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `dashboard-trace-and-sources`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-layers-and-metrics`

- **en:**
  - removed: `from.`
  - added: `from:`
- **pt:**
  - removed: `vem.`
  - added: `vem:`

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-model-rounds`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-pre-release-and-nightly-runs`

- **en:**
  - removed: `measure`
  - added: `measure:`
- **pt:**
  - removed: `medido`
  - added: `medido:`

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-reading-the-evals-page`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-the-activation-gate`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-the-eval-judge`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `evals-the-eval-set`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `how-the-site-works`

- **en:** no word added or removed.
- **pt:**
  - removed: `o próprio André`
  - added: `ele mesmo`
  - removed: `o`
  - removed: `então não expõe`
  - added: `sem expor`
  - removed: `quando este texto foi escrito),`
  - added: `na data deste texto),`
  - These are the four trims the owner approved on 2026-12-15 (plan, decided 7); the lone `o` is the article in
    "o André decide cada merge". With them the post measures 2,496 tokens against `CONTEXT_MAX_TOKENS` (2,500).

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `how-this-was-built-code-to-merge`

- **en:**
  - removed: `order.`
  - added: `order:`
  - added: `There are three tiers:`
- **pt:**
  - removed: `funcionalidade)`
  - added: `funcionalidade),`
  - removed: `ordem.`
  - added: `ordem:`
  - added: `Há três faixas:`

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `how-this-was-built-idea-to-spec`

- **en:**
  - removed: ``docs/`.`
  - added: ``docs/`:`
  - removed: `modes.`
  - added: `modes:`
- **pt:**
  - removed: ``docs/`.`
  - added: ``docs/`:`
  - removed: `modos.`
  - added: `modos:`

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `how-this-was-built-tasks-and-plans`

- **en:**
  - removed: `why,`
  - added: `why:`
- **pt:**
  - removed: `motivo,`
  - added: `motivo:`

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `reading-the-dashboard`

- **en:** the "Where the data comes from" table (Page | What it reads) became a list, each row an item
  "**Page:** what it reads.": added the lead-in `What each page reads:` and a period at the end of each item.
- **pt:** the same in "De onde vêm os dados": added `O que cada página lê:` and a period at the end of each item.
- **Owner's change (2026-12-15):** on reading the post, the owner found the table's first column too narrow and
  chose to turn it into a list (commit `937d9098`). The plan kept this table byte for byte ("Decisions"); this
  change is his call, and `eval-run.md` reruns retrieval on the result (version 29).

- Verdict, en: approved after the change above, read again on the rebuilt site (owner, 2026-12-15).
- Verdict, pt: approved after the change above, read again on the rebuilt site (owner, 2026-12-15).

## `understanding-the-code-backend`

- **en:**
  - removed: `declares`
  - added: `declares:`
- **pt:**
  - removed: `declara`
  - added: `declara:`

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `understanding-the-code-request`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

## `understanding-the-code-site`

- **en:** no word added or removed.
- **pt:** no word added or removed.

- Verdict, en: approved as written (owner, 2026-12-15).
- Verdict, pt: approved as written (owner, 2026-12-15).

