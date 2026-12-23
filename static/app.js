const main = document.getElementById("main"), tip = document.getElementById("tip");
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const MINUS = "\u2212", SYMBOL = { USD: "$", EUR: "\u20ac", GBP: "\u00a3", JPY: "\u00a5" };
let run = 0, scan = null, company = null, pull = {};
const view = { kind: "operations", sector: "", again: false, limit: 20 };

const money = (v, cur = "USD") => {
  if (v == null) return "n/a";
  const a = Math.abs(v), [size, u] = a >= 1e12 ? [1e12, "T"] : a >= 1e9 ? [1e9, "B"] : [1e6, "M"], d = u !== "M" || a < 1e7 ? 2 : a < 1e8 ? 1 : 0;
  return `${v < 0 ? MINUS : ""}${SYMBOL[cur] || cur + " "}${(a / size).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d })}${u}`;
};
const day = s => s ? new Date(s + "T12:00").toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" }) : "";
const have = a => a.filter(v => v != null);

async function api(path) {
  let res;
  try { res = await fetch(path); } catch { throw new Error("The app isn't responding. Check that its window is still open."); }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Something went wrong. Check the app's window for details.");
  return body;
}

const foot = "<footer>Figures come from the annual reports companies file with the SEC. A flag is a reason to look closer, not a prediction: growing companies and home builders often spend cash ahead of sales. This is analysis for learning, not investment advice.</footer>";

/* ---------- start page ---------- */
function opening() {
  // a drawing, not data
  return `<svg viewBox="0 0 460 260" role="img" aria-label="Drawing: a rising profit line and a falling cash line, with a widening gap between them">
    <path d="M10 130C150 126 280 96 370 44L370 216C280 172 150 134 10 130Z" fill="var(--gap)"/>
    <path d="M10 130C150 126 280 96 370 44" fill="none" stroke="var(--profit)" stroke-width="5" stroke-linecap="round"/><path d="M10 130C150 134 280 172 370 216" fill="none" stroke="var(--cash)" stroke-width="5" stroke-linecap="round"/>
    <text class="strong" x="384" y="49">Profit</text><text class="strong" x="384" y="221">Cash</text></svg>`;
}

async function home() {
  const me = ++run;
  company = null;
  document.title = "cashgap: profitable, but short of cash";
  main.innerHTML = `<div class="top"><div><h1>Profitable, but short of cash</h1><p class="lead">A company can report a profit and still run low on money to pay its bills. cashgap finds the ones where profit and cash are pulling apart.</p></div>${opening()}</div>
    <section id="scan"><h2>Scanning the latest annual reports</h2><p class="soft">Reading figures for every company that files with the SEC. This takes up to a minute the first time, then loads straight away.</p></section>
    <section><h2>What each check covers</h2><div class="how"><div><h3>Where the cash went</h3><p>A step-by-step path from profit to the change in cash.</p></div><div><h3>Warning signs</h3><p>Late-paying customers, unsold inventory, debt coming due, and payouts it can't afford.</p></div><div><h3>The year ahead</h3><p>What is left if next year repeats this one, and what would close the gap.</p></div></div></section>${foot}`;
  try {
    scan ||= await api("/api/scan");
    if (me === run) drawScan();
  } catch (e) { if (me === run) document.getElementById("scan").innerHTML = `<h2>The market scan didn't load</h2><p class="soft">${esc(e.message)} You can still check a single company above.</p>`; }
}

function spread(r, big) {
  const W = 190, x = v => W / 2 + v / big * (W / 2 - 8), low = r.kind === "operations" ? r.cfo : r.free;
  return `<svg viewBox="0 0 ${W} 22" data-tip="${esc(`Profit: ${money(r.profit)}\nCash from operations: ${money(r.cfo)}${r.free == null ? "" : `\nAfter investment: ${money(r.free)}`}`)}" aria-hidden="true"><line x1="${W / 2}" x2="${W / 2}" y1="2" y2="20" stroke="var(--line)"/><rect x="${x(low)}" y="8" width="${Math.max(1, x(r.profit) - x(low))}" height="6" fill="var(--gap)"/><circle cx="${x(r.profit)}" cy="11" r="5" fill="var(--profit)"/><circle cx="${x(low)}" cy="11" r="5" fill="var(--cash)"/></svg>`;
}

