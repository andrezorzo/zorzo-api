/* The 3D chart of the time per step × day (F02-T11, the prototype's `steps3d` in app.js). Its figures are the
   server's table: steps from the column headers, days from the row headers, each bar's height from a cell's
   `data-ms` and its tip from the cell's text; each bar's color is its legend swatch's `--step-color`, so colors
   stay in the sheet. three.js is fetched only once the chart's canvas has a WebGL 2 context (three.js 0.170
   draws with it), from the hashed URL in the host's `data-three`; the chart
   replaces the table only after its first frame, and the table comes back when the import, the renderer or
   the WebGL context fails. Mouse: a drag turns it, hovering a bar shows its value. Touch: a tap shows the
   value of the bar under it and a swipe scrolls the page (the host keeps `touch-action: pan-y`); tips.js
   closes the value on a tap outside or a scroll. */

const host = document.querySelector(".steps3d");
const table = document.querySelector("table.steps-table");

// Camera, lights, bars and motion: the prototype's values.
const FOV = 24;
const NEAR = 0.1;
const FAR = 100;
const CAMERA = [3.2, 5.4, 13];
const LOOK_AT = [0.2, 0.55, 0];
const NARROW_ASPECT = 2.4; // below this width-to-height ratio the camera moves back to keep every bar in view
const AMBIENT = [0x8899bb, 0.9];
const KEY_LIGHT = [0xffffff, 1.6, [5, 10, 6]];
const RIM_LIGHT = [0x9fe1cb, 0.8, [-6, 4, -6]];
const GRID_DIVISIONS = 16;
const GRID_COLORS = [0x2a3550, 0x1a2234];
const GRID_OPACITY = 0.6;
const GRID_MARGIN = 1;
const GRID_DROP = -0.01; // just under the bars, so their bases don't flicker against it
const MAX_HEIGHT = 3.4; // the largest mean's bar
const MIN_HEIGHT = 0.01; // a bar of 0 ms still shows
const GAP_X = 0.66; // between days
const GAP_Z = 0.8; // between steps
const BAR_SIZE = 0.4;
const ROUGHNESS = 0.35;
const METALNESS = 0.1;
const GLOW = 0.18; // a bar's emissive intensity
const GLOW_HOVERED = 0.7;
const MAX_PIXEL_RATIO = 2;
const START_YAW = -0.22;
const MIN_YAW = -1.1;
const MAX_YAW = 0.5;
const DRAG_PX_PER_RADIAN = 160;
const SWAY = 0.08; // the idle sway's amplitude, in radians
const SWAY_MS = 4200; // ms per radian of the sway's phase
const EASE = 0.08; // the share of the way to the target yaw covered per frame
const STILL = 1e-4; // radians: closer than this to the target, the chart stops rendering
const TIP_OFFSET = 12; // px right of the pointer
const TIP_LIFT = 34; // px above the pointer
const TIP_WIDTH = 140; // px kept free right of the tip's left edge

const motion = matchMedia("(prefers-reduced-motion: reduce)");

/* The table's figures: the steps' and days' labels, and one bar per cell with a value. */
function figures() {
  const steps = [...table.querySelectorAll("thead th[scope=col][data-step]")].map((th) => th.textContent);
  const rows = [...table.querySelectorAll("tbody tr")];
  const days = rows.map((row) => row.querySelector("th[scope=row]").textContent);
  const cells = rows.flatMap((row, d) =>
    [...row.querySelectorAll("td")].flatMap((cell, s) =>
      cell.dataset.ms === undefined ? [] : [{ s, d, ms: Number(cell.dataset.ms), value: cell.textContent }],
    ),
  );
  return { steps, days, cells };
}

function line(text, value) {
  const div = document.createElement("div");
  const figure = document.createElement("b");
  div.textContent = `${text} `;
  figure.textContent = value;
  div.append(figure);
  return div;
}

