# F05-T12: cover prompts

The prompts for the post covers, for André to generate in his own image tool (no image API is called by the task;
plan, decision "The covers' medium"). Each prompt is the **base scene** below followed by the post's **subject**,
so every cover is the same room and only the screen changes. The cover is art only: the kind pill, the title and
the subtitle are the page's text, written over the left third in HTML, so the image holds no text at all.

Reference: [cover-reference.jpg](cover-reference.jpg) (the scene, not its text). SVG alternative to compare:
[cover-prototype-reading-the-dashboard.svg](cover-prototype-reading-the-dashboard.svg) and its render
[cover-prototype-reading-the-dashboard.png](cover-prototype-reading-the-dashboard.png).

## How to generate and hand back

- **Size and ratio:** 16:9, at least 1344 × 756 px, the size the owner's free image tool gives (owner, 2026-12-15); larger is better, up to 1920 × 1080. A wider or taller image is
  cropped to 16:9 around its centre by the import tool, so keep the screen inside the middle band.
- **Format:** PNG, JPEG or WebP, as the tool gives it.
- **Where:** save it as `<base>.<ext>` in `/home/acz/zorzo.dev.br/wt/f05-t12-site/covers-inbox/` (the base is the
  first column of the table below; the round post's base is `2026-12-07-free-models-round-1`). The folder is ignored
  by git; the implementer imports each file into the repository (plan, "How covers arrive").
- **Verdict:** the last column of the table, filled when the image is reviewed: `accepted`, or `regenerate` with
  what to change. A rejected image is generated again from its prompt, adjusted here.

## Base scene (every cover)

```
Cinematic wide shot of a dark, quiet home office at night. A large modern monitor stands on a desk in the right
two thirds of the frame, seen almost straight on, slightly below eye level; its screen is the only strong light
source and fills about half the frame's width. Behind it, a deep navy-black wall (#000104 to #0F1626) with a soft
mint glow (#9FE1CB) spilling from the screen onto the wall at the upper right, and a faint lilac glow (#C0C0E0)
low on the left. Two or three translucent silky ribbons of light, mint (#9FE1CB) flowing into lilac (#C0C0E0),
with pale cyan highlights (#D8FEFE), sweep diagonally from the lower left up to the upper right, crossing in front
of the lower part of the screen and curling past the monitor's top right corner; they are smooth, glossy and
slightly twisted, like satin in motion, with a soft bloom. The screen shows a dark interface (#0F1626 panels on
#000104, thin #2A3246 borders) built only from abstract shapes in mint, lilac and a little warm amber (#F5D58A):
the subject below. Shallow depth of field, out-of-focus small lights in the background, a dim desk edge in the
foreground, nothing else on the desk but at most a closed notebook in shadow. The left third of the frame is
empty dark wall in soft gradient, with no object, no ribbon crossing its upper two thirds and no bright light, so
text can be laid over it later. Photorealistic render, high detail, low noise, calm and premium, 16:9.
Absolutely no text, no letters, no words, no numbers, no digits, no labels, no logos, no brand marks, no
watermark, no UI glyphs, no people, no hands.
```

**Negative prompt** (for tools that take one): `text, letters, words, numbers, digits, typography, captions,
labels, logo, brand, watermark, signature, UI text, people, hands, face, globe, earth, padlock, shield, robot,
neon city, bright left side, clutter, red`.

## Subjects (one per post)

Each line completes the base scene: "The screen shows …". Shapes stand for the page; nothing on the screen may be
legible.

| Base | Post | The screen shows | Verdict |
| --- | --- | --- | --- |
| `how-the-site-works` | How the site works | a dark web page whose centre is a glowing 3D brain made of hundreds of small mint and lilac points of light, a few of them brighter, with a slim question box under it | accepted (2026-12-15, 1344 × 756; replaced by the owner to match the series) |
| `how-this-was-built-idea-to-spec` | How this was built: from idea to spec | a column of document pages joined by thin arrows into a path of five cards, the first small and the last wide, outlined in mint, one highlighted in lilac | | accepted (2026-12-16, 1344 × 756) |
| `how-this-was-built-tasks-and-plans` | How this was built: tasks and plans | three columns of small task cards linked by thin lines into groups that light up together, beside a long document with a column of mint check marks | | accepted (2026-12-16, 1344 × 756) |
| `how-this-was-built-code-to-merge` | How this was built: from code to merge | two editor panes of abstract code lines (bars of different lengths), a slim progress bar going from amber to mint, and a branch graph of dots and curves merging into one line | | accepted (2026-12-16, 1344 × 756); a few brace glyphs in the code panes, no letters or numbers |
| `understanding-the-code-request` | Understanding the code, part 1 | a flow graph of about ten rounded nodes connected by arrows, a bright mint path running through it from the first node to the last, a few side exits in lilac | | accepted (2026-12-16, 1344 × 756) |
| `understanding-the-code-backend` | Understanding the code, part 2 | four panels: a row of tool cards, a stack of documents turning into a cloud of points, a small bar chart, and a grid of stacked blocks like modules | | accepted (2026-12-16, 1344 × 756) |
| `understanding-the-code-site` | Understanding the code, part 3 | a browser window with the 3D point-cloud brain on the left and a stack of file icons flowing through a funnel into finished pages on the right | | accepted (2026-12-16, 1344 × 756); the browser tab's close and new-tab glyphs, no letters or numbers |
| `reading-the-dashboard` | Reading the dashboard | a monitoring dashboard: stacked mint and lilac bar charts, a horizontal timeline, an area chart, a small chain of four nodes, a table of grey bars and a semicircular amber gauge || accepted (2026-12-16, 1344 × 756, second try; the first had legible text on the screen, so the prompt added "Every panel holds only shapes; no text, no numbers, no headers anywhere on the screen.") |
| `dashboard-overview-activity` | The dashboard overview: activity | a row of four headline blocks over a large stacked bar chart of daily columns, beside a small 3D bar chart in perspective || accepted (2026-12-15, 1344 × 756) |
| `dashboard-overview-status` | The dashboard overview: status and budget | a status panel with three round indicator lights, a chain of small chips in a row with the last one amber, and a large semicircular gauge partly filled in amber with a small tick mark || accepted (2026-12-15, 1344 × 756) |
| `dashboard-trace-and-sources` | The trace of an answer and the sources page | a vertical timeline of horizontal bars of different lengths, each starting where the last one ended, beside a list of rows with small rounded mint and lilac tags || accepted (2026-12-15, 1344 × 756) |
| `dashboard-defenses` | The dashboard's defenses page | seven translucent horizontal layers stacked like sheets of glass, each with a thin bar of a different length, the top ones brighter || accepted (2026-12-15, 1344 × 756) |
| `evals-the-eval-set` | How the site is evaluated, part 1 | a grid of many small case cards in two matching columns, each card with a small mint or lilac mark, a few grouped under soft headers || accepted (2026-12-15, 1344 × 756) |
| `evals-layers-and-metrics` | How the site is evaluated, part 2 | three wide horizontal lanes, one above the other, each holding small round gauges and short bars || accepted (2026-12-15, 1344 × 756) |
| `evals-the-eval-judge` | How the site is evaluated, part 3 | two panels side by side: a list of rows each ending in a small badge, and a chart of two series of dots that mostly coincide || accepted (2026-12-15, 1344 × 756) |
| `evals-the-activation-gate` | How the site is evaluated, part 4 | a stack of document cards flowing left to right through a tall glowing rectangular frame, coming out as one bright mint block || accepted (2026-12-15, 1344 × 756) |
| `evals-pre-release-and-nightly-runs` | How the site is evaluated, part 5 | a line chart with a horizontal target line, a regular row of small lilac markers along the bottom and a few tall mint markers || accepted (2026-12-15, 1344 × 756) |
| `evals-reading-the-evals-page` | How the site is evaluated, part 6 | a table of rows each ending in a mint or amber badge, above a row of small line charts each with a dashed target line || accepted (2026-12-15, 1344 × 756) |
| `evals-model-rounds` | How the site is evaluated, part 7 | three side-by-side columns of horizontal bars, one row per candidate, the bars in mint, lilac and amber || accepted (2026-12-15, 1344 × 756) |
| `2026-12-07-free-models-round-1` | Which free models answer the questions: round 1 | three rows of rounded chips in a chain, each row ending in one amber chip, the chips in three soft tints, above a small table of grey bars || accepted (2026-12-15, 1344 × 756) |

## Owner's verdict on the medium

Filled at the plan's approval: `generated` or `SVG` (plan, decision "The covers' medium").

**`generated`** (owner, 2026-12-15): the SVG prototype fell well short of the generated reference; the owner
generates the 20 covers from the prompts above.
