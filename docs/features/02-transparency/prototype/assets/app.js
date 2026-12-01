import * as THREE from "./vendor/three.module.min.js";
import { beams } from "./light.js";

const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const SVG_NS = "http://www.w3.org/2000/svg";

/* ---------- Example data (invented, coherent with each other) ---------- */

const KPIS = {
  7: [
    ["Conversas", "312", "", ""],
    ["Perguntas", "871", "", ""],
    ["Tempo mediano", "2,0", "s", ""],
    ["Tempo p95", "4,6", "s", ""],
    ["Sucesso", "95", "%", ""],
    ["Fallback", "5,1", "%", "lilac"],
    ["Tokens de entrada", "1,02", "M", "lilac"],
    ["Tokens de saída", "0,15", "M", "lilac"],
  ],
  30: [
    ["Conversas", "1.240", "", ""],
    ["Perguntas", "3.486", "", ""],
    ["Tempo mediano", "2,1", "s", ""],
    ["Tempo p95", "4,8", "s", ""],
    ["Sucesso", "94", "%", ""],
    ["Fallback", "6,2", "%", "lilac"],
    ["Tokens de entrada", "4,10", "M", "lilac"],
    ["Tokens de saída", "0,62", "M", "lilac"],
  ],
};

const TOPICS = [
  ["Carreira", 34], ["Projetos", 27], ["Como o site foi feito", 18],
  ["Stack e ferramentas", 11], ["Contato", 6], ["Outros", 4],
];

const CITED = [
  ["Perguntas frequentes", "FAQ", 912],
  ["Narrativa de carreira", "narrativa", 744],
  ["Currículo", "currículo", 581],
  ["Como o site foi feito", "doc do site", 402],
  ["zorzo-api: agente e defesas", "projeto", 263],
  ["ADR 0015: dados do painel", "doc do site", 118],
  ["Stack e ferramentas", "FAQ", 96],
];

const RESULTS = [
  { key: "answered", label: "respondida", color: "#78E9CD" },
  { key: "notInSources", label: "não está nas fontes", color: "#67BDE0" },
  { key: "declined", label: "recusada", color: "#C98A92" },
  { key: "degraded", label: "degradado", color: "#A99BE6" },
];

const STEPS = [
  { key: "guard", label: "guard", color: "#8E8BBE", ms: 110 },
  { key: "route", label: "route", color: "#A99BE6", ms: 190 },
  { key: "retrieve", label: "retrieve", color: "#67BDE0", ms: 240 },
  { key: "rerank", label: "rerank", color: "#5FA8E8", ms: 410 },
  { key: "assess", label: "assess", color: "#78E9CD", ms: 300 },
  { key: "answer", label: "answer", color: "#9FE1CB", ms: 980 },
  { key: "verify", label: "verify", color: "#C0C0E0", ms: 360 },
];

const PROVIDERS = [
  { name: "Groq", color: "#8E8BBE", state: "disponível", ok: true },
  { name: "OpenRouter", color: "#78E9CD", state: "em pausa até 14:20 · 429", ok: false },
  { name: "Cerebras", color: "#B08868", state: "disponível", ok: true },
];

const CHAIN = [
  ["route", "3.1-8b", [["groq"], ["cerebras"]]],
  ["assess", "3.3-70b", [["groq"], ["openrouter", true], ["cerebras"]]],
  ["answer", "3.3-70b", [["groq"], ["openrouter", true], ["cerebras"]]],
  ["verify", "3.1-8b", [["groq"], ["cerebras"]]],
];

const RECENT = [
  ["01/12 13:58", "What kind of distributed systems has he built on AWS?", "answered", "2,4 s"],
  ["01/12 13:41", "Como o site foi feito?", "answered", "1,9 s"],
  ["01/12 13:12", "Ele já trabalhou com Kubernetes em produção?", "notInSources", "1,6 s"],
  ["01/12 12:47", "Which stack does the RAG API use?", "answered", "2,2 s"],
  ["01/12 12:30", "Qual foi o último projeto dele?", "answered", "2,7 s"],
  ["01/12 11:54", "Does he speak German?", "notInSources", "1,4 s"],
];

/* deterministic pseudo-random, so the page looks the same on every load */
let seed = 7;
function rand() {
  seed = (seed * 16807) % 2147483647;
  return (seed - 1) / 2147483646;
}