function drawScan() {
  const s = scan, all = s.rows, ops = all.filter(r => r.kind === "operations"), sectors = [...new Set(all.map(r => r.sector).filter(Boolean))].sort();
  const rows = all.filter(r => r.kind === view.kind && (!view.sector || r.sector === view.sector) && (!view.again || r.again)), shown = rows.slice(0, view.limit);
  const low = r => r.kind === "operations" ? r.cfo : r.free;
  document.getElementById("scan").innerHTML = `${s.demo ? '<p class="demo">Demo data. Every company in this list is invented.</p>' : ""}
    <h2>${ops.length.toLocaleString("en-US")} companies made a profit in ${s.year} while their operations used up cash</h2>
    <p class="soft">Out of ${s.checked.toLocaleString("en-US")} listed companies checked, with profit of at least ${money(s.min_profit)}. Another ${(all.length - ops.length).toLocaleString("en-US")} brought in cash but spent more than that on investment. Banks, insurers and other financial companies are left out, because customers' money flows through their cash figures.</p>
    <div class="bar"><div class="seg" role="group" aria-label="Type of gap"><button data-kind="operations" aria-pressed="${view.kind === "operations"}">Operations used cash</button><button data-kind="investment" aria-pressed="${view.kind === "investment"}">Investment outran cash</button></div>
      ${sectors.length ? `<label><span class="sr">Sector</span><select id="sector"><option value="">All sectors</option>${sectors.map(x => `<option ${x === view.sector ? "selected" : ""}>${esc(x)}</option>`).join("")}</select></label>` : ""}
      ${view.kind === "operations" ? `<label><input type="checkbox" id="again" ${view.again ? "checked" : ""}> Second year running</label>` : ""}</div>
    ${shown.length ? `<table class="list"><thead><tr><th class="l">Company</th><th>Profit</th><th>${view.kind === "operations" ? "Cash from operations" : "Cash after investment"}</th><th class="l"><span class="sr">Gap</span></th><th class="l">Main reason</th></tr></thead><tbody>
    ${shown.map(r => { const big = Math.max(r.profit, -low(r)); return `<tr><td class="l"><button data-go="${esc(r.ticker)}">${esc(r.name)}</button><small>${esc(r.ticker)}${r.industry ? `, ${esc(r.industry)}` : ""}</small></td><td data-l="Profit">${money(r.profit)}</td><td class="neg" data-l="${view.kind === "operations" ? "Cash from operations" : "Cash after investment"}">${money(low(r))}</td><td class="spread">${spread(r, big)}</td><td class="l why">${esc(r.reason)}${r.again ? '<br><span class="tag">Second year running</span>' : ""}</td></tr>`; }).join("")}</tbody></table>
    ${rows.length > shown.length ? `<button class="btn" data-more="1">Show more (${rows.length - shown.length} left)</button>` : ""}` : '<p class="soft">No companies match these filters.</p>'}`;
}

