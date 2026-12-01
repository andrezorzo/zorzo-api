# F02 prototype

The visual reference for the F02 pages, approved by André on 2026-12-01. It is a static prototype with
invented example data: it shows the look, the layout at each width and the behaviour of the visual layer.
It is not the implementation. The pages are built as Django templates (spec, "Implementation decisions").

| File | What it is |
| --- | --- |
| `index.html` | `/dash/` (activity, status, budget) |
| `trace.html` | `/dash/t/<id>` (the trace of one answer) |
| `assets/styles.css` | design tokens, panels, layout per width |
| `assets/app.js` | `/dash/` charts, the 3D chart, the example data |
| `assets/trace.js` | the trace's waterfall, claims and sources, the example data |
| `assets/light.js` | the light beam that lights the panels' rims |
| `screens/` | screenshots at 1536, 820 and 390 px wide |

## Running it

The vendored files are not copied here. To run it, copy them from `zorzo-site`:

- `assets/vendor/three/three.module.min.js` to `assets/vendor/three.module.min.js`
- `assets/fonts/` to `assets/fonts/`

Then serve the folder over HTTP (`python3 -m http.server`) and open `index.html`. Roboto comes from Google
Fonts in the prototype only. The pages vendor it like JetBrains Mono, with no font CDN.