const DAYS = 30;
const DAILY = Array.from({ length: DAYS }, (_, i) => {
  const base = 70 + Math.round(60 * Math.sin(i / 4.5) ** 2 + rand() * 50 + i * 1.2);
  const answered = Math.round(base * (0.84 + rand() * 0.06));
  const notInSources = Math.round(base * (0.06 + rand() * 0.04));
  const declined = Math.round(base * (0.02 + rand() * 0.03));
  const degraded = i === 17 ? 22 : Math.round(rand() * 2);
  return { day: dayLabel(i - DAYS + 1), answered, notInSources, declined, degraded };
});

const SPEND_DAYS = 14;
const SPEND = Array.from({ length: SPEND_DAYS }, (_, i) => {
  const answer = i === 9 ? 0.071 : 0.008 + rand() * 0.03;
  const other = i === 9 ? 0.009 : 0.002 + rand() * 0.01;
  return { day: dayLabel(i - SPEND_DAYS + 1), answer, other };
});
SPEND[SPEND_DAYS - 1] = { day: dayLabel(0), answer: 0.022, other: 0.008 };

const STEP_DAYS = 14;
const STEP_MS = STEPS.map((s) =>
  Array.from({ length: STEP_DAYS }, (_, d) => Math.round(s.ms * (0.8 + rand() * 0.4 + (d === 9 ? 0.35 : 0)))),
);

function dayLabel(offset) {
  const d = new Date(2026, 11, 1 + offset);
  return `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}`;
}

/* ---------- Helpers ---------- */

const $ = (id) => document.getElementById(id);
function el(tag, attrs = {}, text) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}
function svg(tag, attrs = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}
function legend(target, items) {
  for (const it of items) {
    const li = el("li");
    const sw = el("i");
    sw.style.background = it.color;
    li.append(sw, it.label);
    target.append(li);
  }
}
function brl(n) {
  return `US$ ${n.toFixed(3).replace(".", ",")}`;
}

/* ---------- KPIs ---------- */

function renderKpis(windowDays) {
  const box = $("kpis");
  box.replaceChildren();
  for (const [label, value, unit, tone] of KPIS[windowDays]) {
    const wrap = el("div");
    const dd = el("dd", tone ? { class: tone } : {}, value);
    if (unit) dd.append(el("small", {}, unit));
    wrap.append(el("dt", {}, label), dd);
    box.append(wrap);
  }
  for (const b of document.querySelectorAll(".seg button")) {
    const on = b.dataset.window === String(windowDays);
    b.classList.toggle("is-active", on);
    b.setAttribute("aria-pressed", String(on));
  }
}
for (const b of document.querySelectorAll(".seg button")) {
  b.addEventListener("click", () => renderKpis(Number(b.dataset.window)));
}
renderKpis(30);

/* ---------- Topics and cited sources ---------- */

for (const [label, pct] of TOPICS) {
  const li = el("li", { title: `${label}: ${pct}%` });
  const track = el("span", { class: "track" });
  const fill = el("span", { class: "fill" });
  fill.style.width = `${(pct / TOPICS[0][1]) * 100}%`;
  fill.style.display = "block";
  track.append(fill);
  li.append(el("span", {}, label), track, el("span", { class: "pct" }, `${pct}%`));
  $("topics").append(li);
}

const maxCited = CITED[0][2];
CITED.forEach(([title, kind, count], i) => {
  const li = el("li");
  const t = el("span", { class: "title" }, title);
  t.append(el("span", { class: "kind" }, kind));
  const c = el("span", { class: "count" });
  const bar = el("span", { class: "bar" });
  bar.style.width = `${(count / maxCited) * 70}px`;
  c.append(bar, String(count));
  li.append(el("span", { class: "rank" }, String(i + 1).padStart(2, "0")), t, c);
  $("cited").append(li);
});

/* ---------- Stacked bar chart (SVG) ---------- */

