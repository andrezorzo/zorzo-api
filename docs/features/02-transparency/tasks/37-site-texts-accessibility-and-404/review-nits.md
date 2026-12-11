# Review nits — F02-T37

Nits from the simplify and code-review rounds of zorzo-site `feature/f02-t37-site-texts`, kept for a later cleanup
task (AGENTS.md, "Review findings"). The security-audit pass on the diff found nothing.

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `src/styles/styles.css` `.src:hover` | a tool source's item is a `div` that opens nothing, yet still gets the hover border and tint of a chunk's item (the plan keeps the hover look, AC4) | owner's call: a `.src--tool:hover` override, or move the hover rule to `button.src` |
| zorzo-site `src/styles/styles.css` (six `::before` rules) | the same pair `content: "X"; content: "X" / "";` is pasted six times; a new decorative mark that skips it is read aloud again | a custom property per glyph, or one `@supports (content: "a" / "")` block, once the alt-text syntax is Baseline Widely available (Firefox 128, July 2024) |
| zorzo-site `src/styles/styles.css` `.doc h4::before` and `.doc summary h4::before` | two rules with the same mark, one overriding the other by source order | one rule per mark, or a comment on the override order |
| zorzo-site `src/components/Results.astro` | `corpus_version` is no longer cut to 12 characters (it is an integer today); two 12-character hash columns widen each table, which scrolls sideways on a phone and may split a hash across lines | confirm the type in the content schema; render the hashes in `<code>` with no wrap and check 390 px by eye |
| zorzo-site `src/layouts/Base.astro` | the `path` xor `noindex` union needs `path!` in `url()` | optional `path` with one `indexed` flag (the plan fixes the union, so owner's call) |
| zorzo-site `tests/e2e/fixtures.ts` `withNode`, `treeText` | a selector with no match, or an element missing from the accessibility tree, fails with an obscure TypeError | throw a message naming the selector |
| zorzo-site `tests/e2e/home.spec.ts`, `tests/e2e/tools.spec.ts` | `toHaveAccessibleName` and `treeName` assert the same name (the plan asks for both); `markContent` and `treeName` run one CDP session per call | drop the Playwright check, or cache one session per page |
| zorzo-site `tests/e2e/tools.spec.ts` "a tool source is no tab stop" | the focus description is a nested ternary inside `page.evaluate` | return `{ tag, inTool }` from a plain function |
| zorzo-site `tests/build/site.test.mjs` "each row shows the commit and config it ran on" | the `expected` map repeats the fixture files' values | read them from the fixture JSON |
| zorzo-site `src/styles/styles.css` `.ans-contact`, `.answer header .ans-restart` | pre-existing: `calc(11 * var(--px))` with no phone rule, about 3.4 px at 390 px (the plan lists it as seen, not in scope) | the same `12px` rule in the phone block |
