/* The tooltips of `[data-tip]` targets (F02-T11): the columns charts' days (each a hit area over its slot, an
   empty day's included, F02-T35), whose tip reads that day's row of the chart's screen-reader table, and the
   trace's timeline rows, whose tip is the `<template>` the server wrote. Text is copied (`textContent`,
   `cloneNode`), never parsed as HTML. Mouse: the tip follows the pointer. Touch: a tap shows it, and it stays
   until a tap outside or a scroll, which close every `.tip` on the page, the 3D chart's included (the touch
   rules live here only). */

const CONTAINERS = ".columns, .wf"; // where a target's tip is placed, relative to the container
const KEEPERS = "[data-tip], .steps3d"; // a touch here keeps the tip of its own container
const GAP = 6; // px between the target and its tip
let opened = false; // a tip may be open, so a scroll has something to close

function line(label, value) {
  const div = document.createElement("div");
  div.textContent = label;
  if (value !== undefined) {
    const figure = document.createElement("b");
    figure.textContent = value;
    div.append(" ", figure);
  }
  return div;
}

/* The tip's lines: the row's header, then each column header with its cell; or the template's content. */
function content(target) {
  const source = document.getElementById(target.dataset.tip);
  if (source instanceof HTMLTemplateElement) return [source.content.cloneNode(true)];
  if (!(source instanceof HTMLTableRowElement)) return [];
  const headers = [...source.closest("table").querySelectorAll("thead th")];
  const [day, ...cells] = source.cells;
  return [line(day.textContent), ...cells.map((cell, i) => line(headers[i + 1]?.textContent ?? "", cell.textContent))];
}

/* Where a target's tip is placed from: a columns chart's day by its drawn column, or by its baseline when it drew
   none, since its target (`rect.hit`) spans the plot's height; any other target by its own box. */
function anchor(target) {
  const hit = target.querySelector(":scope > rect.hit");
  if (!hit) return target.getBoundingClientRect();
  const segments = [...target.querySelectorAll(":scope > rect.seg")].map((segment) => segment.getBoundingClientRect());
  if (!segments.length) {
    const { left, bottom } = hit.getBoundingClientRect();
    return { left, top: bottom, bottom };
  }
  return {
    left: Math.min(...segments.map((s) => s.left)),
    top: Math.min(...segments.map((s) => s.top)),
    bottom: Math.max(...segments.map((s) => s.bottom)),
  };
}

function place(tip, target, container) {
  const box = container.getBoundingClientRect();
  const at = anchor(target);
  const left = Math.max(0, Math.min(at.left - box.left, box.width - tip.offsetWidth));
  const above = at.top - box.top - tip.offsetHeight - GAP;
  tip.style.left = `${left}px`;
  tip.style.top = `${above >= 0 ? above : at.bottom - box.top + GAP}px`;
}

function tipOf(container) {
  let tip = container.querySelector(":scope > .tip");
  if (!tip) {
    tip = document.createElement("div");
    tip.className = "tip";
    tip.hidden = true;
    container.append(tip);
  }
  return tip;
}

for (const target of document.querySelectorAll("[data-tip]")) {
  const container = target.closest(CONTAINERS);
  if (!container) continue;
  const tip = tipOf(container);
  target.querySelector(":scope > title")?.remove(); // the browser's own tooltip would show on top
  target.addEventListener("pointerenter", () => {
    tip.replaceChildren(...content(target));
    tip.hidden = false;
    opened = true;
    place(tip, target, container);
  });
  target.addEventListener("pointerleave", (event) => {
    if (event.pointerType !== "touch") tip.hidden = true;
  });
}

/* Hides every tip but `kept` (the tapped target's own); early when none can be open. */
function closeAll(kept = null) {
  if (!opened && !document.querySelector(".steps3d .tip:not([hidden])")) return;
  for (const tip of document.querySelectorAll(".tip")) {
    if (tip !== kept) tip.hidden = true;
  }
  opened = Boolean(kept && !kept.hidden);
}

/* On touch only one tip is open: a tap keeps the tip of its own chart or timeline (which it opens or moves)
   and closes the others; a tap elsewhere closes them all. */
document.addEventListener("pointerdown", (event) => {
  if (event.pointerType !== "touch") return;
  const keeper = event.target.closest(KEEPERS);
  const container = keeper && (keeper.closest(".steps3d") ?? keeper.closest(CONTAINERS));
  closeAll(container?.querySelector(":scope > .tip") ?? null);
});
addEventListener("scroll", () => closeAll(), { passive: true });  // not the Event as `kept`
