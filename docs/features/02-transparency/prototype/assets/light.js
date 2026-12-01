/* Light beam: travels along the ribbon and lights the rims of the panels it passes behind.
   The light layer is fixed to the viewport (viewBox 1536×864, stretched), so panels scroll under it. */

const VIEW_W = 1536;
const VIEW_H = 864;
const DASH = 70;
const REACH = 190; // in viewBox units: how far from a panel the beam starts to light it

export function beams() {
  const panels = [...document.querySelectorAll(".panel")];
  const paths = [
    { el: document.getElementById("beam-path-a"), period: 9000, phase: 0 },
    { el: document.getElementById("beam-path-b"), period: 13000, phase: 0.45 },
  ];
  for (const p of paths) p.len = p.el.getTotalLength();

  function frame(now) {
    const sx = innerWidth / VIEW_W;
    const sy = innerHeight / VIEW_H;
    const reach = REACH * Math.min(sx, sy);
    const hits = [];
    for (const p of paths) {
      const t = (now / p.period + p.phase) % 1;
      const s = t * (1000 + DASH) - DASH;
      p.el.style.strokeDashoffset = String(-s);
      const head = Math.max(0, Math.min(1000, s + DASH / 2));
      const pt = p.el.getPointAtLength((head / 1000) * p.len);
      hits.push({ x: pt.x * sx, y: pt.y * sy });
    }
    for (const panel of panels) {
      const r = panel.getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight) continue;
      let best = 0, bx = 0, by = 0;
      for (const pt of hits) {
        const dx = Math.max(r.left - pt.x, 0, pt.x - r.right);
        const dy = Math.max(r.top - pt.y, 0, pt.y - r.bottom);
        const g = Math.max(0, 1 - Math.hypot(dx, dy) / reach);
        if (g > best) { best = g; bx = pt.x - r.left; by = pt.y - r.top; }
      }
      panel.style.setProperty("--glow", best.toFixed(3));
      panel.style.setProperty("--gx", `${bx.toFixed(1)}px`);
      panel.style.setProperty("--gy", `${by.toFixed(1)}px`);
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