function stackedBars(target, rows, series, { max, ticks, fmt, ceil, labelEvery, tipTitle }) {
  const W = target.clientWidth;
  const H = target.clientHeight;
  const pad = { l: 34, r: 6, t: 8, b: 20 };
  const iw = W - pad.l - pad.r;
  const ih = H - pad.t - pad.b;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
  const y = (v) => pad.t + ih - (v / max) * ih;

  const grid = svg("g", { class: "grid" });
  const axis = svg("g", { class: "axis" });
  for (const t of ticks) {
    grid.append(svg("line", { x1: pad.l, x2: W - pad.r, y1: y(t), y2: y(t) }));
    const tx = svg("text", { x: pad.l - 6, y: y(t) + 3.5, "text-anchor": "end" });
    tx.textContent = fmt(t);
    axis.append(tx);
  }
  root.append(grid, axis);

  const step = iw / rows.length;
  const bw = Math.max(3, step * 0.62);
  const tip = el("div", { class: "tip", hidden: "" });
  rows.forEach((row, i) => {
    const g = svg("g", { class: "col" });
    let acc = 0;
    const x = pad.l + i * step + (step - bw) / 2;
    for (const s of series) {
      const v = row[s.key];
      if (!v) continue;
      const r = svg("rect", { class: "seg", x, width: bw, y: y(acc + v), height: Math.max(0, y(acc) - y(acc + v)), fill: s.color, rx: 1.5 });
      g.append(r);
      acc += v;
    }
    const hit = svg("rect", { x: pad.l + i * step, width: step, y: pad.t, height: ih, fill: "transparent" });
    g.append(hit);
    g.addEventListener("pointerenter", () => {
      tip.replaceChildren(el("div", {}, tipTitle(row)));
      for (const s of series) {
        const line = el("div", {}, `${s.label} `);
        line.append(el("b", {}, fmt(row[s.key], true)));
        tip.append(line);
      }
      tip.hidden = false;
      const left = Math.min(W - 150, Math.max(0, x - 40));
      tip.style.left = `${left}px`;
      tip.style.top = `${Math.max(0, y(acc) - 90)}px`;
    });
    g.addEventListener("pointerleave", (e) => {
      if (e.pointerType !== "touch") tip.hidden = true; // on touch the value stays until the next tap
    });
    root.append(g);
    if ((rows.length - 1 - i) % labelEvery === 0) {
      const tx = svg("text", { x: x + bw / 2, y: H - 5, "text-anchor": "middle" });
      tx.textContent = row.day;
      axis.append(tx);
    }
  });

  if (ceil !== undefined) {
    root.append(svg("line", { class: "ceil", x1: pad.l, x2: W - pad.r, y1: y(ceil), y2: y(ceil) }));
    const lb = svg("text", { class: "ceil-label", x: W - pad.r, y: y(ceil) - 5, "text-anchor": "end" });
    lb.textContent = "teto";
    root.append(lb);
  }
  target.replaceChildren(root, tip);
}

legend($("daily-legend"), RESULTS);
function drawDaily() {
  stackedBars($("daily"), DAILY, RESULTS, {
    max: 200, ticks: [0, 50, 100, 150, 200], fmt: (v) => String(v ?? 0), labelEvery: 5,
    tipTitle: (r) => r.day,
  });
}
function drawSpend() {
  stackedBars($("spend"), SPEND, [
    { key: "answer", label: "answer", color: "#67BDE0" },
    { key: "other", label: "outros passos", color: "#78E9CD" },
  ], {
    max: 0.12, ticks: [0, 0.04, 0.08, 0.12], ceil: 0.1, labelEvery: 3,
    fmt: (v, long) => (long ? brl(v ?? 0) : (v ?? 0).toFixed(2).replace(".", ",")),
    tipTitle: (r) => r.day,
  });
}

/* ---------- Recent questions ---------- */

const RESULT_LABEL = Object.fromEntries(RESULTS.map((r) => [r.key, r.label]));
const GO_ICON = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h4v4M13 3 7.5 8.5M12 9.5V13H3V4h3.5"/></svg>';
for (const [when, q, result, time] of RECENT) {
  const tr = el("tr");
  const chip = el("span", { class: `chip chip--${result === "answered" ? "answered" : "not-in-sources"}` }, RESULT_LABEL[result]);
  const go = el("a", { class: "go", href: "#", "aria-label": `Abrir o trace de: ${q}` });
  go.innerHTML = GO_ICON;
  const cells = [el("td", { class: "when" }, when), el("td", { title: q }, q), el("td"), el("td", { class: "num" }, time), el("td")];
  cells[2].append(chip);
  cells[4].append(go);
  tr.append(...cells);
  $("recent").append(tr);
}

/* ---------- Status and chain ---------- */

