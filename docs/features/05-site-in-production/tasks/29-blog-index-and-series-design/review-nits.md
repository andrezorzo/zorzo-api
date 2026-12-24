# Review nits (F05-T29)

Nits from the review rounds, left for a later cleanup task (AGENTS.md, "Review findings").

| File | Problem | Suggested fix |
| --- | --- | --- |
| zorzo-site `src/lib/blog.mjs` (`seriesText`) | `String.prototype.replace` with a string replacement reads `$&`, `` $` ``, `$'` and `$n` in the series name as patterns, so a name holding `$&` would print the placeholder instead (text only: the output is escaped, and the name is the owner's corpus text). The same chain existed in `SeriesLine.astro` before. | Pass the value through a replacer function (`.replace("{series}", () => name)`), or use `replaceAll` with a function, for every placeholder. |
