/* The tooltips of `[data-tip]` targets (F02-T11): the columns charts' days, whose tip reads that day's row
   of the chart's screen-reader table, and the trace's timeline rows, whose tip is the `<template>` the server
   wrote. Text is copied (`textContent`, `cloneNode`), never parsed as HTML. Mouse: the tip follows the
   pointer. Touch: a tap shows it, and it stays until a tap outside or a scroll, which close every `.tip` on
   the page, the 3D chart's included (the touch rules live here only). */

const CONTAINERS = ".columns, .wf"; // where a target's tip is placed, relative to the container
const KEEPERS = "[data-tip], .steps3d"; // a touch here doesn't close the tips: it opens its own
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

function place(tip, target, container) {
  const box = container.getBoundingClientRect();
  const at = target.getBoundingClientRect();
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

function closeAll() {
  if (!opened && !document.querySelector(".steps3d .tip:not([hidden])")) return;
  for (const tip of document.querySelectorAll(".tip")) tip.hidden = true;
  opened = false;
}

document.addEventListener("pointerdown", (event) => {
  if (event.pointerType === "touch" && !event.target.closest(KEEPERS)) closeAll();
});
addEventListener("scroll", closeAll, { passive: true });
