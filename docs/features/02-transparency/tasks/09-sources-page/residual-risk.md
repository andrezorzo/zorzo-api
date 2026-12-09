# Residual risk (F02-T09)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `<tr id="{{ doc_key }}">` on `/dash/sources` can collide with another id on the page (`h-sources`, `soft`, `beam-blur`, `ribbon-grad` pass the doc_key pattern), breaking the anchor or an SVG filter. | The owner names the documents, and a prefixed id would break the plan's `#<doc_key>` target the site links to. (F02-T18, owner, 2026-12-09) | A document key equal to a page id; the sources page's anchor or the brain glow breaking. |