/* ---------- company ---------- */
function lines(d) {
  const ys = d.years, cur = d.currency, small = innerWidth < 800, W = small ? 460 : 1080, H = small ? 300 : 340, L = 8, R = small ? 92 : 150, T = 24, B = 34, all = ys.flatMap(y => have([y.profit, y.cfo]));
  if (ys.length < 2 || all.length < 4) return "";
  let lo = Math.min(0, ...all), hi = Math.max(0, ...all); const pad = (hi - lo) * .06; lo -= lo < 0 ? pad : 0; hi += pad;
  const x = i => L + 24 + i * (W - L - R - 24) / (ys.length - 1), y = v => T + (hi - v) / (hi - lo) * (H - T - B);
  const path = k => ys.map((q, i) => q[k] == null ? "" : `${i && ys[i - 1][k] != null ? "L" : "M"}${x(i)} ${y(q[k])}`).join("");
  const full = ys.every(q => q.profit != null && q.cfo != null), last = ys.at(-1);
  let a = y(last.profit ?? 0), b = y(last.cfo ?? 0); if (Math.abs(a - b) < 38) { const m = (a + b) / 2, s = a <= b ? 1 : -1; a = m - 19 * s; b = m + 19 * s; }
  // shade only the stretches where cash is below profit
  const bands = full ? ys.slice(1).map((q, i) => { const p = ys[i], g0 = p.profit - p.cfo, g1 = q.profit - q.cfo; if (g0 <= 0 && g1 <= 0) return ""; const cut = g0 * g1 < 0 ? g0 / (g0 - g1) : null, X = cut == null ? null : x(i) + cut * (x(i + 1) - x(i)), Y = cut == null ? null : y(p.profit + cut * (q.profit - p.profit)); const pts = cut == null ? [[x(i), y(p.profit)], [x(i + 1), y(q.profit)], [x(i + 1), y(q.cfo)], [x(i), y(p.cfo)]] : g1 > 0 ? [[X, Y], [x(i + 1), y(q.profit)], [x(i + 1), y(q.cfo)]] : [[x(i), y(p.profit)], [X, Y], [x(i), y(p.cfo)]]; return `<polygon points="${pts.map(z => z.join(",")).join(" ")}" fill="var(--gap)"/>`; }).join("") : "";
  const step = (W - L - R - 24) / (ys.length - 1);
  return `<section><h2>Profit and cash over time</h2><svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(ys.map(q => `${q.label}: profit ${money(q.profit, cur)}, cash from operations ${money(q.cfo, cur)}`).join("; "))}">${bands}
    <line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" stroke="var(--soft)"/><text x="${L}" y="${y(0) - 5}">0</text>
    <path d="${path("profit")}" fill="none" stroke="var(--profit)" stroke-width="3" stroke-linejoin="round"/><path d="${path("cfo")}" fill="none" stroke="var(--cash)" stroke-width="3" stroke-linejoin="round"/>
    ${ys.map((q, i) => `${q.profit == null ? "" : `<circle cx="${x(i)}" cy="${y(q.profit)}" r="4.5" fill="var(--profit)"/>`}${q.cfo == null ? "" : `<circle cx="${x(i)}" cy="${y(q.cfo)}" r="4.5" fill="var(--cash)"/>`}<text x="${x(i)}" y="${H - 8}" text-anchor="middle">${esc(q.label)}</text><rect x="${x(i) - step / 2}" y="0" width="${step}" height="${H}" fill="transparent" data-tip="${esc(`${q.label}\nProfit: ${money(q.profit, cur)}\nCash from operations: ${money(q.cfo, cur)}\nAfter investment: ${money(q.free, cur)}`)}"/>`).join("")}
    ${last.profit == null ? "" : `<text class="strong" x="${W - R + 14}" y="${a}">Profit</text><text x="${W - R + 14}" y="${a + 17}">${money(last.profit, cur)}</text>`}${last.cfo == null ? "" : `<text class="strong" x="${W - R + 14}" y="${b}">Cash</text><text x="${W - R + 14}" y="${b + 17}">${money(last.cfo, cur)}</text>`}</svg></section>`;
}

function waterfall(d) {
  const s = d.bridge, cur = d.currency; if (!s) return "";
  let run = 0; const bars = s.map(b => { const from = b.kind === "total" ? 0 : run; run = b.kind === "total" ? b.value : run + b.value; return { ...b, from, to: run }; });
  const all = bars.flatMap(b => [b.from, b.to]), small = innerWidth < 800, W = small ? 460 : 1080, row = small ? 46 : 34, L = small ? 0 : 290, R = 92, H = bars.length * row + 6, lo = Math.min(0, ...all), hi = Math.max(0, ...all), x = v => L + (v - lo) / (hi - lo || 1) * (W - L - R);
  return `<section><h2>Where the cash went</h2><p class="soft">From ${esc(d.label)} profit, line by line. Bold lines are totals.</p><svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(bars.map(b => `${b.label}: ${money(b.value, cur)}`).join("; "))}"><line x1="${x(0)}" x2="${x(0)}" y1="0" y2="${H}" stroke="var(--line)"/>
    ${bars.map((b, i) => { const y0 = i * row, bar = small ? y0 + 21 : y0 + 7, h = small ? 16 : 20, a = x(Math.min(b.from, b.to)), z = x(Math.max(b.from, b.to)), t = b.kind === "total"; return `<text class="${t ? "strong" : ""}" x="${small ? 0 : L - 16}" y="${small ? y0 + 14 : y0 + 22}" text-anchor="${small ? "start" : "end"}">${esc(b.label)}</text><rect x="${a}" y="${bar}" width="${Math.max(2, z - a)}" height="${h}" rx="2" fill="${t ? "var(--ink)" : b.value < 0 ? "var(--cash)" : "var(--profit)"}"/>${i < bars.length - 1 ? `<line x1="${x(b.to)}" x2="${x(b.to)}" y1="${bar + h}" y2="${bar + row}" stroke="var(--soft)" stroke-dasharray="2 3"/>` : ""}<text class="${t ? "strong" : ""}" x="${z + 8}" y="${bar + (small ? 13 : 15)}">${money(b.value, cur)}</text>`; }).join("")}</svg><p class="soft small">Orange used cash, blue brought it in. "Everything else" lines are what is left after the items above, so the steps always add up.</p></section>`;
}

