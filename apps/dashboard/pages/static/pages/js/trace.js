/* The highlight between a claim and its sources on the trace (F02-T11, the prototype's trace.js). A claim's
   `data-cites` holds the numbers of the hits it cites (only those among the hits); its `[n]` marks and the
   cited source rows carry `data-source`. Mouse: the highlight follows the pointer. Touch: a tap (not a swipe) sets it,
   and it stays, scrolling included, until the next tap, on another claim or source (which moves it) or outside
   (which clears it). A tap is a touch that the browser didn't take for a scroll (which sends `pointercancel`) and
   that never moved farther than TAP_SLOP_PX from where it went down; each finger is tracked on its own, so a
   second finger neither cancels the first one's tap nor is cancelled by it. The highlight is the `is-linked`
   class; the `[n]` marks say the same in text. */

const LINKED = "is-linked";
const CLAIM = "li.claim[data-cites]";
const SOURCE = "tr[data-source]";
// docs/lld.md section 9 `TAP_SLOP` (owner's value), in CSS px: a little over Android's 8 dp touch slop, so a
// finger's roll on lift still taps while a deliberate swipe doesn't.
const TAP_SLOP_PX = 10;

const cites = (claim) => claim.dataset.cites.split(" ").filter(Boolean);

function clear() {
  for (const node of document.querySelectorAll(`.${LINKED}`)) node.classList.remove(LINKED);
}

/* A claim: its own `[n]` marks and the source rows it cites, nothing else. */
function fromClaim(claim) {
  const numbers = new Set(cites(claim));
  for (const ref of claim.querySelectorAll(".ref[data-source]")) {
    if (numbers.has(ref.dataset.source)) ref.classList.add(LINKED);
  }
  for (const row of document.querySelectorAll(SOURCE)) {
    if (numbers.has(row.dataset.source)) row.classList.add(LINKED);
  }
}

/* A cited source row: itself, and every claim citing it with its mark of this source. */
function fromSource(row) {
  const number = row.dataset.source;
  row.classList.add(LINKED);
  for (const claim of document.querySelectorAll(CLAIM)) {
    if (!cites(claim).includes(number)) continue;
    claim.classList.add(LINKED);
    for (const ref of claim.querySelectorAll(".ref[data-source]")) {
      if (ref.dataset.source === number) ref.classList.add(LINKED);
    }
  }
}

function highlight(node) {
  clear();
  if (node.matches(CLAIM)) fromClaim(node);
  else fromSource(node);
}

for (const node of document.querySelectorAll(`${CLAIM}, ${SOURCE}`)) {
  node.addEventListener("pointerenter", (event) => {
    if (event.pointerType !== "touch") highlight(node);
  });
  node.addEventListener("pointerleave", (event) => {
    if (event.pointerType !== "touch") clear();
  });
}

// The touches that can still be a tap: each finger's pointerId, with where it went down.
const touches = new Map();
const strayed = (event) => {
  const start = touches.get(event.pointerId);
  return !start || Math.hypot(event.clientX - start.x, event.clientY - start.y) > TAP_SLOP_PX;
};
document.addEventListener("pointerdown", (event) => {
  if (event.pointerType === "touch") touches.set(event.pointerId, { x: event.clientX, y: event.clientY });
});
document.addEventListener("pointermove", (event) => {
  if (touches.has(event.pointerId) && strayed(event)) touches.delete(event.pointerId); // out and back isn't a tap
});
document.addEventListener("pointercancel", (event) => touches.delete(event.pointerId));
document.addEventListener("pointerup", (event) => {
  if (event.pointerType !== "touch") return;
  const tap = !strayed(event);
  touches.delete(event.pointerId);
  if (!tap) return;
  const node = event.target.closest(`${CLAIM}, ${SOURCE}`);
  if (node) highlight(node);
  else clear();
});
