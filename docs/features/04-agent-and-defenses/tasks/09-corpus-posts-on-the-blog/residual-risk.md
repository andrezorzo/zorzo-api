# Residual risk (F04-T09)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| The front matter's `series` accepts a name of only spaces (`min_length=1`) (T32-52). | Only the owner writes the corpus, and zorzo-site's sync refuses an English series name that makes no slug. | A blank series name reaching the site. (F02-T32) |
| The ingest gate's `IMAGE` pattern catches only `![` and `<img`; `<svg>`, `<picture>`, `<image>`, `<object>`, `<embed>` and `data:image/` pass (T32-53). | The corpus is owner-written and reviewed. | The corpus taking text from anyone but the owner. (F02-T32) |
| zorzo-site's `headingsOf` closes an open fence on a fence line with an info string, unlike CommonMark, so a `#` line in a nested code sample counts as a section (T32-63). | No corpus post nests fences, and the mismatch already fails the build at render (`CorpusPost.astro`). | A post with nested fences failing the build. (F02-T32) |
| Two `#` sections with the same text both get a figure that names it (T32-64). | No post has two `#` sections with the same text. | A post repeating a section heading next to a figure. (F02-T32) |
| A one-part series renders an empty `<nav>` landmark (T32-65). | Every series has 3 to 7 parts today. | A one-part series being published. (F02-T32) |
| `get_document`'s description lists "a page about this site", not posts (T32-128). | The `tools` dataset passes, and model-facing text needs a pre-release run. | A trace where a question about a post doesn't open it with `get_document`. (F02-T32) |