for (const p of PROVIDERS) {
  const li = el("li");
  const logo = el("span", { class: "logo" });
  logo.style.background = p.color;
  const state = el("span", { class: `state${p.ok ? "" : " wait"}` });
  state.append(el("i", { class: `dot ${p.ok ? "dot--ok" : "dot--wait"}` }), p.state);
  li.append(logo, el("span", {}, p.name), state);
  $("providers").append(li);
}

for (const [step, model, providers] of CHAIN) {
  const li = el("li");
  const row = el("div", { class: "models" });
  providers.forEach(([name, paused], i) => {
    if (i) row.append(el("span", { class: "arrow", "aria-hidden": "true" }, "→"));
    row.append(el("span", { class: `m${paused ? " paused" : ""}`, title: `${name}/llama-${model}${paused ? ": em pausa (429)" : ""}` }, name));
  });
  li.append(el("span", { class: "step" }, step), el("span", { class: "model" }, `llama-${model}`), row);
  $("chain").append(li);
}

/* ---------- Budget gauge ---------- */

function drawGauge(spent, cap, cutAt) {
  const g = $("gauge");
  const cx = 110, cy = 112, r = 92;
  const pt = (f) => {
    const a = Math.PI * (1 - f);
    return [cx + r * Math.cos(a), cy - r * Math.sin(a)];
  };
  const arc = (f0, f1) => {
    const [x0, y0] = pt(f0);
    const [x1, y1] = pt(f1);
    // a semicircle never spans more than 180°, so the large-arc flag is always 0
    return `M ${x0} ${y0} A ${r} ${r} 0 0 1 ${x1} ${y1}`;
  };
  const defs = svg("defs");
  const lg = svg("linearGradient", { id: "gauge-grad", x1: "0", y1: "0", x2: "1", y2: "0" });
  lg.append(svg("stop", { offset: "0", "stop-color": "#E9A85A" }), svg("stop", { offset: "1", "stop-color": "#F9DC8E" }));
  defs.append(lg);
  const f = Math.min(1, spent / cap);
  const [mx0, my0] = [cx + (r - 13) * Math.cos(Math.PI * (1 - cutAt)), cy - (r - 13) * Math.sin(Math.PI * (1 - cutAt))];
  const [mx1, my1] = [cx + (r + 9) * Math.cos(Math.PI * (1 - cutAt)), cy - (r + 9) * Math.sin(Math.PI * (1 - cutAt))];
  const [lx, ly] = [cx + (r + 22) * Math.cos(Math.PI * (1 - cutAt)), cy - (r + 22) * Math.sin(Math.PI * (1 - cutAt))];
  const label = svg("text", { class: "mark-label", x: lx, y: ly, "text-anchor": "middle" });
  label.textContent = "80%";
  g.append(
    defs,
    svg("path", { d: arc(0, 1), fill: "none", stroke: "rgba(192,192,224,.14)", "stroke-width": 12, "stroke-linecap": "round" }),
    svg("path", { d: arc(cutAt, 1), fill: "none", stroke: "rgba(245,213,138,.16)", "stroke-width": 12 }),
    svg("path", { d: arc(0, f), fill: "none", stroke: "url(#gauge-grad)", "stroke-width": 12, "stroke-linecap": "round", style: "filter: drop-shadow(0 0 6px rgba(249,201,118,.55))" }),
    svg("line", { x1: mx0, y1: my0, x2: mx1, y2: my1, stroke: "#F5D58A", "stroke-width": 2 }),
    label,
  );
}
drawGauge(0.03, 0.1, 0.8);

/* ---------- 3D: time per step × day ---------- */

legend($("steps-legend"), STEPS);

