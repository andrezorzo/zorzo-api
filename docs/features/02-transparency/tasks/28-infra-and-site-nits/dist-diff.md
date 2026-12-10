# Dist diff (F02-T28, AC2)

Proves the zorzo-site cleanup changes no page's HTML: the site built from `main` and from the branch, compared
file by file with hashed asset names normalized.

- **Compared:** zorzo-site `main` at `76f24f6` and `feature/f02-t28-site-nits` at `7c3a340`.
- **Content:** both built against the same zorzo-api checkout, `main` at `0dc092f`.
- **Commands:** in each checkout, `npm ci && ZORZO_API_DIR=<zorzo-api main checkout> npm run build`, then
  `diff -r` of the two `dist/` folders. Before the diff, every hashed asset name is normalized: `.<8 chars>.js|css`
  becomes `.HASH.js|css`, and Astro's image names `.<hash>_<hash>.webp` become `.HASH.webp`. This applies to the
  file names (when the normalized name is unique) and to the references in the HTML, JS and CSS.

## Result

**HTML:** every page is byte for byte identical, all 54 of them, in `/`, `/pt/`, the blog, the series pages and
the 404 pages. That covers these items:
- the `i18n` block left out of `astro.config.mjs` (F05-T01 L16), the only condition its item set;
- `BlogShell`, `PostRow`, `PathHeading`, `AUTHOR`, the `redirect` prop, the `hreflang` key and the BlogIndex guards
  (F05-T01 L9 to L13, L15, L21; F04-T09 L12, L14; F05-T07 L12).

**Assets:** only the bundles below differ. Each change is the source change of an item:

| Bundle | Why it differs | Item |
| --- | --- | --- |
| `_astro/Base.*.css` | `.seg`, `.roles li` and `.roles b` each transition one property instead of all three | F05-T08 L14 |
| `_astro/util.*.js` | the new `clamp` helper | F05-T08 L11 |
| `_astro/HomePage…index_0_lang.*.js` | the answer, career, reveal, disclose and hub scripts | F04-T04 L40, L44; F04-T08 L23; F05-T06 L9, L14; F05-T07 L11; F05-T08 L9 to L11 |
| `_astro/scene.*.js`, `_astro/layout.*.js` | the same modules' chunks, renumbered by the bundler (their imports from `util`) | as above |

No other file differs: the images, `brain.json`, the fonts and every file under `public/` are the same.

The one page change an item set out to make, dropping the corpus sections' `lang` (F05-T01 L14), was taken back,
since `tests/build/site.test.mjs` pins it. That item goes to F02-T32.
