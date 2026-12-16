// Subscription Finder page. Replays one recorded real run (data/run.json): a person sends a card statement to
// Subscription Finder over Fetch.ai, says two subscriptions are fine (kept in Agent Memory), then sends next
// year's statement as a PDF. Every merchant, price and line number comes from that run; the statement rows from
// the sample files (data/statement-*.json); the tested numbers from data/proof.json. Pictures are generated.
const $ = (id) => document.getElementById(id);
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const usd = (x, cents = true) => "$" + Number(x).toLocaleString("en-US", { minimumFractionDigits: cents ? 2 : 0, maximumFractionDigits: cents ? 2 : 0 });
let RUN, PROOF, ROWS, at = 0, timers = [], sel = null, view = null;

// a picture for each kind of service (generated icons, no brand logos)
const ICON = [[/spotify|music|audible|sirius|pandora/i, "music"], [/times|news|journal|post|atlantic/i, "news"],
  [/youtube|max|hulu|disney|paramount|peacock|crunchy/i, "play"], [/netflix/i, "popcorn"], [/tv|stream/i, "tv"],
  [/microsoft|office|adobe|notion|docs/i, "doc"], [/patreon|donat|support/i, "heart"], [/norton|mcafee|antivirus|vpn|secur/i, "shield"],
  [/password|1pass|lastpass|key/i, "key"], [/fitness|gym|peloton/i, "dumbbell"], [/cloud|dropbox|drive|icloud|storage/i, "cloud"]];
const icon = (name) => (ICON.find(([re]) => re.test(name)) || [0, "tv"])[1];

function rowsFor(which) {
  if (view === which) return;
  view = which;
  const R = ROWS[which];
  $("paper-name").textContent = which === "first" ? "Card statement · CSV" : "Next year · PDF";
  $("paper-count").textContent = `${R.length} lines`;
  $("rows").style.transition = "none";
  $("rows").style.transform = "translateY(0)";
  $("rows").innerHTML = R.map(([n, t, a]) => `<li data-n="${n}"><span class="n">${n}</span><span class="t">${esc(t)}</span><span>${a.toFixed(2)}</span></li>`).join("");
}

function scrollTo(line, animate) {
  const li = $("rows").querySelector(`[data-n="${line}"]`);
  const win = document.querySelector(".paper-win");
  const y = li ? Math.max(0, Math.min(li.offsetTop - 40, $("rows").scrollHeight - win.clientHeight)) : 0;
  $("rows").style.transition = animate ? "" : "none";
  $("rows").style.transform = `translateY(${-y}px)`;
}

function mark(findings, only) {
  const hit = new Map();
  findings.forEach((f) => { if (!only || only === f) f.lines.forEach((n) => hit.set(n, f.change === "price_increase")); });
  $("rows").querySelectorAll("li").forEach((li) => {
    const n = Number(li.dataset.n);
    li.classList.toggle("hit", hit.has(n));
    li.classList.toggle("up", hit.get(n) === true);
    li.classList.toggle("dim", !!only && !hit.has(n));
  });
}

function cards(findings, kept = [], interactive = true) {
  $("cards").innerHTML = findings.map((f, i) => {
    const tag = f.change === "price_increase" ? `<span class="tag">↑ was ${usd(f.old_price)}</span>` :
      f.change === "trial_to_paid" ? `<span class="tag trial">trial → paid</span>` : "";
    const cls = ["card", f.change !== "none" && f.change === "price_increase" ? "up" : "", kept.includes(f.merchant) ? "kept" : ""].join(" ");
    return `<li class="${cls}" data-i="${i}" title="${esc(f.merchant)}${f.lines.length ? `: statement lines ${f.lines.join(", ")}` : ": you said it is fine"}">` +
      `<span class="ok">✓</span><img src="img/${icon(f.merchant)}.jpg" alt="">` +
      `<div style="min-width:0"><div class="nm">${esc(f.merchant)}</div><div class="mo">${usd(f.monthly)}<small>/mo</small></div></div>${tag}${interactive ? `<button type="button" class="proof-button" aria-label="Show statement lines for ${esc(f.merchant)}"></button>` : ""}</li>`;
  }).join("");
  $("cards").querySelectorAll(".proof-button").forEach((button) => {
    button.onclick = () => { stop(); proof(Number(button.closest(".card").dataset.i)); };
    button.onfocus = () => { if (!button.closest(".card").classList.contains("in")) { stop(); proof(Number(button.closest(".card").dataset.i)); } };
  });
}

