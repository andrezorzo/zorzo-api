# Review nits — F05-T01

Nits from the review rounds of the code PR (simplify, code-review high, security), for a later cleanup task.

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/components/BlogPost.astro`, `src/components/CorpusSection.astro` | The heading-id strip regex is pasted twice and misses a heading with any other attribute; BlogPost renders an empty post when `rendered` is missing while CorpusSection throws | One `renderedHtml(entry)` helper in `src/lib/` (throws if missing, strips ids), plus a build test that no `<h[1-6] id=` remains |
| `src/components/BlogIndex.astro`, `BlogPost.astro`, `HomePage.astro`, `src/i18n/*.json` | The author name is in five places, `const AUTHOR` declared twice | Export `AUTHOR` from `src/i18n/index.mjs` |
| `src/components/BlogIndex.astro`, `BlogPost.astro` | Same Base + `main.content.blog` + BlogBar + footer scaffold copied | A `BlogShell.astro` with a default slot |
| `src/i18n/index.mjs` | `LOCALES` and `otherLocale` have no importers | Delete them |
| `src/i18n/{en,pt}.json` | `lang` and `hreflang` hold the same value | Keep `lang` only |
| `src/components/CorpusSection.astro` | `lang` on `.doc` repeats `<html lang>` | Drop it (check the tests first) |
| `src/layouts/Base.astro` | A `first` slot exists only to place RootRedirect | A `redirect` prop on Base |
| `astro.config.mjs` | The `i18n` block may not be consumed (pages hand-written, custom `localePath`) | Remove it if `dist/` is identical without it |
| `src/lib/blog.mjs`, `src/components/Results.astro` | Hand-written comparator duplicates `byText` | Share one comparator |
| `src/components/*.astro`, `src/pages/**` | `Props { locale: "en" \| "pt" }` repeated in six components; `round: any` | Export a `Locale` type |
| `src/components/Results.astro` | `fixed()` emulates Python's half-to-even rounding to keep parity with a deleted generator | Comment on when it can go, or `toFixed` once parity no longer matters |
| `src/content.config.ts` | The language-vs-file check exists for posts and sections with two regexes; the duplicate-key pattern repeats | `expectLang(path, data, re)` and `hasDuplicates(keys)` helpers |
| `src/components/HomePage.astro`, `BlogIndex.astro` | The `~/andre/` heading prefix is repeated six times | A `PathHeading.astro` component |
| `package.json`, `.github/workflows/ci.yml` | `ASTRO_TELEMETRY_DISABLED=1` set in two scripts and the CI job | Set it in one place |
| `tools/serve.py` | `translate_path` swaps `self.directory` temporarily | Compute the path directly, checking for traversal |
| `src/layouts/Base.astro` | Blog pages load the whole home stylesheet; `fonts.css` is a separate render-blocking request | Split blog styles; bundle `fonts.css` through Astro |
| `tests/build/*.test.mjs` | About eight full builds; some differ only in input | Fold the missed-target case into the fixture build; merge the two run-date builds **Status (F02-T21):** fixed: the two run-date builds are one and the missed-target case folds into the Markdown-rules build, in zorzo-site #<n>. |
| `tests/e2e/origins.spec.ts` | Re-implements `apiCommit()` from `src/lib/zorzo-api.mjs` | Keep (independent check) with a comment saying so, or import it **Status (F02-T21):** fixed: a comment says why `apiCommit()` stays an independent check, in zorzo-site #<n>. |
| `src/markdown/headings.mjs`, `tests/build/helpers.mjs` | Hand-rolled tree walk and regex HTML parsing where `unist-util-visit` / `hast-util-from-html` exist transitively | Declare and use them if the helpers grow |
| `src/content.config.ts` | `checked()` spreads `...inner` and re-implements `load`, tied to the glob loader's signature | A comment pinning that dependency |
| `src/content.config.ts` | An integer metric `value`/`target` now builds (build_posts.py refused it); a repeated JSON key builds and the last value wins (accepted deviation: JSON.parse can't tell) | Re-read the file with a duplicate-key check and a raw-text float check, if the rule is wanted back |
| `src/components/RootRedirect.astro` | The redirect to `/pt/` keeps the hash but drops the query string (e.g. `utm_source`, `ref`) | Keep the search string without `lang` |
| `src/components/Results.astro` | `fixed()` throws an unclear TypeError on a value ≥ 1e21 (`toFixed(100)` gives exponent notation) | Use `toFixed(d)` above 1e21, or bound the schema |
| `src/markdown/allowlist.mjs` | The single-tilde strikethrough path (`~x~`, marker read from `file.value`) has no test; a non-string VFile would turn `~~x~~` into `~x~` silently | Add a `~one~` case to the FAQ fixture in `site.test.mjs` **Status (F02-T21):** fixed: a `~one~` case in the FAQ fixture, in zorzo-site #<n>. |
| `AGENTS.md` | Says `npm test` on port 4174 runs apart from `npm run serve`, but every build still rewrites the shared `.astro/` | Say the builds must not run at the same time |
| `tools/serve.py` | A NUL byte in a `/data/` path makes `resolve()` raise: traceback and a dropped connection, no file exposed; the prefix check and the resolved target come from two separately normalized values; `NOT_FOUND` is a fixed absolute path | Catch `ValueError`/`OSError` and answer 404 with `send_error`; derive both from one normalized value |
| `src/content.config.ts` | The YAML options passed to `parseDocument` copy internal-helpers' `parseYaml` options and can drift on an Astro upgrade | A comment pointing at the source, or a test pinning them |
| `src/content.config.ts` | The posts' `date` type reads `Date \| string` though every stored entry holds the written string; `writtenDate` reads the file again and finds the front matter with `indexOf` | Narrow the type with a transform; take the match from the content the loader passed in |
| `tests/build/content.test.mjs` | `refuses()` passes on any failed sync naming the file, so the new date and TOML cases could pass for an unrelated reason | Assert on the expected message fragment **Status (F02-T21):** fixed: `refuses()` asserts a message fragment in all cases, in zorzo-site #<n>. |
| `tests/build/serve.test.mjs` | `freePort()` frees the probe before serve.py binds (port race); stderr is inherited, so each request logs to the test output | Let serve.py bind port 0 and print it; pipe stderr **Status (F02-T21):** fixed: `tools/serve.py` prints the port it bound (port `0` binds a free one), the test pipes stderr, in zorzo-site #<n>. |
| `tools/serve.py` | Dot segments dodge the trailing-path rule (`/data/x.json/.` gives 200, stays inside); the prefix decision (`urlsplit`) and the mapping (raw path) parse `//host` paths differently; a TOCTOU gap between the check and `send_head`'s open (needs local write access) | 404 on `.`/`..` segments; route and map from one string; open with `O_NOFOLLOW` in `send_head` |
| `tools/serve.py` (pre-existing) | `/api/` and `/dash/` are matched on the raw path and forwarded as is, so `/dash/../api/ask` reaches the other upstream | Normalize before matching and forward the normalized path |
| `tools/serve.py` | `_requested` keeps the raw name (a dot-segment tail gets `octet-stream`) and is never reset between requests (safe only under HTTP/1.0); `except RuntimeError` is wider than the symlink loop; a symlink named `*.html` under `data/` is served as HTML with no `nosniff` | Type by the normalized path; reset per request; catch RuntimeError around `resolve()` only; allow-list types or send `nosniff` |
