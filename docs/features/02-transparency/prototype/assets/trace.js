import { beams } from "./light.js";

const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- Example trace (invented, coherent with the /dash/ page) ---------- */

const TOTAL_MS = 2780;

const FACTS = [
  ["Tempo total", "2,8 s", "mono"],
  ["Custo total", "US$ 0,0004", "mono"],
  ["Língua", "en", "mono"],
  ["Intent", "career_fact", "mono"],
  ["Versão do corpus", "7", "mono"],
  ["Data", "01/12 13:58", "mono"],
];

// [step, start ms, duration ms, model, tokens in, tokens out, cost, extra]
const STEPS = [
  ["guard", 0, 140, "regras + classificador local", null, null, 0],
  ["route", 140, 210, "groq/llama-3.1-8b", 412, 18, 0],
  ["cache", 350, 12, "miss", null, null, 0],
  ["retrieve", 362, 230, "bge-m3 local · 24 candidatos", null, null, 0],
  ["rerank", 592, 420, "cross-encoder local", null, null, 0],
  ["assess", 1012, 310, "groq/llama-3.3-70b", 1840, 42, 0],
  // one span per step: the fallback is the span's reason, not a row (LLD "Data", trace_spans)
  ["answer", 1322, 1098, "cerebras/llama-3.3-70b", 2210, 236, 0.0004, { fallback: "rate_limited" }],
  ["verify", 2420, 360, "groq/llama-3.1-8b", 1980, 64, 0],
];

const STEP_COLOR = {
  guard: "#8E8BBE", route: "#A99BE6", cache: "#5D6A7E", retrieve: "#67BDE0",
  rerank: "#5FA8E8", assess: "#78E9CD", answer: "#9FE1CB", verify: "#C0C0E0",
};

const CLAIMS = [
  ["He has built event-driven pipelines on AWS, with queues feeding Lambda workers that enrich and route records.", true, [1, 2]],
  ["Most of these systems ran in several stages, with a queue between each stage to absorb traffic spikes.", true, [1]],
  ["He also built the API behind this site, with Postgres and pgvector for retrieval.", true, [3]],
  ["Day to day he works mostly in Python, with AWS services such as Lambda, SQS and ECS.", true, [4]],
  ["Those pipelines handled millions of events per day.", false, []],
];

// [cited as, title, kind, excerpt, similarity, rerank]
const FOUND = [
  [1, "FAQ: What kind of distributed systems has he built on AWS?", "FAQ", "Event-driven pipelines on AWS: queues between stages, Lambda workers for enrichment and routing…", 0.82, 0.94],
  [2, "Career narrative", "narrativa", "…most of the systems were pipelines: queues, Lambda processing with enrichment, and…", 0.74, 0.81],
  [3, "How this site was built", "doc do site", "The API is Django with Postgres; retrieval uses pgvector with a hybrid search…", 0.61, 0.66],
  [4, "Résumé", "currículo", "Senior software engineer. Python, AWS (Lambda, SQS, ECS), Postgres…", 0.66, 0.58],
  [null, "FAQ: What stack does he use day to day?", "FAQ", "Python and Django on the backend, Postgres, AWS for infrastructure…", 0.59, 0.41],
  [null, "zorzo-api: agent and defenses", "projeto", "The agent runs guard, route, retrieve, rerank, assess, answer and verify…", 0.55, 0.33],
];

/* ---------- Helpers ---------- */

const $ = (id) => document.getElementById(id);
function el(tag, attrs = {}, text) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}
const ms = (v) => `${v.toLocaleString("pt-BR")} ms`;
// zero is shown as a cost (free model, cached answer); cost_usd has 6 decimals
const usd = (v) => `US$ ${v ? String(Number(v.toFixed(6))).replace(".", ",") : "0"}`;
const tokens = (i, o) => (i === null ? "—" : `${i.toLocaleString("pt-BR")} / ${o.toLocaleString("pt-BR")}`);
const CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3.5 8.3 3 3 6-6.4"/></svg>';
const WARN = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 4v5"/><path d="M8 11.6v.4"/></svg>';
const GO = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h4v4M13 3 7.5 8.5M12 9.5V13H3V4h3.5"/></svg>';

/* ---------- Header ---------- */

for (const [label, value, cls] of FACTS) {
  const d = el("div");
  d.append(el("dt", {}, label), el("dd", cls ? { class: cls } : {}, value));
  $("facts").append(d);
}

/* ---------- Waterfall ---------- */

$("steps-sum").textContent = `${STEPS.length} passos · 1 fallback · ${ms(TOTAL_MS)}`;
const SCALE_STEP = 500;
for (let t = 0; t <= TOTAL_MS; t += SCALE_STEP) {
  const tick = el("span", { class: "tick" }, t === 0 ? "0" : `${(t / 1000).toFixed(1).replace(".", ",")} s`);
  tick.style.left = `${(t / TOTAL_MS) * 100}%`;
  $("wf-scale").append(tick);
}