async function draw(canvas, context) {
  const panel = host.closest(".panel");
  const legend = panel.querySelector(".steps-legend");
  const tip = host.querySelector(".tip");
  const note = host.querySelector(".axis-note");
  let THREE;
  let renderer;
  try {
    THREE = await import(host.dataset.three);
    renderer = new THREE.WebGLRenderer({ canvas, context, antialias: true, alpha: true });
  } catch {
    context.getExtension("WEBGL_lose_context")?.loseContext();
    return; // the table stays
  }
  const { steps, days, cells } = figures();
  const colors = [...legend.querySelectorAll(".swatch")].map((swatch) =>
    getComputedStyle(swatch).getPropertyValue("--step-color").trim(),
  );

  renderer.setPixelRatio(Math.min(devicePixelRatio, MAX_PIXEL_RATIO));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(FOV, 1, NEAR, FAR);
  const position = new THREE.Vector3(...CAMERA);
  const look = new THREE.Vector3(...LOOK_AT);
  scene.add(new THREE.AmbientLight(...AMBIENT));
  for (const [color, intensity, at] of [KEY_LIGHT, RIM_LIGHT]) {
    const light = new THREE.DirectionalLight(color, intensity);
    light.position.set(...at);
    scene.add(light);
  }

  const group = new THREE.Group();
  scene.add(group);
  const ox = ((days.length - 1) * GAP_X) / 2;
  const oz = ((steps.length - 1) * GAP_Z) / 2;
  const floor = new THREE.GridHelper(
    Math.max(days.length * GAP_X, steps.length * GAP_Z) + GRID_MARGIN,
    GRID_DIVISIONS,
    ...GRID_COLORS,
  );
  floor.position.y = GRID_DROP;
  floor.material.transparent = true;
  floor.material.opacity = GRID_OPACITY;
  group.add(floor);

  // One material per step, and a brighter one for its hovered bar.
  const material = (color, glow) =>
    new THREE.MeshStandardMaterial({
      color,
      roughness: ROUGHNESS,
      metalness: METALNESS,
      emissive: color,
      emissiveIntensity: glow,
    });
  const stepColors = steps.map((_, s) => new THREE.Color(colors[s]));
  const plain = stepColors.map((color) => material(color, GLOW));
  const lit = stepColors.map((color) => material(color, GLOW_HOVERED));
  const geometry = new THREE.BoxGeometry(BAR_SIZE, 1, BAR_SIZE);
  geometry.translate(0, 0.5, 0); // grows up from the floor
  const top = Math.max(1, ...cells.map((cell) => cell.ms));
  const bars = cells.map((cell) => {
    const bar = new THREE.Mesh(geometry, plain[cell.s]);
    bar.scale.y = Math.max(MIN_HEIGHT, (cell.ms / top) * MAX_HEIGHT);
    bar.position.set(cell.d * GAP_X - ox, 0, oz - cell.s * GAP_Z);
    bar.userData = cell;
    group.add(bar);
    return bar;
  });

  const ray = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let yaw = START_YAW;
  let targetYaw = START_YAW;
  let drag = null;
  let hovered = null;
  let visible = true;
  let request = 0;
  let probing = null; // the latest pointer event to probe, at most once per frame
  const t0 = performance.now();

  function fallBack() {
    visible = false;
    cancelAnimationFrame(request);
    panel.classList.remove("is-3d");
    table.classList.remove("sr");
    host.hidden = true;
    legend.hidden = true;
  }

  function frame(now) {
    request = 0;
    const swaying = !motion.matches && !drag;
    const sway = swaying ? Math.sin((now - t0) / SWAY_MS) * SWAY : 0;
    yaw += (targetYaw + sway - yaw) * EASE;
    group.rotation.y = yaw;
    renderer.render(scene, camera);
    if (swaying || Math.abs(targetYaw + sway - yaw) > STILL) render();
  }

  /* Renders while it moves and is on screen; a hidden tab pauses it (requestAnimationFrame). */
  function render() {
    if (!request && visible) request = requestAnimationFrame(frame);
  }

  function resize() {
    const width = host.clientWidth;
    const height = host.clientHeight;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const back = Math.max(1, NARROW_ASPECT / camera.aspect);
    camera.position.copy(position).sub(look).multiplyScalar(back).add(look);
    camera.lookAt(look);
    render();
  }

  function unhover() {
    if (hovered) hovered.material = plain[hovered.userData.s];
    hovered = null;
  }

  function probe(event) {
    const box = host.getBoundingClientRect();
    pointer.set(((event.clientX - box.left) / box.width) * 2 - 1, -((event.clientY - box.top) / box.height) * 2 + 1);
    ray.setFromCamera(pointer, camera);
    const hit = ray.intersectObjects(bars)[0]?.object ?? null;
    if (hit !== hovered) {
      unhover();
      hovered = hit;
      if (hit) hit.material = lit[hit.userData.s];
      render();
    }
    if (!hit) {
      tip.hidden = true;
      return;
    }
    const { s, d, value } = hit.userData;
    tip.replaceChildren(line(`${steps[s]} · ${days[d]}`, value));
    tip.hidden = false;
    tip.style.left = `${Math.max(0, Math.min(box.width - TIP_WIDTH, event.clientX - box.left + TIP_OFFSET))}px`;
    tip.style.top = `${event.clientY - box.top - TIP_LIFT}px`;
  }

  function probeLater(event) {
    if (!probing) {
      requestAnimationFrame(() => {
        if (!probing) return; // the pointer left the chart meanwhile
        probe(probing);
        probing = null;
      });
    }
    probing = event;
  }

  host.addEventListener("pointerdown", (event) => {
    if (event.pointerType === "touch") return; // a touch scrolls, or taps a bar on pointerup
    drag = { x: event.clientX, yaw: targetYaw };
    host.setPointerCapture(event.pointerId);
  });
  host.addEventListener("pointerup", (event) => {
    drag = null;
    if (event.pointerType === "touch") probe(event);
    render();
  });
  host.addEventListener("pointercancel", () => {
    drag = null;
    render();
  });
  host.addEventListener("pointermove", (event) => {
    if (drag) {
      const turned = drag.yaw + (event.clientX - drag.x) / DRAG_PX_PER_RADIAN;
      targetYaw = Math.max(MIN_YAW, Math.min(MAX_YAW, turned));
      render();
    } else if (event.pointerType !== "touch") {
      probeLater(event);
    }
  });
  host.addEventListener("pointerleave", (event) => {
    if (event.pointerType === "touch" || drag) return;
    probing = null;
    tip.hidden = true; // the observer below puts the bar's glow back
  });
  // A tip closed (by leaving the chart, or by tips.js on a tap outside or a scroll) puts the bar's glow back.
  new MutationObserver(() => {
    if (tip.hidden && hovered) {
      unhover();
      render();
    }
  }).observe(tip, { attributeFilter: ["hidden"] });
  canvas.addEventListener("webglcontextlost", fallBack);
  motion.addEventListener("change", render);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    render();
  }).observe(host);
  new ResizeObserver(resize).observe(host);
  if (matchMedia("(pointer: coarse)").matches && note.dataset.touch) note.textContent = note.dataset.touch;

  // The chart replaces the table once its first frame draws, all before the browser paints; the table stays
  // for screen readers.
  host.hidden = false;
  panel.classList.add("is-3d");
  table.classList.add("sr");
  legend.hidden = false;
  try {
    resize();
    renderer.render(scene, camera);
  } catch {
    fallBack();
  }
}

if (host && table) {
  // The chart's own context: without WebGL 2 there is none, and three.js is never fetched.
  const canvas = host.querySelector("canvas");
  const context = canvas.getContext("webgl2", { antialias: true, alpha: true });
  if (context) draw(canvas, context);
}
