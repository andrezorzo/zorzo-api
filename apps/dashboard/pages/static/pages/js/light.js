/* The light (F02-T11, the prototype's light.js): a beam travels along each ribbon of `svg.light` and lights
   the rim of the panels it passes behind, through their `--glow`, `--gx` and `--gy`. The SVG is fixed to the
   viewport (viewBox 1536 × 864, stretched), so the panels scroll under it. With `prefers-reduced-motion` the
   loop doesn't run and no rim is lit; the sheet hides the beam, and the still ribbon stays. */

const VIEW_W = 1536;
const VIEW_H = 864;
const PATH_LENGTH = 1000; // each beam's `pathLength`
const DASH = 70; // the beam's lit length, in path units (the sheet's `stroke-dasharray`)
const REACH = 190; // in viewBox units: how far from a panel the beam starts to light it
// Each beam's lap time in ms and its start along the lap (a share of it), in the order of the paths.
const LAPS = [
  { period: 9000, phase: 0 },
  { period: 13000, phase: 0.45 },
];
const GLOW_DIGITS = 3;
const PX_DIGITS = 1;

const motion = matchMedia("(prefers-reduced-motion: reduce)");
const panels = [...document.querySelectorAll(".panel")];
const beams = [...document.querySelectorAll("svg.light path.beam")].slice(0, LAPS.length).map((path, i) => ({
  path,
  length: path.getTotalLength(),
  ...LAPS[i],
}));
let request = 0;

function frame(now) {
  const sx = innerWidth / VIEW_W;
  const sy = innerHeight / VIEW_H;
  const reach = REACH * Math.min(sx, sy);
  const heads = beams.map((beam) => {
    const lap = (now / beam.period + beam.phase) % 1;
    const start = lap * (PATH_LENGTH + DASH) - DASH;
    beam.path.style.strokeDashoffset = String(-start);
    const head = Math.max(0, Math.min(PATH_LENGTH, start + DASH / 2));
    const point = beam.path.getPointAtLength((head / PATH_LENGTH) * beam.length);
    return { x: point.x * sx, y: point.y * sy };
  });
  for (const panel of panels) {
    const box = panel.getBoundingClientRect();
    if (box.bottom < 0 || box.top > innerHeight) continue;
    let best = 0;
    let gx = 0;
    let gy = 0;
    for (const head of heads) {
      const dx = Math.max(box.left - head.x, 0, head.x - box.right);
      const dy = Math.max(box.top - head.y, 0, head.y - box.bottom);
      const glow = Math.max(0, 1 - Math.hypot(dx, dy) / reach);
      if (glow > best) {
        best = glow;
        gx = head.x - box.left;
        gy = head.y - box.top;
      }
    }
    panel.style.setProperty("--glow", best.toFixed(GLOW_DIGITS));
    panel.style.setProperty("--gx", `${gx.toFixed(PX_DIGITS)}px`);
    panel.style.setProperty("--gy", `${gy.toFixed(PX_DIGITS)}px`);
  }
  request = requestAnimationFrame(frame);
}

function start() {
  if (!request && beams.length && !motion.matches) request = requestAnimationFrame(frame);
}

function stop() {
  cancelAnimationFrame(request);
  request = 0;
  for (const panel of panels) panel.style.setProperty("--glow", "0");
}

motion.addEventListener("change", () => (motion.matches ? stop() : start()));
document.fonts.ready.then(start);
