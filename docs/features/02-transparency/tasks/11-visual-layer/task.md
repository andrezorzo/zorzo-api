# 11: Visual layer

**Status:** in progress

**What to build:** The pages gain the prototype's visual layer on top of the server HTML: the time per step × day as a 3D chart in three.js over a server-rendered table it replaces when WebGL is available (mouse drag turns it, a tap shows the value), the tooltips, the highlight between a claim and its sources on the trace, and the soft light with a beam that lights the panels' rims. Everything stays readable without JavaScript or WebGL, and the light is off with `prefers-reduced-motion`.

**Decisions owned:**
- How three.js is vendored and loaded.

**Decisions consumed from other tasks:**
- The `/dash/` grid and panels (06, 07, 08).
- Base template, tokens and static assets (01).

**Blocked by:** 07 Status; 08 Budget.

- [ ] **AC1** · The 3D chart's figures are a table in the HTML; with WebGL the chart replaces it, without JavaScript or WebGL the table stays.
- [ ] **AC2** · A mouse drag turns the chart; on touch a tap shows the value, the page keeps scrolling, and a tap outside or a scroll closes it.
- [ ] **AC3** · Hovering a claim highlights its sources and the other way round; on touch a tap keeps the highlight until the next tap.
- [ ] **AC4** · The light is hidden from assistive technology, not clickable, carries no data, and its moving part (the beam and the rims it lights) is off with `prefers-reduced-motion`.
- [ ] **AC5** · Human review: both pages match the prototype at 390, 820 and 1536 px, with mouse and touch; screenshots in the task folder.