const LEVEL = { problem: "Problem", watch: "Watch", ok: "Fine" };
const LEVER = { receivables: ["Customers pay sooner by", "days to collect now"], inventory: ["Hold less inventory by", "days of inventory now"], payables: ["Pay suppliers later by", "days to pay now"] };

function released() {
  const d = company;
  return Object.entries(d.levers).reduce((a, [k, l]) => a + (l.day && l.now != null ? l.day * (pull[k] || 0) : 0), 0);
}
function outcome() {
  const d = company, r = released(), end = d.ahead ? d.ahead.end + r : null;
  return `Frees up <b>${money(r, d.currency)}</b> of cash, once.${end == null ? "" : d.ahead.end < 0 ? end >= 0 ? ` That would close the gap, leaving ${money(end, d.currency)}.` : ` The gap would still be ${money(-end, d.currency)}.` : ` Cash after the year ahead would be ${money(end, d.currency)}.`}`;
}

function yearAhead(d) {
  const a = d.ahead, cur = d.currency, on = Object.entries(d.levers).filter(([, l]) => l.day && l.now != null);
  if (!a && !on.length) return "";
  return `<section class="two">${a ? `<div><h2>If next year repeats this one</h2><table class="sum"><tr><td class="l">Cash and short-term investments</td><td>${money(a.start, cur)}</td></tr><tr><td class="l">Free cash flow, same as ${esc(d.label)}</td><td>${money(a.free, cur)}</td></tr><tr><td class="l">Debt due within a year</td><td>${a.due ? money(-a.due, cur) : "None reported"}</td></tr><tr><td class="l">${a.end < 0 ? "Shortfall" : "Left over"}</td><td class="${a.end < 0 ? "neg" : ""}">${money(a.end, cur)}</td></tr></table><p class="soft small">Simple arithmetic, not a forecast. It assumes no new borrowing, dividends or buybacks, and that debt due is repaid instead of renewed.</p></div>` : ""}
    ${on.length ? `<div><h2>What would free up cash</h2>${on.map(([k, l]) => `<label class="slider"><span>${LEVER[k][0]} <output id="o-${k}">${pull[k] || 0} days</output></span><input type="range" min="0" max="${Math.max(5, Math.min(60, Math.round(k === "payables" ? 30 : l.now * .5)))}" value="${pull[k] || 0}" data-pull="${k}"><small class="soft">${Math.round(l.now)} ${LEVER[k][1]}. Each day is worth ${money(l.day, cur)}.</small></label>`).join("")}<p class="release" id="release">${outcome()}</p></div>` : ""}</section>`;
}

