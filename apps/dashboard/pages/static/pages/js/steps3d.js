/* The 3D chart of the time per step × day (F02-T11, the prototype's `steps3d` in app.js). Its figures are the
   server's table: steps from the column headers, days from the row headers, each bar's height from a cell's
   `data-ms` and its tip from the cell's text; each bar's color is its legend swatch's `--step-color`, so colors
   stay in the sheet. three.js is fetched only once the chart's canvas has a WebGL 2 context (three.js 0.170
   draws with it), from the hashed URL in the host's `data-three`; the chart
   replaces the table only after its first frame, and the table comes back when the import, the renderer, the
   scene's setup up to that frame or the WebGL context fails. Idle, it sways for SWAY_IDLE_MS after it last woke
   (its first frame, coming into view, a pointer event on it), then stops rendering. Mouse: a drag turns it
   (its start hides the value), hovering a bar shows its value. Touch: a tap shows the value of the bar under it
   and a swipe scrolls the page (the host keeps `touch-action: pan-y`); tips.js closes the value on a tap outside
   or a scroll. */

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
// docs/lld.md section 9 `SWAY_IDLE` (owner's value): the sway turns about 1° a second, so only a stop saves a
// tab left open on the dashboard.
const SWAY_IDLE_MS = 10_000;
const FRAME_GAP_MS = 1000; // a longer gap between two frames is a pause (off screen, a hidden tab), not sway time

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

const loseContext = (context) => context.getExtension("WEBGL_lose_context")?.loseContext();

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
    loseContext(context);
    return; // the table stays
  }

  let visible = true;
  let request = 0;
  const observers = []; // the ones the setup registers, disconnected when it fails
  const listeners = new AbortController(); // the listeners the setup adds, removed when it fails
  const { signal } = listeners;

  function fallBack() {
    visible = false;
    cancelAnimationFrame(request);
    panel.classList.remove("is-3d");
    table.classList.remove("sr");
    host.hidden = true;
    legend.hidden = true;
  }

  // Everything after the renderer exists, up to the first frame: any throw takes the one failure path below.
  try {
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
    let probing = null; // the latest pointer event to probe, at most once per frame
    let woke = performance.now(); // the first frame wakes it
    let swayed = 0; // ms the chart has swayed: the sway's phase, so after a stop it resumes where it stopped
    let lastSway = null; // the previous swaying frame's time
    let tipWidth = 0; // the tip's width, measured when it shows another bar

    /* Idle (no drag, the ease at its target), the sway runs for SWAY_IDLE_MS after the chart last woke; then its
       phase holds, the ease reaches that still target and the chart stops rendering. */
    function frame(now) {
      request = 0;
      const swaying = !motion.matches && !drag && now - woke < SWAY_IDLE_MS;
      if (swaying && lastSway !== null) swayed += Math.min(now - lastSway, FRAME_GAP_MS);
      lastSway = swaying ? now : null;
      const sway = motion.matches || drag ? 0 : Math.sin(swayed / SWAY_MS) * SWAY;
      yaw += (targetYaw + sway - yaw) * EASE;
      group.rotation.y = yaw;
      renderer.render(scene, camera);
      if (swaying || Math.abs(targetYaw + sway - yaw) > STILL) render();
    }

    /* With reduced motion there is no sway to restart: the handlers render what changes. */
    function wake() {
      woke = performance.now();
      if (!motion.matches) render();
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
        if (hit) {
          hit.material = lit[hit.userData.s];
          const { s, d, value } = hit.userData;
          tip.replaceChildren(line(`${steps[s]} · ${days[d]}`, value));
          tip.hidden = false;
          tipWidth = tip.offsetWidth; // a layout read, once per bar rather than once per move
        }
        render();
      }
      if (!hit) {
        tip.hidden = true;
        return;
      }
      tip.hidden = false;
      tip.style.left = `${Math.max(0, Math.min(box.width - tipWidth, event.clientX - box.left + TIP_OFFSET))}px`;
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

    // Any pointer event on the chart wakes it.
    for (const type of ["pointerdown", "pointerup", "pointercancel", "pointermove", "pointerleave"]) {
      host.addEventListener(type, wake, { signal });
    }
    host.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "touch") return; // a touch scrolls, or taps a bar on pointerup
      drag = { x: event.clientX, yaw: targetYaw };
      host.setPointerCapture(event.pointerId);
      probing = null;
      tip.hidden = true; // the observer below puts the bar's glow back
    }, { signal });
    host.addEventListener("pointerup", (event) => {
      drag = null;
      if (event.pointerType === "touch") probe(event);
      render();
    }, { signal });
    host.addEventListener("pointercancel", () => {
      drag = null;
      render();
    }, { signal });
    host.addEventListener("pointermove", (event) => {
      if (drag) {
        const turned = drag.yaw + (event.clientX - drag.x) / DRAG_PX_PER_RADIAN;
        targetYaw = Math.max(MIN_YAW, Math.min(MAX_YAW, turned));
        render();
      } else if (event.pointerType !== "touch") {
        probeLater(event);
      }
    }, { signal });
    host.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "touch" || drag) return;
      probing = null;
      tip.hidden = true; // the observer below puts the bar's glow back
    }, { signal });
    // A tip closed (by leaving the chart, or by tips.js on a tap outside or a scroll) puts the bar's glow back.
    const watch = (observer, ...target) => {
      observers.push(observer);
      observer.observe(...target);
    };
    watch(
      new MutationObserver(() => {
        if (tip.hidden && hovered) {
          unhover();
          render();
        }
      }),
      tip,
      { attributeFilter: ["hidden"] },
    );
    canvas.addEventListener("webglcontextlost", fallBack, { signal });
    motion.addEventListener("change", render, { signal });
    watch(
      new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        if (!visible) return;
        woke = performance.now();
        render(); // also with reduced motion: a resize or an ease while off screen drew nothing
      }),
      host,
    );
    watch(new ResizeObserver(resize), host);
    if (matchMedia("(pointer: coarse)").matches && note.dataset.touch) note.textContent = note.dataset.touch;

    // The chart replaces the table once its first frame draws, all before the browser paints; the table stays
    // for screen readers.
    host.hidden = false;
    panel.classList.add("is-3d");
    table.classList.add("sr");
    legend.hidden = false;
    resize();
    renderer.render(scene, camera);
  } catch {
    fallBack();
    listeners.abort();
    for (const observer of observers) observer.disconnect();
    renderer.dispose();
    loseContext(context);
  }
}

if (host && table) {
  // The chart's own context: without WebGL 2 there is none, and three.js is never fetched.
  const canvas = host.querySelector("canvas");
  const context = canvas.getContext("webgl2", { antialias: true, alpha: true });
  // A throw the failure path itself can't handle still releases the context, and never goes unhandled.
  if (context) draw(canvas, context).catch(() => loseContext(context));
}
