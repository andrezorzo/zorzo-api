# F05-T11 review nits

Nits from the review of zorzo-site `feature/f05-t11-blog-post-design` (simplify, code-review high), left unfixed:
none blocks the task.

## zorzo-site

1. `src/styles.css`, the glass fallback: the opaque surface is written twice (`@supports not` and
   `prefers-reduced-transparency`). One custom-property based fallback would hold it once.
2. `src/styles.css`: `body:has(.post-hero)` turns on the ambient layer. A `post-page` class on `body` (a
   Base/BlogShell prop) would decouple it from the hero's class name.
3. `src/styles.css`: `.blog h1` and `.post-hero h1` have the same specificity, so the post title wins by source
   order only. Narrow `.blog h1` to the index and series pages.
4. `src/styles.css`: `.post .doc h2, .post-results h2` is a selector pair, plus a `margin-top: 0` override. One
   article-column class would cover any future section.
5. `src/styles.css`: `.content > * { max-width: 1120px }` is undone by `.content > .post` and `.content > .blog-bar`.
   Scope the cap to the home sections, or make it a custom property.
6. `PostToc.astro`: the `<ol>` markup is written in both branches; a small sub-component would hold it once.
7. `tests/e2e/blog-post.spec.ts`: one test per post instead of loops, so workers share the posts and a failure names
   its post. Scope the id-uniqueness scan to `article`.
8. `src/lib/blog.mjs`: `seriesSlug = slugOf` is a pure alias (the plan names it, so it stays); callers could import
   `slugOf`.
9. `CorpusPost.astro`: its sections-count check overlaps `withHeadingIds`'s count check.
10. `BlogBar.astro`: the "/" sits inside the second link's accessible name ("/ blog").
11. `src/lib/zorzo-api.mjs`: the test-copy check depends on the build running from the repository root
    (`path.resolve(".test-tmp")`). Every npm script does, but the coupling is implicit.

## Kept by the plan (owner, 2026-12-14)

- The blur on the hero pill and on the sticky contents costs paint time (efficiency review); plan decision 7
  keeps it.