const sum = (fs) => fs.reduce((s, f) => s + f.monthly, 0);
function total(m, y) { $("big").textContent = usd(m); $("year").textContent = y; }
function note(html) { $("note").innerHTML = html ? `<span class="badge${html.up ? " up" : ""}">${html.up ? html.text : html}</span>` : ""; }
function current(step) { document.querySelectorAll(".rail button").forEach((b) => b.setAttribute("aria-current", Number(b.dataset.step) === step));
  const on = document.querySelector('.rail [aria-current="true"]');
  if (on) on.parentElement.scrollLeft = on.offsetLeft - 16;   // on a phone the row scrolls
}
function stop() { timers.forEach(clearTimeout); timers = []; }

function found(animate) {
  at = 1; current(1);
  const F = RUN.S.first.findings;
  rowsFor("first"); cards(F);
  const all = $("cards").querySelectorAll(".card");
  if (!animate) {
    all.forEach((c) => c.classList.add("in")); mark(F); scrollTo(0);
    total(sum(F), `${usd(sum(F) * 12, false)} a year`);
    note(`${F.length} charges repeat <i>in ${ROWS.first.length} statement lines</i>`);
    return;
  }
  total(0, ""); note("");
  // the statement scrolls; each repeating charge lights up and stacks into a card
  const order = F.map((f, i) => [Math.min(...f.lines), i]).sort((a, b) => a[0] - b[0]);
  requestAnimationFrame(() => { $("rows").style.transition = ""; scrollTo(ROWS.first[ROWS.first.length - 1][0], true); });
  let m = 0;
  order.forEach(([, i], k) => timers.push(setTimeout(() => {
    const f = F[i];
    f.lines.forEach((n) => { const li = $("rows").querySelector(`[data-n="${n}"]`); if (li) li.classList.add("hit"), li.classList.toggle("up", f.change === "price_increase"); });
    all[i].classList.add("in");
    m += f.monthly;
    total(m, "");
  }, 450 + k * (4800 / order.length))));
  timers.push(setTimeout(() => {
    total(sum(F), `${usd(sum(F) * 12, false)} a year`);
    note(`${F.length} charges repeat <i>in ${ROWS.first.length} statement lines</i>`);
  }, 5600));
}

function proof(i) {
  at = 2; current(2);
  const F = RUN.S.first.findings;
  if (view !== "first" || $("cards").children.length !== F.length) { rowsFor("first"); cards(F); }
  const f = F[i ?? 0];
  $("cards").querySelectorAll(".card").forEach((c, k) => { c.classList.add("in"); c.classList.toggle("sel", k === (i ?? 0)); c.classList.toggle("faint", k !== (i ?? 0)); });
  mark(F, f); scrollTo(Math.min(...f.lines), true);
  total(f.monthly, `${f.merchant} · ${usd(f.yearly, false)} a year`);
  note(`${f.lines.length} lines prove it <i>${f.lines.slice(0, 8).join(", ")}${f.lines.length > 8 ? " …" : ""}</i>`);
}

function wentUp() {
  at = 3; current(3);
  const F = RUN.S.first.findings;
  rowsFor("first"); cards(F);
  const isUp = (f) => f.change === "price_increase";
  const ups = F.filter(isUp);
  $("cards").querySelectorAll(".card").forEach((c, k) => { c.classList.add("in"); c.classList.toggle("sel", isUp(F[k])); c.classList.toggle("faint", !isUp(F[k])); });
  mark(ups.length ? ups : F);
  if (ups.length) scrollTo(Math.min(...ups[0].lines), true);
  const perMonth = { weekly: 52 / 12, monthly: 1, yearly: 1 / 12 };
  const extra = ups.reduce((s, f) => s + (f.price - f.old_price) * (perMonth[f.cadence] ?? 1), 0);
  total(extra, "more a month than before the price went up");
  note({ up: true, text: ups.map((f) => `${esc(f.merchant)} ${usd(f.old_price)} → ${usd(f.price)}`).join(" · ") });
}