const tip = $("wf-tip");
STEPS.forEach(([step, start, dur, model, tin, tout, cost, extra = {}]) => {
  const li = el("li", { class: `wf-row${extra.cut ? " is-cut" : ""}${extra.fallback ? " is-fallback" : ""}` });
  const name = el("span", { class: "wf-step" }, step);
  if (extra.fallback) name.append(el("span", { class: "fb", title: `fallback: ${extra.fallback}` }, "fallback"));
  const track = el("span", { class: "wf-track" });
  const bar = el("span", { class: "wf-bar" });
  bar.style.left = `${(start / TOTAL_MS) * 100}%`;
  bar.style.width = `max(3px, ${(dur / TOTAL_MS) * 100}%)`;
  bar.style.setProperty("--c", STEP_COLOR[step]);
  track.append(bar);
  if (extra.cut) {
    const x = el("span", { class: "wf-cut" }, `╳ ${extra.cut}`);
    x.style.left = `calc(${((start + dur) / TOTAL_MS) * 100}% + 4px)`;
    track.append(x);
  }
  const modelCell = el("span", { class: "wf-model", title: model }, model);
  li.append(name, track, el("span", { class: "r mono" }, ms(dur)), modelCell, el("span", { class: "r mono dim" }, tokens(tin, tout)), el("span", { class: "r mono" }, usd(cost)));
  li.addEventListener("pointerenter", () => {
    tip.replaceChildren(el("div", {}, `${step} · começou em ${ms(start)}`));
    const line = el("div", {}, "duração ");
    line.append(el("b", {}, ms(dur)));
    tip.append(line);
    if (extra.fallback) tip.append(el("div", { class: "amber" }, `fallback: a entrada anterior da cadeia falhou (${extra.fallback})`));
    tip.hidden = false;
    const wf = $("wf").getBoundingClientRect();
    const r = bar.getBoundingClientRect();
    tip.style.left = `${Math.min(wf.width - 240, Math.max(0, r.left - wf.left))}px`;
    tip.style.top = `${r.bottom - wf.top + 6}px`;
  });
  li.addEventListener("pointerleave", (e) => {
    if (e.pointerType !== "touch") tip.hidden = true;
  });
  $("wf-rows").append(li);
});

/* ---------- Claims and sources, linked both ways ---------- */

function clearLinks() {
  document.querySelectorAll(".is-linked").forEach((n) => n.classList.remove("is-linked"));
}
// mouse: the highlight follows the pointer; touch: a tap keeps it until the next tap
function onLeave(e) {
  if (e.pointerType !== "touch") clearLinks();
}

function highlight(ids, on) {
  for (const id of ids) {
    document.querySelectorAll(`[data-src="${id}"]`).forEach((n) => n.classList.toggle("is-linked", on));
  }
}

const confirmed = CLAIMS.filter((c) => c[1]).length;
$("claims-sum").textContent = `${confirmed} de ${CLAIMS.length} confirmadas`;
CLAIMS.forEach(([text, ok, refs], i) => {
  const li = el("li", { class: `claim ${ok ? "ok" : "warn"}`, "data-claim": String(i) });
  const mark = el("span", { class: "claim-mark" });
  mark.innerHTML = ok ? CHECK : WARN;
  const body = el("div", { class: "claim-body" });
  body.append(el("p", {}, text));
  const meta = el("div", { class: "claim-meta" }, ok ? "confirmada" : "sem apoio nas fontes");
  for (const r of refs) meta.append(el("span", { class: "ref", "data-src": String(r) }, `[${r}]`));
  body.append(meta);
  li.append(mark, body);
  li.addEventListener("pointerenter", () => { clearLinks(); highlight(refs, true); });
  li.addEventListener("pointerleave", onLeave);
  for (const r of refs) li.setAttribute(`data-cites-${r}`, "");
  $("claims").append(li);
});

FOUND.forEach(([cited, title, kind, excerpt, sim, rr], i) => {
  const tr = el("tr", cited ? { "data-src": String(cited) } : {});
  const rank = el("td", { class: "rank mono" });
  rank.append(cited ? el("span", { class: "ref solid" }, `[${cited}]`) : el("span", { class: "dim" }, String(i + 1)));
  const doc = el("td", { class: "doc", title });
  doc.append(el("span", { class: "doc-title" }, title), el("span", { class: "kind" }, kind));
  const score = (v, cls) => {
    const td = el("td", { class: "score" });
    const bar = el("span", { class: `sbar ${cls}` });
    const fill = el("span");
    fill.style.width = `${v * 100}%`;
    bar.append(fill);
    td.append(bar, el("span", { class: "mono" }, v.toFixed(2).replace(".", ",")));
    return td;
  };
  const go = el("a", { class: "go", href: "#", "aria-label": `Abrir ${title}` });
  go.innerHTML = GO;
  const goTd = el("td");
  goTd.append(go);
  tr.append(rank, doc, el("td", { class: "excerpt", title: excerpt }, excerpt), score(sim, "sim"), score(rr, "rr"), goTd);
  if (cited) {
    tr.addEventListener("pointerenter", () => {
      clearLinks();
      tr.classList.add("is-linked");
      document.querySelectorAll(`[data-cites-${cited}]`).forEach((n) => n.classList.add("is-linked"));
    });
    tr.addEventListener("pointerleave", onLeave);
  }
  $("found").append(tr);
});

/* Touch: a tap outside the timeline, the claims and the cited sources, or a scroll, closes what a tap opened */
function closeAll() {
  tip.hidden = true;
  clearLinks();
}
document.addEventListener("pointerdown", (e) => {
  if (e.pointerType === "touch" && !e.target.closest(".wf-row, .claim, tr[data-src]")) closeAll();
});
addEventListener("scroll", closeAll, { passive: true });

document.fonts.ready.then(() => {
  if (!REDUCED) beams();
});
