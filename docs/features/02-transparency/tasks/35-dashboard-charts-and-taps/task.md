# 35: Dashboard charts: 3D steps, taps and activity hit areas

**Status:** in progress

**What to build:** A visitor using the dashboard's charts, with a mouse or a finger, gets tips that stay in view,
taps that do what they touched, and every day of a chart within reach. Each item comes from a review and is
listed by its F02-T32 id and source (`review-nits.md` of that task):

- T32-16 (F02-T11, `steps3d.js`): a throw in the 3D chart's scene setup disposes the renderer and releases the
  WebGL context, instead of leaving an unhandled rejection and a live context (the table stays shown);
- T32-17 (F02-T11, `steps3d.js`): starting a mouse drag hides the hovered bar's tip and glow;
- T32-18 (F02-T11, `steps3d.js`): the tip is clamped with its real width, not the fixed 140 px, so a long tip
  isn't cut at the right edge at 360 px;
- T32-19 (F02-T11, `steps3d.js`): the idle sway renders at a lower frame rate, or stops after some idle time,
  instead of 60 fps while the chart is on screen;
- T32-20 (F02-T11, `trace.js`): a second finger on the screen no longer cancels the first finger's tap;
- T32-21 (F02-T11, `trace.js`): a swipe past a small distance stops counting as a tap;
- T32-34 (F02-T06, `styles.css`): the activity page's topic rows share one count column width, so bars and
  shares line up across rows;
- T32-35 (F02-T11, `activity.html`): a day with zero questions or zero spending gets a hover and tap target for
  its tooltip; the browser check counts only drawn segments.

Each fix changes what the charts show or how they answer, so none was a cleanup. Added after the breakdown, by
task 32's triage (owner's decision, 2026-12-11).

**Decisions owned:**
- The idle sway's frame rate, or the idle time after which it stops (owner's value).
- The tap slop: the distance a finger may move and still tap (owner's value).
- How the zero day's target is drawn so that the browser check tells it from a segment.

**Blocked by:** none (task 32 decided these items). Task 38 recaptures the activity figure after this task.

- [ ] **AC1** · When the 3D chart's scene setup throws, the table stays shown, the renderer is disposed, the
  WebGL context is lost, and no unhandled rejection is reported (browser check with a forced throw).
- [ ] **AC2** · Starting a mouse drag on the 3D chart hides the tip and the bar's glow (browser check).
- [ ] **AC3** · At 360 px a tip wider than 140 px stays inside the chart (browser check).
- [ ] **AC4** · On screen and idle, the 3D chart renders at no more than the owner's frame rate, or stops after
  the owner's idle time (browser check counting frames).
- [ ] **AC5** · On the trace page a second finger doesn't cancel the first finger's tap, and a move past the
  slop distance before the finger lifts is not a tap (browser check with synthetic touch pointers).
- [ ] **AC6** · The activity page's topic bars start and end at the same x in every row, whatever the counts'
  widths (browser check on the bars' boxes; screenshot).
- [ ] **AC7** · Hovering or tapping a day with zero questions, and one with zero spending, shows that day's
  tooltip, and the browser check's segment count is unchanged (browser check).
- [ ] **AC8** · Each item's `review-nits.md` row is marked fixed with this task's id.