function tellOnce() {
  at = 4; current(4);
  const N = RUN.S.next;
  const fine = (N.kept_cost || []).map((k) => ({ ...k, change: "none", lines: [] }));
  rowsFor("next"); cards([...N.findings, ...fine], N.kept, false);
  $("cards").querySelectorAll(".card").forEach((c) => { c.style.cursor = "default"; });
  $("cards").querySelectorAll(".card").forEach((c) => c.classList.add("in"));
  mark(N.findings.filter((f) => !N.kept.includes(f.merchant))); scrollTo(0);
  const left = N.findings.filter((f) => !N.kept.includes(f.merchant));
  total(sum(left), `${N.kept.length} you said are fine, not counted`);
  $("note").innerHTML = `<span class="say">“${esc(RUN.S.fine.user_says)}”</span>`;
}

function tested() {
  at = 5; current(5);
  const P = PROOF;
  rowsFor("first");
  mark([]);
  total(P.found_monthly, `in ${P.statements} unseen statements`);
  const label = { monthly: "Monthly", yearly: "Yearly", price_increase: "Price went up", trial_to_paid: "Trial → paid", lookalike: "Rent, groceries… left out" };
  $("cards").innerHTML = `<li class="board"><span class="badge note-badge">${P.false_subscriptions} false subscriptions</span><div class="bars">` +
    Object.entries(P.per_kind).map(([k, v]) => `<span>${label[k]}</span><span class="bar"><span style="width:${v.pct}%"></span></span><b>${v.ok}/${v.total}</b>`).join("") + "</div></li>";
  $("note").innerHTML = "";
}

const STEPS = { 1: () => found(false), 2: () => proof(0), 3: wentUp, 4: tellOnce, 5: tested };

function autoplay() {
  stop();
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return found(false);
  found(true);
}

const undated = (t) => t.replace(/\s*\(since \d{4}-\d{2}-\d{2}\)/g, "").replace(/ since \d{4}-\d{2}-\d{2}/g, "");

function fillBelow() {
  const addr = Object.keys(RUN.agents).find((k) => RUN.agents[k] === "Subscription Finder");
  $("addr").textContent = addr;
  $("chat-link").href = `https://asi1.ai/ai/${addr}`;
  $("run-steps").innerHTML = RUN.steps.map((s) =>
    `<li><b>${s.file ? `attaches ${esc(s.file)}` : `“${esc(s.user_says)}”`}</b>\n${esc(undated(s.reply))}</li>`).join("");
}

document.querySelectorAll(".rail button").forEach((b) => b.onclick = () => { stop(); STEPS[b.dataset.step](); });
document.addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight") { stop(); STEPS[Math.min(5, at + 1)](); }
  if (e.key === "ArrowLeft") { stop(); STEPS[Math.max(1, at - 1)](); }
});

Promise.all(["data/run.json", "data/proof.json", "data/statements.json"].map((u) => fetch(u).then((r) => r.json())))
  .then(([run, proof, rows]) => {
    RUN = run; PROOF = proof; ROWS = rows;
    RUN.S = Object.fromEntries(run.steps.map((s) => [s.id, s]));
    RUN.S.first.findings.sort((a, b) => Math.min(...a.lines) - Math.min(...b.lines));   // cards stack in the order the scroll meets them
    fillBelow();
    const want = parseInt(new URLSearchParams(location.search).get("step"));
    want ? STEPS[want]() : autoplay();
  })
  .catch(() => { document.querySelector(".headline").textContent = "Could not load the recorded run."; });