function drawCompany() {
  const d = company;
  const who = `<p class="who"><b>${esc(d.name)}</b> (${esc(d.ticker)})${d.industry ? `, ${esc(d.industry)}` : ""}. ${esc(d.label)}, year ended ${day(d.end)}.${d.filing?.url ? ` <a href="${esc(d.filing.url)}" target="_blank" rel="noopener">Open the filing</a>` : ""}</p>`;
  const demo = d.demo ? `<p class="demo">Demo data. ${d.ticker === "LULU" ? "These lululemon figures are real, from its SEC filings." : "This company is invented."}</p>` : "";
  if (!d.covered) { main.innerHTML = `${demo}${who}<h1>Not a fair test here</h1><p class="lead">Banks, insurers and other financial companies hold customers' money, and it moves through their cash flow. Comparing profit with cash would say little about their health.</p>${foot}`; return; }
  const rank = { problem: 0, watch: 1, ok: 2 }, signs = [...d.signs].sort((a, b) => rank[a.level] - rank[b.level]);
  main.innerHTML = `${demo}<div class="${d.verdict.key}">${who}<h1>${esc(d.verdict.title)}</h1><p class="lead">${esc(d.verdict.text)}</p></div>${lines(d)}
    <section><h2>Warning signs</h2><div class="signs">${signs.map(s => `<div class="sign"><span class="lv ${s.level}">${LEVEL[s.level]}</span><b>${esc(s.name)}</b><span>${esc(s.text)}</span></div>`).join("") || '<p class="soft">There isn\'t enough data for any check.</p>'}</div></section>${waterfall(d)}${yearAhead(d)}<p style="margin-top:48px"><a href="/">Back to the market scan</a></p>${foot}`;
}

async function open(text) {
  text = text.trim(); if (!text) return;
  const me = ++run;
  main.innerHTML = `<h2>Checking ${esc(text)}</h2><p class="soft">Reading its annual reports.</p>`;
  scrollTo(0, 0);
  try {
    const hits = await api(`/api/search?q=${encodeURIComponent(text)}`), exact = hits.find(h => h.ticker === text.toUpperCase());
    const d = await api(`/api/company/${encodeURIComponent((exact || hits[0])?.ticker || text)}`);
    if (me !== run) return;
    company = d; pull = {};
    document.title = `${d.name} | cashgap`;
    const url = `?c=${encodeURIComponent(d.ticker)}`;
    if (location.search !== url) history.pushState(null, "", url);
    drawCompany();
  } catch (e) { if (me === run) main.innerHTML = `<h2>Couldn't check ${esc(text)}</h2><p class="soft">${esc(e.message)}</p><p style="margin-top:20px"><a href="/">Back to the market scan</a></p>`; }
}

document.getElementById("search").addEventListener("submit", e => { e.preventDefault(); open(document.getElementById("q").value); });
let typing;
document.addEventListener("input", e => {
  const el = e.target;
  if (el.dataset.pull) { pull[el.dataset.pull] = +el.value; document.getElementById(`o-${el.dataset.pull}`).textContent = `${el.value} days`; document.getElementById("release").innerHTML = outcome(); }
  else if (el.id === "q") { clearTimeout(typing); typing = setTimeout(async () => { const h = await api(`/api/search?q=${encodeURIComponent(el.value)}`).catch(() => []); document.getElementById("hits").innerHTML = h.map(x => `<option value="${esc(x.ticker)}">${esc(x.name)}</option>`).join(""); }, 150); }
});
main.addEventListener("change", e => {
  if (e.target.id === "sector") view.sector = e.target.value; else if (e.target.id === "again") view.again = e.target.checked; else return;
  view.limit = 20; const id = e.target.id; drawScan(); document.getElementById(id).focus();
});
main.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.go) open(b.dataset.go);
  else if (b.dataset.kind) { Object.assign(view, { kind: b.dataset.kind, again: false, limit: 20 }); drawScan(); document.querySelector(`[data-kind="${b.dataset.kind}"]`).focus(); }
  else if (b.dataset.more) { view.limit += 30; drawScan(); document.querySelector("[data-more]")?.focus({ preventScroll: true }); }
});
document.addEventListener("pointermove", e => {
  const el = e.target.closest?.("[data-tip]"); tip.hidden = !el; if (!el) return;
  tip.textContent = el.dataset.tip;
  tip.style.left = `${Math.max(8, Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8))}px`; tip.style.top = `${Math.max(8, Math.min(e.clientY + 16, innerHeight - tip.offsetHeight - 8))}px`;
});
const route = () => { const c = new URLSearchParams(location.search).get("c"); c ? open(c) : home(); };
addEventListener("popstate", route);
route();