function steps3d() {
  const host = $("steps3d");
  const canvas = $("steps-canvas");
  const tip = $("steps-tip");
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  } catch {
    host.append(el("p", { class: "hint" }, "Sem WebGL: os números estão na tabela de tempos."));
    return;
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 100);
  const CAM = new THREE.Vector3(3.2, 5.4, 13);
  const LOOK = new THREE.Vector3(0.2, 0.55, 0);
  const placeCamera = () => {
    // narrow panels (phone) need the camera further back to keep all bars in view
    const back = Math.max(1, 2.4 / camera.aspect);
    camera.position.copy(CAM).sub(LOOK).multiplyScalar(back).add(LOOK);
    camera.lookAt(LOOK);
  };

  scene.add(new THREE.AmbientLight(0x8899bb, 0.9));
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(5, 10, 6);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x9fe1cb, 0.8);
  rim.position.set(-6, 4, -6);
  scene.add(rim);

  const group = new THREE.Group();
  scene.add(group);
  const maxMs = Math.max(...STEP_MS.flat());
  const H = 3.4;
  const gapX = 0.66, gapZ = 0.8, size = 0.4;
  const ox = ((STEP_DAYS - 1) * gapX) / 2;
  const oz = ((STEPS.length - 1) * gapZ) / 2;

  const floor = new THREE.GridHelper(Math.max(STEP_DAYS * gapX, STEPS.length * gapZ) + 1, 16, 0x2a3550, 0x1a2234);
  floor.position.y = -0.01;
  floor.material.transparent = true;
  floor.material.opacity = 0.6;
  group.add(floor);

  const geo = new THREE.BoxGeometry(size, 1, size);
  geo.translate(0, 0.5, 0);
  const bars = [];
  STEPS.forEach((s, si) => {
    const color = new THREE.Color(s.color);
    STEP_MS[si].forEach((ms, d) => {
      const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.1, emissive: color, emissiveIntensity: 0.18 });
      const m = new THREE.Mesh(geo, mat);
      m.scale.y = (ms / maxMs) * H;
      m.position.set(d * gapX - ox, 0, oz - si * gapZ);
      m.userData = { step: s.label, day: dayLabel(d - STEP_DAYS + 1), ms };
      group.add(m);
      bars.push(m);
    });
  });

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    placeCamera();
  }
  resize();
  new ResizeObserver(resize).observe(host);
  if (matchMedia("(pointer: coarse)").matches) {
    host.querySelector(".axis-note").textContent = "ms médios · 14 dias · toque numa barra";
  }

  const ray = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  let hovered = null;
  let drag = null;
  let yaw = -0.22, targetYaw = -0.22;

  host.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "touch") return; // touch: a tap shows the tooltip, the page keeps scrolling
    drag = { x: e.clientX, yaw: targetYaw };
    host.setPointerCapture(e.pointerId);
  });
  host.addEventListener("pointerup", (e) => {
    drag = null;
    if (e.pointerType === "touch") probe(e); // a tap shows the bar under the finger
  });
  host.addEventListener("pointermove", (e) => {
    if (drag) {
      targetYaw = Math.max(-1.1, Math.min(0.5, drag.yaw + (e.clientX - drag.x) / 160));
      return;
    }
    if (e.pointerType !== "touch") probe(e);
  });
  function probe(e) {
    const r = host.getBoundingClientRect();
    mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, camera);
    const hit = ray.intersectObjects(bars)[0]?.object ?? null;
    if (hit !== hovered) {
      if (hovered) hovered.material.emissiveIntensity = 0.18;
      hovered = hit;
      if (hit) hit.material.emissiveIntensity = 0.7;
    }
    if (hit) {
      const { step, day, ms } = hit.userData;
      tip.replaceChildren(el("div", {}, `${step} · ${day}`));
      tip.firstChild.append(" ", el("b", {}, `${ms} ms`));
      tip.hidden = false;
      tip.style.left = `${Math.min(r.width - 140, e.clientX - r.left + 12)}px`;
      tip.style.top = `${e.clientY - r.top - 34}px`;
    } else {
      tip.hidden = true;
    }
  }
  host.addEventListener("pointerleave", (e) => {
    if (e.pointerType === "touch") return;
    tip.hidden = true;
    if (hovered) hovered.material.emissiveIntensity = 0.18;
    hovered = null;
  });

  const t0 = performance.now();
  function frame(now) {
    const sway = REDUCED || drag ? 0 : Math.sin((now - t0) / 4200) * 0.08;
    yaw += (targetYaw + sway - yaw) * 0.08;
    group.rotation.y = yaw;
    renderer.render(scene, camera);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

/* ---------- Touch: a tap outside a chart, or a scroll, closes its tooltip ---------- */

function closeTips() {
  document.querySelectorAll(".tip").forEach((t) => { t.hidden = true; });
}
document.addEventListener("pointerdown", (e) => {
  if (e.pointerType === "touch" && !e.target.closest("g.col, .steps3d")) closeTips();
});
addEventListener("scroll", closeTips, { passive: true });

/* ---------- Boot ---------- */

function drawCharts() {
  drawDaily();
  drawSpend();
}
document.fonts.ready.then(() => {
  drawCharts();
  steps3d();
  if (!REDUCED) beams();
});
let resizeTimer;
addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(drawCharts, 120);
});
