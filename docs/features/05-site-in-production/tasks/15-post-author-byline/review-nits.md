# Review nits: F05-T15

Nits from the reviews of this task, left for a later cleanup task (AGENTS.md, "Review findings").

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/components/BlogShell.astro`, `footer` prop | A boolean opt-out on the shared shell that both post pages (`BlogPost.astro`, `CorpusPost.astro`) must remember to pass as `false` (the plan's decision). | A named `footer` slot whose fallback is the link home, or a `BlogPostShell` wrapper that composes the shell for posts. |
| `src/components/PostHero.astro`, `locale` prop | The hero takes `locale` only to pass it to `PostAuthor`; `PostAuthor` and `PostByline` each read `strings[locale].blog.author`. | Put `PostAuthor` in the hero's slot at the call sites, or share one author-strings helper. |
| `tests/e2e/post-byline.spec.ts`, `expectAuthorNamed` | One long helper covers the hero, the byline's position, the links, the icons and the footer count. | Split it into a hero helper and a byline helper. |
| `tests/e2e/post-byline.spec.ts`, the two tests per width | Each post page loads twice per width (one per test), and `indexedPostPaths` walks both indexes in every test. | Compute the post list once per worker (a fixture or `beforeAll`) and check the author and the photo in one visit. |
