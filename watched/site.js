const SHOWS = {
  "Raw":       {short:"RAW", col:["#e0283a","#4a0710"]},
  "SmackDown": {short:"SD",  col:["#2f6fe0","#0a1d45"]},
  "WWE PLE":   {short:"PLE", col:["#d9a520","#3d2c05"]},
  "Dynamite":  {short:"DYN", col:["#c9a227","#1a1a1a"]},
  "Collision": {short:"COL", col:["#7a4cd9","#1c0f3a"]},
  "Rampage":   {short:"RMP", col:["#e05a1f","#3a1405"]},
};
const BASE = new URL(".", document.currentScript.src).pathname;  // where the section lives, normally /watched/
const PAGE = document.body.dataset.page;  // wrestler, title, event, rumble or show; not set on the main page
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const MONL = ["January","February","March","April","May","June","July","August","September","October","November","December"];
const fd = d => `${+d.slice(8,10)} ${MON[+d.slice(5,7)-1]} ${d.slice(0,4)}`;
const initials = n => n.replace(/^The /,"").split(/[\s-]+/).map(x => x[0]).join("").slice(0,2).toUpperCase();
const progBar = (l, r, pct, col) => `<div class="prog"><div class="top"><span>${l}</span><span>${r}</span></div><div class="bar"><i data-w="${pct}" style="background:${col}"></i></div></div>`;
const grow = root => setTimeout(() => root.querySelectorAll(".bar i").forEach(b => b.style.width = b.dataset.w + "%"), 60);
// for searching: no capitals, accents or punctuation, so "finn balor" finds Finn Bálor
const flat = s => s.normalize("NFD").replace(/[\u0300-\u036f'’.]/g, "").toLowerCase().replace(/ø/g, "o").replace(/[^a-z0-9/]+/g, " ").trim();
const AEW = ["Dynamite","Collision","Rampage"], isAEW = e => AEW.includes(e.show);
let D, EV, P = {}, O = {}, RUM = {}, T = {}, EVID = {}, LAST, LIVE, MET, DIED;
const and = a => a.length < 3 ? a.join(" & ") : a.slice(0,-1).join(", ") + " & " + a[a.length-1];
const plural = (n, w) => `${n.toLocaleString("en-GB")} ${w}${n === 1 ? "" : "s"}`;
const pctOf = (w, l) => w + l ? Math.round(w / (w + l) * 100) + "%" : "–";
const days = (a, b) => Math.round((new Date(b) - new Date(a)) / 864e5);
const dayTxt = n => n ? plural(n, "day") : "less than a day";
const tally = (o, k) => o[k] = (o[k] || 0) + 1;

const toPerson = n => `${BASE}wrestlers/${D.people[n]}/`, toEvent = k => `${BASE}events/${D.groups[k]}/`;

fetch(BASE + "data.json").then(r => r.json()).then(init).catch(err => { console.error(err); $(PAGE ? "#page" : "#t-overview").innerHTML = '<div class="loading">Couldn\'t load the data — try refreshing.</div>'; if (!PAGE) showTab("overview"); });

function init(data){
  D = data; EV = data.events; LIVE = new Map(Object.entries(data.live)); MET = new Map(Object.entries(data.met)); DIED = data.died || {};
  EV.forEach((e, i) => { e.i = i; e.label ||= e.title; });  // "label" is there for two-night PLEs
  EV.forEach(e => { EVID[e.id] = e; e.matches.forEach((m, mi) => { m.main = mi === e.matches.length - 1; m.teams.forEach(t => t.n.forEach(n => {
    if (!D.people[n]) return;  // opponents the source doesn't name have no page
    const p = P[n] || (P[n] = {n, a:[], w:0, l:0, d:0, shows:{}, names:{}});
    const res = m.nc ? "D" : t.w ? "W" : "L";
    p.a.push({e, m, t, res}); p[res === "W" ? "w" : res === "L" ? "l" : "d"]++; tally(p.shows, e.show); (p.names[used(n, m)] ||= []).push(e.date);
  })); }); });
  // RUM: every Rumble each person was in. O: people only in Rumbles before the watched shows, who have a page but no matches counted
  RR = [...D.past, ...D.rumbles]; OLD = D.rumbles[0].date.slice(0,4);
  RR.forEach(r => r.rows.forEach(x => { const n = rrWho(r, x.n); (RUM[n] ||= []).push({r, x}); if (!P[n]) O[n] ||= {n, a:[], w:0, l:0, d:0, shows:{}, names:{}}; if (O[n]) (O[n].names[x.n] ||= []).push(r.date); }));
  D.titles.forEach(t => T[t.id] = t);
  LAST = EV[EV.length-1].date;
  D.changes = EV.flatMap(e => e.matches.filter(m => m.out === "new").map(m => ({e, m})));
  if (PAGE) { startPage(); return; }
  const from = EV[0].date, to = EV[EV.length-1].date;
  const shows = Object.keys(SHOWS).filter(s => EV.some(e => e.show === s)).map(s => s === "WWE PLE" ? "PLEs" : s);
  $("#cover").textContent = `${shows.join(" · ")} · ${fd(from)} to ${fd(to)}`;
  startHub();
}

/* ---------- match rendering ---------- */
const dag = n => DIED[n] ? ' <span class="dag" title="Died ' + fd(DIED[n].date) + '">†</span>' : "";
const plain = (a, m) => and(a.map(n => esc(used(n, m)) + dag(n)));
const icons = n => `${dag(n)}${LIVE.has(n) ? " 🎟️" : ""}${MET.has(n) ? " 🤝" : ""}`;
// pass the match to show the name used that night; the link goes to the person
const used = (n, m) => m && m.as && m.as[n] || n;
const pn = (n, m) => P[n] || O[n] ? `<a class="p" href="${toPerson(n)}">${esc(used(n, m))}</a>${icons(n)}` : esc(used(n, m)) + dag(n);
const pnames = (a, m) => and(a.map(n => pn(n, m)));
const evLink = e => `<a class="lk" href="${BASE}shows/${e.id}/">${esc(e.label)}</a>`;
const isElim = m => m.rr != null || /battle royal/i.test(m.type);
const mmss = t => t >= 3600 ? `${Math.floor(t/3600)}:${String(Math.floor(t%3600/60)).padStart(2,"0")}:${String(t%60).padStart(2,"0")}` : `${Math.floor(t/60)}:${String(t%60).padStart(2,"0")}`;
const rrSlug = r => `${r.date.slice(0,4)}-${r.who}`;
const rrName = r => `${r.who === "men" ? "Men's" : "Women's"} Royal Rumble`;
const nth = n => n + (n % 100 > 10 && n % 100 < 14 ? "th" : ["th","st","nd","rd"][n % 10] || "th");
const wonBy = (m, f) => `<b>${f(m.teams[0].n, m)}</b> won the ${rrName(D.rumbles[m.rr])}, last throwing out ${f(m.teams[1].n, m)}`;
// what kind of match it was, worked out from the teams when the source doesn't say
function kind(m){
  const big = m.teams.some(t => t.n.length > 1), sizes = m.teams.map(t => t.n.length);
  if (!big || /\btag\b|wargames|handicap/i.test(m.type)) return "";
  if (m.teams.length > 2) return `${m.teams.length}-way tag match`;
  if (sizes[0] !== sizes[1]) return "Handicap match";
  return {2:"Tag team match", 3:"Six-person tag match", 4:"Eight-person tag match", 5:"10-person tag match"}[sizes[0]] || "Tag match";
}
const typeTxt = m => [m.type && !/^singles match$/i.test(m.type) ? m.type : "", kind(m)].filter(Boolean).join(" · ");
const fin = m => m.fin && !m.nc ? `<span class="fin">${esc(m.fin)}</span>` : "";
const teamTxt = (t, m) => t.n.length > 1 && t.tn && !t.n.includes(t.tn) && t.tn !== t.n.join(" & ") ? `${esc(t.tn)} (${pnames(t.n, m)})` : pnames(t.n, m);
// one match: which match it was and how long it went, what it was for, who won and lost, then how it ended
function matchCard(m, head, main){
  const side = (cls, word, html) => `<div class="side ${cls}"><b>${word}</b><div>${html}</div></div>`;
  const team = t => teamTxt(t, m) + (t.c && m.belts.length ? ' <span class="ch0" title="Champion going in">(c)</span>' : "");
  // tag teams get a line each, so it's clear who was with whom
  const teams = ts => ts.map(team).join(ts.length < 7 && ts.some(t => t.n.length > 1) ? "<br>" : ", ");
  const w = m.teams.filter(t => t.w), l = m.teams.filter(t => !t.w);
  let sides, duo = true;
  if (!m.teams.length) { sides = `<div>${esc(m.desc)}</div>`; duo = false; }
  else if (m.rr != null) sides = side("won", "WON", pnames(w[0].n, m)) + side("", "LAST", `${pnames(l[0].n, m)} <span class="how">was the last one out.</span> <a class="lk" href="${BASE}rumbles/${rrSlug(D.rumbles[m.rr])}/">All ${m.teams.length} entrants</a>`);
  else if (m.nc) { sides = m.teams.map((t, i) => side("", i ? "VS" : "", team(t))).join(""); duo = false; }
  else sides = side("won", "WON", teams(w)) + side(l.length > 6 ? "many" : "", "LOST", teams(l));
  const tag = {new:`<span class="tag new">NEW CHAMP</span>`, ret:`<span class="tag">RETAINED</span>`, retdq:`<span class="tag">RETAINED (${m.fin === "DQ" ? "DQ" : "COUNT-OUT"})</span>`}[m.out] || "";
  const st = [m.title, typeTxt(m)].filter(Boolean).join(" · "), end = (m.nc ? `<span class="fin">${esc(m.fin)}</span>` : m.rr != null ? "" : fin(m)) + tag;
  return `<div class="m${main ? " main" : ""}"><div class="mh"><span>${head}</span>${m.dur ? `<span class="len" title="Match length">⏱ ${mmss(m.dur)}</span>` : ""}</div>${st ? `<div class="st${m.belts.length ? " t" : ""}">${esc(st)}</div>` : ""}<div class="sides${duo ? " duo" : ""}">${sides}</div>${end ? `<div class="mf">${end}</div>` : ""}</div>`;
}
const showCard = e => e.matches.map((m, i) => matchCard(m, m.main ? "Main event" : `Match ${i+1}`, m.main)).join("") || '<p class="how">No matches recorded.</p>';
// time in the ring across a PLE, only when every match has a length
function ringTime(e){
  if (e.show !== "WWE PLE" || !e.matches.length || e.matches.some(m => !m.dur)) return "";
  const t = Math.round(e.matches.reduce((a, m) => a + m.dur, 0) / 60);
  return ` · ⏱ ${t >= 60 ? `${Math.floor(t/60)}h ` : ""}${t % 60}m in the ring`;
}
function epCard(e, open){
  const S = SHOWS[e.show] || {short:e.show.slice(0,3), col:["#555","#222"]};
  const main = e.matches[e.matches.length-1];
  const mainTxt = main ? (main.rr != null ? wonBy(main, plain) : main.teams.length > 8 && main.type ? esc(main.type.replace(/: winner$/i, "")) : main.teams.length ? main.teams.map(t => plain(t.n, main)).join(" vs ") : esc(main.desc)) : "";
  const titles = e.matches.filter(m => m.belts.length).length;
  return `<details class="ep" data-i="${e.i}"${open ? " open" : ""}><summary><span class="sb" style="background:linear-gradient(150deg,${S.col[0]},${S.col[1]})"><b>${S.short}</b><small>${+e.date.slice(8,10)} ${MON[+e.date.slice(5,7)-1]}</small></span>
    <span><div class="nm">${esc(e.label)}</div><div class="meta">${fd(e.date)}${e.city ? " · " + esc(e.city) : ""} · ${e.matches.length} matches${titles ? ` · 🏆 ${titles}` : ""}${ringTime(e)}</div>${mainTxt ? `<div class="meta">Main event: ${mainTxt}</div>` : ""}</span><span class="chev">▾</span></summary><div class="body">${open ? showCard(e) : ""}</div></details>`;
}
document.addEventListener("toggle", ev => { const d = ev.target; if (d.classList && d.classList.contains("ep") && d.open) { const b = d.querySelector(".body"); if (!b.innerHTML) b.innerHTML = showCard(EV[d.dataset.i]); } }, true);

const span = d => { const a = d[0].slice(0,4), b = d[d.length-1].slice(0,4); return a === b ? a : `${a}–${b}`; };
// every name someone has used here, Rumbles before the watched shows included: name -> the dates of those Rumbles
const oldNames = n => { const o = {}; (RUM[n] || []).filter(x => !x.r.ev).forEach(({r, x}) => (o[x.n] ||= []).push(r.date)); return o; };
const aka = p => [...new Set([...Object.keys(p.names), ...Object.keys(oldNames(p.n))])].filter(k => k !== p.n);
const rrCount = n => new Set(RUM[n].filter(o => o.x.out !== "X").map(o => o.r)).size;
const rrTime = n => RUM[n].reduce((a, o) => a + o.x.t, 0);
const rrSpan = n => rrCount(n) ? `${plural(rrCount(n), "Royal Rumble")}, ${rrYears(n)}` : `Drawn in ${rrYears(n)} but didn't compete`;
const rrYears = n => { const x = RUM[n].filter(o => o.x.out !== "X"), a = x.length ? x : RUM[n], f = a[0].r.date.slice(0,4), l = a[a.length-1].r.date.slice(0,4); return f === l ? f : `${f}–${l}`; };
const oldTile = p => `<a class="person" href="${toPerson(p.n)}"><span class="av">${initials(p.n)}</span><span><span class="nm2">${esc(p.n)}${icons(p.n)}</span><br><span class="sm">${aka(p).length ? `<span class="aka">Also ${esc(aka(p).join(", "))}</span>` : ""}${rrSpan(p.n)}</span></span><span class="ct">👑</span></a>`;
const tile = p => O[p.n] ? oldTile(p) : `<a class="person" href="${toPerson(p.n)}"><span class="av">${initials(p.n)}</span><span><span class="nm2">${esc(p.n)}${icons(p.n)}</span><br><span class="sm">${aka(p).length ? `<span class="aka">Also ${esc(aka(p).join(", "))}</span>` : ""}${p.w}W ${p.l}L${p.d ? ` ${p.d}NC` : ""} · ${pctOf(p.w, p.l)} wins</span></span><span class="ct">${p.a.length}</span></a>`;

/* ---------- overview ---------- */
function renderOverview(){
  const people = Object.values(P), ples = EV.filter(e => e.show === "WWE PLE");
  const weekly = EV.length - ples.length, nm = EV.reduce((a,e) => a + e.matches.length, 0);
  const titleM = EV.reduce((a,e) => a + e.matches.filter(m => m.belts.length).length, 0);
  const counts = {}; EV.forEach(e => counts[e.show] = (counts[e.show] || 0) + 1);
  const maxC = Math.max(...Object.values(counts));
  const years = {}; EV.forEach(e => { const y = e.date.slice(0,4); years[y] = (years[y] || 0) + 1; });
  const maxY = Math.max(...Object.values(years));
  const top = people.sort((a,b) => b.a.length - a.a.length).slice(0, 12);
  const both = Object.values(P).filter(p => LIVE.has(p.n) || MET.has(p.n)).sort((a,b) => b.a.length - a.a.length);
  $("#t-overview").innerHTML = `<div class="stats">${[
    [weekly, "weekly episodes", "var(--c)"], [ples.length, "premium live events", "var(--gold)"], [nm.toLocaleString("en-GB"), "matches", "#5bb8ff"],
    [people.length, "wrestlers", "var(--c5)"], [titleM, "title matches", "var(--gold)"], [D.changes.length, "title changes", "#ff4d5e"],
  ].map(([n,l,c]) => `<div class="stat"><b style="color:${c}">${n}</b><span>${l}</span></div>`).join("")}</div>
  <div class="two"><div class="card"><h3 style="margin-top:0">By show</h3>${Object.entries(counts).sort((a,b) => b[1]-a[1]).map(([s,n]) => progBar(s === "WWE PLE" ? "Premium live events" : s, n, n/maxC*100, (SHOWS[s] || {col:["#888"]}).col[0])).join("")}</div>
  <div class="card"><h3 style="margin-top:0">By year</h3>${Object.entries(years).map(([y,n]) => progBar(y, n + " shows", n/maxY*100, "var(--c)")).join("")}</div></div>
  <h2>Most matches watched</h2><div class="people">${top.map(tile).join("")}</div>
  ${both.length ? `<h2>🎟️ Also seen live or met</h2><p class="sub">Wrestlers on these shows who you've seen live (🎟️) or met in person (🤝).</p><div class="people">${both.map(tile).join("")}</div>` : ""}
  ${D.unwatched.length ? `<h2>Not watched yet</h2><div class="card">${D.unwatched.map(e => `<div class="ap"><b>${esc(e.title)}</b><br><small>${fd(e.date)}</small></div>`).join("")}<p class="how" style="margin:10px 0 0">Their results stay hidden, and out of every stat, until I've watched them.</p></div>` : ""}
  <h2>Latest watched</h2>${EV.slice(-6).reverse().map(e => epCard(e)).join("")}`;
}

/* ---------- episodes ---------- */
let sf = "All", yf = "All", shown = 60;
function setupShows(){
  const shows = ["All", ...Object.keys(SHOWS).filter(s => EV.some(e => e.show === s))];
  $("#sf").innerHTML = shows.map(s => `<button class="pill${s === sf ? " on" : ""}" data-s="${s}">${s === "WWE PLE" ? "PLEs" : s} · ${s === "All" ? EV.length : EV.filter(e => e.show === s).length}</button>`).join("");
  const years = ["All", ...[...new Set(EV.map(e => e.date.slice(0,4)))].reverse()];
  $("#yf").innerHTML = years.map(y => `<button class="pill${y === yf ? " on" : ""}" data-y="${y}">${y}</button>`).join("");
  $("#sf").onclick = e => { const b = e.target.closest(".pill"); if (!b) return; sf = b.dataset.s; $("#sf").querySelectorAll(".pill").forEach(x => x.classList.toggle("on", x === b)); shown = 60; renderShows(); };
  $("#yf").onclick = e => { const b = e.target.closest(".pill"); if (!b) return; yf = b.dataset.y; $("#yf").querySelectorAll(".pill").forEach(x => x.classList.toggle("on", x === b)); shown = 60; renderShows(); };
  let t; $("#q").oninput = () => { clearTimeout(t); t = setTimeout(() => { shown = 60; renderShows(); }, 200); };
  renderShows();
}
// everything a show can be found by: names, titles, the show, its city and its date written a few ways
const showText = e => e.find ||= [...new Set([e.label, `${isAEW(e) ? "AEW" : "WWE"} ${e.show}`, e.city, e.venue, ...e.matches.flatMap(m => [m.title, ...m.teams.flatMap(t => t.n.flatMap(n => [n, used(n, m)]))])])].map(s => flat(s || "")).join(" | ");
const showDates = e => { const [y, m, d] = e.date.split("-"), M = MONL[m-1].toLowerCase(); return e.when ||= ` ${+d} ${M} ${y} | ${M} ${+d} ${y} | ${+d} ${M.slice(0,3)} ${y} | ${M.slice(0,3)} ${+d} ${y} | ${y} ${m} ${d} | ${d}/${m}/${y} | ${+d}/${+m}/${y} | ${d}/${m}/${y.slice(2)} | ${+d}/${+m}/${y.slice(2)} `; };
function findShows(list, text){
  const q = flat(text).replace(/\b(\d+)(st|nd|rd|th)\b/g, "$1");
  if (!q) return list;
  // a number has to match whole, so 8 April doesn't find the 18th or 28th
  const has = (e, w) => (/^\d+$/.test(w) ? ` ${showText(e)} `.includes(` ${w} `) : showText(e).includes(w)) || showDates(e).includes(/\d$/.test(w) ? ` ${w} ` : ` ${w}`);
  // the words together if any show has them, otherwise shows with every word somewhere
  const whole = list.filter(e => has(e, q));
  return whole.length ? whole : list.filter(e => q.split(" ").every(w => has(e, w)));
}
function renderShows(){
  const q = $("#q").value.trim();
  const list = findShows(EV.filter(e => (sf === "All" || e.show === sf) && (yf === "All" || e.date.startsWith(yf))), q).reverse();
  $("#scount").textContent = `${list.length} show${list.length === 1 ? "" : "s"}${q ? ` for “${q}”` : ""} · tap one for the full card`;
  let html = "", last = "";
  list.slice(0, shown).forEach(e => { const k = e.date.slice(0,7); if (k !== last) { html += `<div class="month">${MONL[+k.slice(5)-1]} ${k.slice(0,4)}</div>`; last = k; } html += epCard(e, !!q && list.length <= 3); });
  if (list.length > shown) html += `<button class="more" id="more">Show more (${list.length - shown} left)</button>`;
  $("#slist").innerHTML = html;
  const mb = $("#more"); if (mb) mb.onclick = () => { shown += 80; renderShows(); };
}

/* ---------- PLEs ---------- */
let pyf = "All", pgroup = "year";
const PRIZE = {"Royal Rumble":/royal rumble match/i, "Elimination Chamber":/^elimination chamber match/i, "Money in the Bank":/money in the bank ladder match$/i};
const pleName = e => e.group;  // the event without its year, number or city
function pleCard(e){
  const main = e.matches[e.matches.length-1], ch = e.matches.filter(m => m.out === "new").length;
  const w = main && main.teams.filter(t => t.w), l = main && main.teams.filter(t => !t.w);
  const prize = PRIZE[pleName(e)], won = prize ? e.matches.filter(m => prize.test(m.type) && !m.nc && !m.belts.length).map(m => plain(m.teams.find(t => t.w).n, m)) : [];
  return `<a class="ple" href="${BASE}shows/${e.id}/"><div class="pt">${esc(e.label)}</div><div class="pd">${fd(e.date)}${e.city ? " · " + esc(e.city) : ""} · ${plural(e.matches.length, "match").replace("matchs","matches")}${ch ? ` · ${plural(ch, "title change")}` : ""}</div>
    ${won.length ? `<div class="pm" style="margin-bottom:6px">🏅 ${pleName(e)} won by <b>${won.join(" and ")}</b></div>` : ""}
    ${main ? `<div class="pm">${main.belts.length ? `🏆 ${esc(main.title)}<br>` : ""}${main.rr != null ? wonBy(main, plain) : main.nc ? main.teams.map(t => plain(t.n, main)).join(" vs ") : w.length ? `<b>${w.map(t => plain(t.n, main)).join(", ")}</b> def. ${l.map(t => plain(t.n, main)).join(", ")}` : esc(main.desc)}</div>` : ""}</a>`;
}
function renderPLEs(){
  const ples = EV.filter(e => e.show === "WWE PLE"), by = {};
  const key = pgroup === "year" ? e => e.date.slice(0,4) : pleName;
  ples.slice().reverse().forEach(e => (by[key(e)] = by[key(e)] || []).push(e));
  const keys = Object.keys(by).sort(pgroup === "year" ? (a,b) => b - a : (a,b) => editions(by[b]) - editions(by[a]) || a.localeCompare(b));
  if (!by[pyf]) pyf = "All";
  const pill = (k, on, t, attr) => `<button class="pill${on ? " on" : ""}" ${attr}="${esc(k)}">${t}</button>`;
  $("#pgf").innerHTML = pill("year", pgroup === "year", "📅 By year", "data-g") + pill("event", pgroup === "event", "🏟️ By event", "data-g");
  $("#pyf").innerHTML = pgroup === "event" ? "" : pill("All", pyf === "All", `All · ${ples.length}`, "data-y") + keys.map(k => pill(k, k === pyf, `${k} · ${by[k].length}`, "data-y")).join("");
  $("#plelist").innerHTML = pgroup === "event"
    ? `<div class="tcards">${keys.map(k => { const es = by[k], last = es[0], m = last.matches[last.matches.length-1], w = m && m.teams.find(t => t.w), yrs = [...new Set(es.map(e => e.date.slice(0,4)))].reverse();
        return `<a class="tcard" href="${toEvent(k)}"><div class="pt">${esc(k)}</div><div class="cur">${plural(editions(es), "edition")}</div><div class="sm">${yrs.join(", ")}${w ? `<br>Latest main event won by ${plain(w.n, m)}` : ""}</div></a>`; }).join("")}</div>`
    : keys.filter(k => pyf === "All" || k === pyf).map(k => `<div class="month">${k}</div><div class="ples">${by[k].map(pleCard).join("")}</div>`).join("");
}
const editions = es => new Set(es.map(e => e.date.slice(0,4) + e.title)).size;
function renderEvent(id){
  const es = EV.filter(e => e.show === "WWE PLE" && D.groups[pleName(e)] === id).reverse(), el = $("#page"); if (!es.length) { location.replace(BASE + "#ples"); return; }
  const name = pleName(es[0]), ms = es.flatMap(e => e.matches.map(m => ({e, m}))), ch = ms.filter(x => x.m.out === "new"), who = {};
  ms.forEach(({m}) => m.teams.forEach(t => t.n.forEach(n => { const p = who[n] ||= {n, c:0, W:0, L:0}; p.c++; if (!m.nc) t.w ? p.W++ : p.L++; })));
  const P2 = Object.values(who), stat = (v, l, c) => `<div class="stat"><b style="color:${c}">${v}</b><span>${l}</span></div>`;
  const top = (k, sub) => P2.filter(p => p[k] > 1).sort((a,b) => b[k] - a[k] || a.L - b.L || a.n.localeCompare(b.n)).slice(0, 8).map(p => `<div class="row"><div><span class="nm2">${pn(p.n)}</span><br><span class="sm">${sub(p)}</span></div><span class="n">${p[k]}</span></div>`).join("");
  const long = ms.filter(x => x.m.dur).sort((a,b) => b.m.dur - a.m.dur).slice(0, 5);
  const prize = PRIZE[name], won = prize ? ms.filter(x => prize.test(x.m.type) && !x.m.nc && !x.m.belts.length) : [];
  const vs = m => m.rr != null ? rrName(D.rumbles[m.rr]) : m.teams.length > 2 ? (m.type || m.title || "Match") : m.teams.map(t => pnames(t.n, m)).join(" vs ");
  const res = m => m.nc ? `${m.teams.map(t => pnames(t.n, m)).join(" vs ")} (${m.fin.toLowerCase()})` : m.rr != null ? wonBy(m, pnames) : `<b>${m.teams.filter(t => t.w).map(t => pnames(t.n, m)).join(", ")}</b> def. ${m.teams.filter(t => !t.w).map(t => pnames(t.n, m)).join(", ")}`;
  const line = (e, html, extra) => `<div class="mrow"><div>${html}</div><small>${evLink(e)} · ${fd(e.date)}${extra || ""}</small></div>`;
  const a = top("c", p => `Won ${p.W}, lost ${p.L}`), b = top("W", p => `From ${plural(p.c, "match").replace("matchs","matches")}`);
  el.innerHTML = `${backBtn("ples", "All PLEs")}<h1 class="ttl">${esc(name)}</h1>
    <p class="how" style="margin:0 0 14px">${fd(es[es.length-1].date)}${es.length > 1 ? ` to ${fd(es[0].date)}` : ""}${name === "Royal Rumble" ? ` · <a class="lk" href="${BASE}#rumbles">All Rumble entrants and records</a>` : ""}</p>
    <div class="stats small">${stat(editions(es), "editions watched".replace(editions(es) === 1 ? "editions" : "", editions(es) === 1 ? "edition" : ""), "var(--gold)")}${stat(ms.length, "matches", "var(--c)")}${stat(P2.length, "wrestlers", "var(--c5)")}${stat(ch.length, ch.length === 1 ? "title change" : "title changes", "#ff6b79")}</div>
    ${won.length ? `<h2>Winners</h2><div class="card">${won.map(({e, m}) => line(e, `🏅 <b>${pnames(m.teams.find(t => t.w).n, m)}</b> <span class="how">${esc(m.type)}</span>`)).join("")}</div>` : ""}
    <h2>${es.length > 1 ? "Every show" : "The show"}</h2><div class="ples">${es.map(pleCard).join("")}</div>
    <h2>Main events</h2><div class="card">${es.filter(e => e.matches.length).map(e => { const m = e.matches[e.matches.length-1]; return line(e, res(m), m.belts.length ? ` · 🏆 ${esc(m.title)}` : ""); }).join("")}</div>
    ${ch.length ? `<h2>Title changes</h2><div class="card">${ch.map(({e, m}) => line(e, res(m), ` · 🏆 ${esc(m.title)}`)).join("")}</div>` : ""}
    <div class="two" style="margin-top:12px">${a ? `<div class="card"><h3 style="margin-top:0">Most matches here</h3>${a}</div>` : ""}${b ? `<div class="card"><h3 style="margin-top:0">Most wins here</h3>${b}</div>` : ""}
    ${long.length ? `<div class="card"><h3 style="margin-top:0">Longest matches</h3>${long.map(({e, m}) => `<div class="row"><div><span>${vs(m)}</span><br><span class="sm">${evLink(e)} ${e.date.slice(0,4)}</span></div><b>${mmss(m.dur)}</b></div>`).join("")}</div>` : ""}</div>`;
}

/* ---------- Royal Rumbles ---------- */
let rwho = "men", rsort = "t";
const rrFinish = x => x.out === "W" ? '<span class="tag new" style="margin:0">WON</span>' : x.out === "X" ? `<span style="white-space:normal">Didn't compete</span>` : `${nth(x.out)} out`;
const rrMatch = r => r.ev && EVID[r.ev].matches.find(m => m.rr === D.rumbles.indexOf(r));
// Rumbles before the watched shows (D.past) have no show page, so they keep the names used that night; "id" says whose page each name goes to
const rrWho = (r, n) => r.id && r.id[n] || n;
const rrPn = (r, n) => { if (r.ev) return pn(n, rrMatch(r)); const p = rrWho(r, n); return pn(p, {as:{[p]:n}}); };
const rrPlain = (r, a) => r.ev ? plain(a, rrMatch(r)) : and(a.map(n => esc(n) + dag(rrWho(r, n))));
const rrWins = r => r.rows.filter(x => x.out === "W");
const rrLast = r => { const top = Math.max(...r.rows.map(y => +y.out || 0)); return r.rows.find(x => x.out === top); };
const rrCity = r => r.ev ? EVID[r.ev].city : r.city;
const decade = r => r.date.slice(0,3) + "0s";
// OLD: the year Rumbles start counting as matches watched; earlier ones are in D.past
let RR = [], rdec = "", OLD = "";
function renderRumbles(){
  const el = $("#t-rumbles"), rs = RR.filter(r => r.who === rwho).reverse(), decs = [...new Set(rs.map(decade))];
  if (!decs.includes(rdec)) rdec = decs[0];
  const rows = rs.flatMap(r => r.rows.filter(x => x.out !== "X").map(x => ({...x, r}))), T2 = {}, nos = {};
  rows.forEach(x => { const n = rrWho(x.r, x.n), t = T2[n] ||= {n, rs:new Set(), t:0, el:0, w:0}; t.rs.add(x.r); t.c = t.rs.size; t.t += x.t; t.el += x.el; if (x.out === "W") { t.w++; (nos[x.no] ||= []).unshift(x.r.date.slice(0,4)); } });
  const row = (a, b, c) => `<div class="row"><div><span class="nm2">${a}</span><br><span class="sm">${b}</span></div><b>${c}</b></div>`;
  const top = (f, k, list = rows) => list.slice().sort(f).slice(0, 5).map(x => row(rrPn(x.r, x.n), `<a class="lk" href="${BASE}rumbles/${rrSlug(x.r)}/">${x.r.date.slice(0,4)}</a>, entered at ${x.no}`, k(x))).join("");
  const list = Object.values(T2).sort((a,b) => b[rsort] - a[rsort] || b.t - a.t), champs = Object.values(T2).filter(t => t.w).sort((a,b) => b.w - a.w || b.t - a.t);
  const yrs = n => rs.filter(r => rrWins(r).some(x => rrWho(r, x.n) === n)).map(r => r.date.slice(0,4)).reverse().join(", ");
  const pill = (a, k, on, t) => `<button class="pill${on ? " on" : ""}" data-${a}="${k}">${t}</button>`;
  el.innerHTML = `<div class="pills">${pill("w", "men", rwho === "men", "Men's")}${pill("w", "women", rwho === "women", "Women's")}</div>
    <div class="pills">${decs.map(d => pill("d", d, d === rdec, d)).join("")}</div>
    <div class="ples">${rs.filter(r => decade(r) === rdec).map(r => { const w = rrWins(r);
      return `<a class="ple" href="${BASE}rumbles/${rrSlug(r)}/"><div class="pt">${rrName(r)} ${r.date.slice(0,4)}</div><div class="pd">${fd(r.date)}${rrCity(r) ? " · " + esc(rrCity(r)) : ""}</div><div class="pm">🏅 <b>${rrPlain(r, w.map(x => x.n))}</b><br>${w.length > 1 ? "Both went out together and shared the win" : `Entered at ${w[0].no}, lasted ${mmss(w[0].t)}, ${plural(w[0].el, "elimination")}`}<br><span class="how">Last out: ${rrPlain(r, [rrLast(r).n])}</span></div></a>`; }).join("")}</div>
    <h2>Records</h2><div class="two"><div class="card"><h3 style="margin-top:0">Most wins</h3>${champs.slice(0, 5).map(t => row(pn(t.n), yrs(t.n), t.w)).join("")}</div><div class="card"><h3 style="margin-top:0">Luckiest entry numbers</h3>${Object.entries(nos).sort((a,b) => b[1].length - a[1].length || b[0] - a[0]).slice(0, 5).map(([n, y]) => row(`Number ${n}`, y.join(", "), y.length)).join("")}</div>
    <div class="card"><h3 style="margin-top:0">Longest in one Rumble</h3>${top((a,b) => b.t - a.t, x => mmss(x.t))}</div><div class="card"><h3 style="margin-top:0">Most eliminations in one Rumble</h3>${top((a,b) => b.el - a.el || a.t - b.t, x => x.el)}</div>
    <div class="card"><h3 style="margin-top:0">Quickest out</h3>${top((a,b) => a.t - b.t, x => mmss(x.t), rows.filter(x => x.out !== "W" && !(x.by[0] || "").startsWith("=")))}</div></div>
    <h2>Everyone's totals</h2><div class="pills">${pill("s", "t", rsort === "t", "Time")}${pill("s", "el", rsort === "el", "Eliminations")}${pill("s", "c", rsort === "c", "Appearances")}</div>
    <div class="card"><table class="tbl"><thead><tr><th>Wrestler</th><th>Rumbles</th><th>Time</th><th>Threw out</th><th>Wins</th></tr></thead><tbody></tbody></table><div id="rmore"></div></div><p class="how">From all ${rs.length} ${rwho}'s Royal Rumbles, ${rs[rs.length-1].date.slice(0,4)} to ${rs[0].date.slice(0,4)}. The ones before ${OLD} don't count towards matches watched. Shared eliminations count for everyone involved.</p>`;
  let k = 15; const draw = () => { el.querySelector("tbody").innerHTML = list.slice(0, k).map(t => `<tr><td>${pn(t.n)}</td><td>${t.c}</td><td>${mmss(t.t)}</td><td>${t.el}</td><td>${t.w}</td></tr>`).join("");
    $("#rmore").innerHTML = list.length > k ? `<button class="more">Show all ${list.length}</button>` : ""; const b = $("#rmore .more"); if (b) b.onclick = () => { k = 999; draw(); }; };
  draw();
  el.onclick = e => { const b = e.target.closest(".pill"); if (!b) return; if (b.dataset.w) rwho = b.dataset.w; else if (b.dataset.d) rdec = b.dataset.d; else rsort = b.dataset.s; const y = scrollY; renderRumbles(); scrollTo(0, y); };
}
let rorder = "no";
function renderRumble(id){
  const r = RR.find(x => rrSlug(x) === id), el = $("#page"); if (!r) { location.replace(BASE + "#rumbles"); return; }
  const inn = r.rows.filter(x => x.out !== "X"), w = rrWins(r), out = inn.filter(x => x.out !== "W" && !(x.by[0] || "").startsWith("="));
  const long = inn.reduce((a,x) => x.t > a.t ? x : a), short = out.reduce((a,x) => x.t < a.t ? x : a), els = Math.max(...inn.map(x => x.el)), most = inn.filter(x => x.el === els);
  const stat = (v, l, c) => `<div class="stat"><b style="color:${c}">${v}</b><span>${l}</span></div>`;
  const pos = x => x.out === "W" ? 99 : x.out === "X" ? -1 : x.out;
  const rows = r.rows.slice().sort(rorder === "no" ? (a,b) => a.no - b.no : rorder === "out" ? (a,b) => pos(b) - pos(a) : (a,b) => b[rorder] - a[rorder] || a.no - b.no);
  el.innerHTML = `${backBtn("rumbles", "All Royal Rumbles")}<h1 class="ttl">${rrName(r)} ${r.date.slice(0,4)}</h1>
    <p class="how" style="margin:0 0 14px">${fd(r.date)} · ${r.ev ? evLink(EVID[r.ev]) : `${esc(r.venue)}, ${esc(r.city)}`}</p>
    <div class="card" style="margin-bottom:12px"><h3 style="margin:0 0 4px">${w.length > 1 ? "Joint winners" : "Winner"}</h3><div style="font-size:1.35rem;font-weight:700">${w.map(x => rrPn(r, x.n)).join(" and ")}</div><div class="how">${w.map(x => `${w.length > 1 ? esc(x.n) + " entered" : "Entered"} at number ${x.no}, lasted ${mmss(x.t)}, ${plural(x.el, "elimination")}.`).join(" ")} Last out: ${rrPn(r, rrLast(r).n)}.${w.length > 1 ? " They hit the floor at the same time." : ""}</div></div>
    <div class="stats small">${stat(mmss(long.t), `longest: ${rrPlain(r, [long.n])}`, "var(--c5)")}${stat(els, `most eliminations: ${rrPlain(r, most.map(x => x.n))}`, "var(--gold)")}${stat(mmss(short.t), `quickest out: ${rrPlain(r, [short.n])}`, "#ff6b79")}</div>
    <h2>Entrants</h2><div class="pills">${[["no","Entry number"],["out","Finish"],["t","Time"],["el","Eliminations"]].map(([k,t]) => `<button class="pill${k === rorder ? " on" : ""}" data-o="${k}">${t}</button>`).join("")}</div>
    <div class="card"><table class="tbl rr"><thead><tr><th>#</th><th>Wrestler</th><th>Time</th><th>Threw out</th><th>Finish</th></tr></thead><tbody>${rows.map(x => `<tr><td>${x.no}</td><td>${rrPn(r, x.n)}${x.by.length ? `<div class="sm">${x.by[0][0] === "=" ? esc(x.by[0].slice(1)) : `by ${x.by.length > 5 ? `${x.by.length} wrestlers together` : x.by[0] === x.n ? "their own doing" : rrPlain(r, x.by)}`}</div>` : ""}</td><td>${x.out === "X" ? "–" : mmss(x.t)}</td><td>${x.el}</td><td>${rrFinish(x)}</td></tr>`).join("")}</tbody></table></div>
    <p class="how">${r.ev ? "Times are WWE's. " : `Rumbles before ${OLD} don't count towards matches watched. `}Shared eliminations count for everyone involved.</p>`;
  el.onclick = e => { const b = e.target.closest("[data-o]"); if (b) { rorder = b.dataset.o; const y = scrollY; renderRumble(id); scrollTo(0, y); } };
}

/* ---------- wrestlers ---------- */
let wn = 60;
function renderPeople(){
  const q = flat($("#wq").value), s = $("#ws").value, c = $("#wc").value;
  const inn = p => { const a = AEW.some(x => p.shows[x]), w = O[p.n] || Object.keys(p.shows).some(x => !AEW.includes(x)); return c === "old" ? O[p.n] : !c || (c === "both" ? a && w : c === "aew" ? a : w); };
  const list = [...Object.values(P), ...Object.values(O)].filter(inn).filter(p => !q || [p.n, ...aka(p)].some(k => flat(k).includes(q)));
  const pct = p => p.w / Math.max(1, p.w + p.l);
  list.sort(s === "az" ? (a,b) => a.n.localeCompare(b.n) : s === "wins" ? (a,b) => b.w - a.w : s === "pct" ? (a,b) => ((b.a.length >= 10) - (a.a.length >= 10)) || pct(b) - pct(a) : (a,b) => b.a.length - a.a.length);
  // people with no matches watched go last, most Rumbles first
  if (s !== "az") list.sort((a,b) => !!O[a.n] - !!O[b.n] || (O[a.n] ? rrCount(b.n) - rrCount(a.n) || rrTime(b.n) - rrTime(a.n) : 0));
  $("#wcount").textContent = `${plural(list.length, "wrestler")} · 👑 only in Rumbles before ${OLD} · 🎟️ also seen live · 🤝 met · † has died · tap a name for their page`;
  $("#wlist").innerHTML = list.slice(0, wn).map(tile).join("");
  $("#wmore").innerHTML = list.length > wn ? `<button class="more">Show more (${(list.length - wn).toLocaleString("en-GB")} left)</button>` : "";
  $("#wmore").onclick = e => { if (e.target.closest(".more")) { wn += 100; renderPeople(); } };
}

/* ---------- titles ---------- */
const end = r => r.to || LAST;
// the match a reign began in, for the names used that night
const wonIn = (t, r) => r.ev && EVID[r.ev].matches.find(m => m.belts.includes(t.id) && m.teams.some(x => r.segs[0].n.every(n => x.n.includes(n))));
const reignDays = r => days(r.from, end(r));
const backBtn = (tab, txt) => `<a class="backbtn" href="${BASE}#${tab}">← ${txt}</a>`;
// the three pages the titles are split into; build_watched.py writes a page for each (TITLE_GROUPS)
const TGROUPS = {
  "all-wwe": {name:"WWE Titles", back:"WWE titles", tab:"WWE", has:t => !t.guest && !t.co, about:"Every championship on Raw, SmackDown and the PLEs.", guests:"NXT and AAA titles."},
  "all-aew": {name:"AEW Titles", back:"AEW titles", tab:"AEW", has:t => t.co, about:"Every championship on Dynamite, Collision and Rampage.", guests:"Titles from ROH, New Japan, CMLL and others."},
  "all-visiting": {name:"Visiting Titles", back:"Visiting titles", tab:"Visiting", has:t => t.guest, about:"Titles from NXT, ROH, New Japan and elsewhere that have been defended on these shows."},
};
const groupUrl = g => `${BASE}titles/${g}/`, groupOf = t => Object.keys(TGROUPS).find(g => TGROUPS[g].has(t));
const groupSum = g => { const ts = D.titles.filter(TGROUPS[g].has), ids = new Set(ts.map(t => t.id)); return {ts, ch:D.changes.filter(c => c.m.belts.some(b => ids.has(b))).length}; };
function renderTitles(){
  $("#tlist").innerHTML = `<p class="sub">${D.changes.length} title changes watched. Pick a group to see its titles.</p><div class="tcards">${Object.entries(TGROUPS).map(([g, x]) => { const {ts, ch} = groupSum(g);
    return `<a class="tcard" href="${groupUrl(g)}"><div class="pt">${x.name}</div><div class="cur">${plural(ts.length, "title")}${x.tab === "Visiting" ? "" : ` · ${plural(ch, "title change")}`}</div><div class="sm">${x.about}</div></a>`; }).join("")}</div>`;
}
function renderTitleGroup(id){
  const card = t => {
    const cur = t.reigns[t.reigns.length-1], won = t.reigns.filter(r => r.champs.length);
    const line = t.guest ? `${plural(new Set(won.map(r => r.champs.join())).size, "champion")} seen` : t.trophy ? `${won.length} winners` : `${plural(won.length, "reign")} · ${plural(EV.reduce((a,e) => a + e.matches.filter(m => m.belts.includes(t.id)).length, 0), "match").replace("matchs","matches")} watched`;
    return `<a class="tcard" href="${BASE}titles/${t.id}/"><div class="pt">${esc(t.name)}</div><div class="cur">${cur.champs.length ? plain(cur.champs, wonIn(t, cur)) : "Vacant"}</div>
      <div class="sm">${t.guest ? "Last champion seen" : t.retired ? `Last champion, retired ${fd(t.retired)}` : t.trophy ? `Latest winner, ${cur.from.slice(0,4)}` : `Since ${fd(cur.from)}`} · ${line}</div></a>`;
  };
  const g = TGROUPS[id], {ts, ch} = groupSum(id), guests = D.titles.filter(t => t.guest && t.with === g.tab);
  $("#page").innerHTML = `${backBtn("titles", "All titles")}<h1 class="ttl">${g.name}</h1><p class="how" style="margin:0 0 14px">${g.about} ${plural(ts.length, "title")}${id === "all-visiting" ? "" : `, ${plural(ch, "title change")} watched`}. Tap one for its champions and full history.</p>
    <div class="pills">${Object.entries(TGROUPS).map(([k, x]) => `<a class="pill${k === id ? " on" : ""}" href="${groupUrl(k)}">${x.tab}</a>`).join("")}</div><div class="tcards">${ts.map(card).join("")}</div>
    ${guests.length ? `<h2>Visiting titles</h2><p class="how">${g.guests} See <a class="lk" href="${groupUrl("all-visiting")}">every visiting title</a>.</p><div class="tcards">${guests.map(card).join("")}</div>` : ""}`;
}
function holders(t, teams){
  const H = {};
  t.reigns.forEach((r, ri) => (r.segs || []).forEach((s, si) => {
    const d = days(s.from, r.segs[si+1] ? r.segs[si+1].from : end(r));
    (teams ? [s.n] : s.n.map(n => [n])).forEach(g => {
      const h = H[g.slice().sort().join("|")] ||= {n:g, by:{}, def:0, now:false};
      h.by[ri] = (h.by[ri] || 0) + d; h.def += s.def; if (!r.to && !r.segs[si+1]) h.now = true;
    });
  }));
  return Object.values(H).map(h => { const v = Object.values(h.by); return {...h, reigns:v.length, days:v.reduce((a,b) => a+b, 0), best:Math.max(...v)}; }).sort((a,b) => b.days - a.days || b.reigns - a.reigns);
}
let hteams = false;
function holderTable(t){
  return `<div style="overflow-x:auto"><table class="tbl"><thead><tr><th>${hteams ? "Team" : "Wrestler"}</th><th>Reigns</th><th>Days</th><th>Longest</th><th>Defences</th></tr></thead><tbody>${holders(t, hteams).map(h =>
    `<tr><td>${pnames(h.n)}${h.now ? ' <span class="tag new">NOW</span>' : ""}</td><td>${h.reigns}</td><td>${h.days.toLocaleString("en-GB")}</td><td>${h.best.toLocaleString("en-GB")}</td><td>${h.def}</td></tr>`).join("")}</tbody></table></div>`;
}
function renderTitle(id){
  const t = T[id], el = $("#page"); if (!t) { location.replace(BASE + "#titles"); return; }
  const cur = t.reigns[t.reigns.length-1], won = t.reigns.filter(r => r.champs.length), full = !t.guest && !t.trophy;
  const ms = EV.flatMap(e => e.matches.filter(m => m.belts.includes(id)).map(m => ({e, m})));
  const hs = holders(t, false), long = won.reduce((a,r) => reignDays(r) > reignDays(a) ? r : a, won[0]);
  const top = hs.reduce((a,h) => h.reigns > a.reigns ? h : a, hs[0]);
  const tops = hs.filter(h => h.reigns === top.reigns);
  const stat = (n, l, c) => `<div class="stat"><b style="color:${c || "var(--gold)"}">${n}</b><span>${l}</span></div>`;
  const entry = r => {
    const e = r.ev && EVID[r.ev], where = e ? evLink(e) : esc(r.where || "");
    if (!r.champs.length) return `<div class="tl vac"><div class="d">${fd(r.from)} · ${where}</div><div class="ch">Title vacated</div><div class="how">${esc(r.note)}${r.to ? ` Vacant for ${dayTxt(reignDays(r))}.` : ""}</div></div>`;
    const how = r.seenAs ? "Champion when first seen on these shows" : r.beat && r.beat.length ? `beat ${pnames(r.beat, wonIn(t, r))}` : "";
    const before = r.from < EV.find(x => isAEW(x) === !!t.co).date;
    return `<div class="tl${e ? "" : " off"}"><div class="d">${r.seenAs ? "Seen " : ""}${fd(r.from)} · ${where}</div><div class="ch">${pnames(r.segs[0].n, wonIn(t, r))}</div>${how ? `<div>${how}</div>` : ""}
      ${full ? `<div class="how">${r.to ? `Held for ${dayTxt(reignDays(r))}` : `Champion for ${dayTxt(reignDays(r))} so far`} · ${plural(r.def, "defence")} watched</div>` : ""}
      ${r.note ? `<div class="how">${esc(r.note)}</div>` : ""}${r.segs.slice(1).map(s => `<div class="how">${fd(s.from)}: ${esc(s.note)}</div>`).join("")}
      ${!e && (before || t.id !== "247") ? `<div class="how">${before ? `Already champion when ${t.co ? "Dynamite began in October 2019" : "these WWE shows start in October 2019"}.` : t.co ? "Didn't happen on Dynamite, Collision or Rampage." : "Didn't happen in a match on Raw, SmackDown or a PLE."}</div>` : ""}</div>`;
  };
  el.innerHTML = `<a class="backbtn" href="${groupUrl(groupOf(t))}">← ${TGROUPS[groupOf(t)].back}</a><h1 class="ttl">${esc(t.name)}</h1>
    ${t.about ? `<p class="how" style="margin:0 0 14px">${esc(t.about)}</p>` : ""}
    <div class="card" style="margin-bottom:12px"><h3 style="margin:0 0 4px">${t.guest ? "Last champion seen" : t.retired ? "Last champion" : t.trophy ? "Latest winner" : "Champion now"}</h3><div style="font-size:1.35rem;font-weight:700">${cur.champs.length ? pnames(cur.champs, wonIn(t, cur)) : "Vacant"}</div>
      ${t.guest ? "" : `<div class="how">${t.retired ? `${fd(cur.from)} to ${fd(t.retired)}, when the title was retired` : `Since ${fd(cur.from)}`}${full && cur.champs.length ? ` · ${dayTxt(reignDays(cur))} · ${plural(cur.def, "defence")} watched` : ""}</div>`}${cur.champs.length ? "" : `<div class="how">${esc(cur.note)}</div>`}</div>
    ${full ? `<div class="stats small">${stat(won.length, "reigns")}${stat(hs.length, "different champions", "var(--c5)")}${stat(ms.length, "title matches watched", "#5bb8ff")}${stat(reignDays(long).toLocaleString("en-GB"), `days, longest reign: ${plain(long.champs)}`)}${top.reigns > 1 ? stat(top.reigns, `most reigns: ${tops.length > 3 ? `${tops.length} wrestlers` : esc(and(tops.map(h => h.n[0])))}`, "var(--c)") : ""}</div>
    <h2>Champions</h2>${t.tag ? `<div class="pills" id="hpills"><button class="pill${hteams ? "" : " on"}" data-h="">Wrestlers</button><button class="pill${hteams ? " on" : ""}" data-h="1">Teams</button></div>` : ""}<div class="card" id="htable">${holderTable(t)}</div>
    <p class="how">Days run to ${fd(t.retired || LAST)} and count each reign in full${t.co ? "" : ", including any time before October 2019"}. Defences are the ones on shows watched.</p>` : ""}
    <h2>${t.trophy ? "Winners" : t.guest ? "Champions seen" : "Timeline"}</h2><div class="card">${t.reigns.slice().reverse().map(entry).join("")}</div>
    <h2>Every title match watched</h2><div class="card" id="tms"></div>`;
  const hp = $("#hpills"); if (hp) hp.onclick = e => { const b = e.target.closest(".pill"); if (!b) return; hteams = !!b.dataset.h; hp.querySelectorAll(".pill").forEach(x => x.classList.toggle("on", x === b)); $("#htable").innerHTML = holderTable(t); };
  pager($("#tms"), ms.reverse(), 20, ({e, m}) => matchCard(m, `${evLink(e)} · ${fd(e.date)}`));
}
function pager(el, list, n, row){
  let k = n; const draw = () => { el.innerHTML = list.slice(0, k).map(row).join("") + (list.length > k ? `<button class="more">Show more (${list.length - k} left)</button>` : ""); const b = el.querySelector(".more"); if (b) b.onclick = () => { k += 60; draw(); }; };
  draw();
}

/* ---------- wrestler page ---------- */
const memorial = g => g ? `<div class="card memorial"><b>† Died ${longDate(g.date)}, aged ${g.age}</b><div class="how">${g.note ? `${esc(g.note)} ` : ""}<a class="lk" href="${esc(g.src)}" rel="noopener">Source</a></div></div>` : "";
// links to the shows on Live Events, which opens the one after the #
const liveLinks = ids => ids.map(i => `<a class="lk" href="/wrestling/#${i}">${esc(D.liveShows[i].name)}</a>, ${fd(D.liveShows[i].date)}`).join("<br>");
const seenMet = n => `${LIVE.has(n) ? `<div class="how livel"><b>🎟️ Seen live</b><br>${liveLinks(LIVE.get(n))}</div>` : ""}${MET.has(n) ? `<div class="how livel"><b>🤝 Met in person</b><br>${liveLinks(MET.get(n))}</div>` : ""}`;
// "2019", or "2019 men's" for someone who has been in both the men's and women's Rumbles
const rrYear = (r, n) => r.date.slice(0,4) + (new Set(RUM[n].map(o => o.r.who)).size > 1 ? ` ${r.who}'s` : "");
function rumbleTable(n){
  const rows = RUM[n].slice().reverse().map(({r, x}) => ({r, x, as: r.ev ? used(n, rrMatch(r)) : x.n})).map(({r, x, as}) => `<tr><td><a class="lk" href="${BASE}rumbles/${rrSlug(r)}/">${rrYear(r, n)}</a>${as !== n ? `<div class="sm">as ${esc(as)}</div>` : ""}</td><td>${x.no}</td><td>${x.out === "X" ? "–" : mmss(x.t)}</td><td>${x.el}</td><td>${rrFinish(x)}</td></tr>`);
  return `<h2>Royal Rumbles</h2><div class="card" style="overflow-x:auto"><table class="tbl"><thead><tr><th>Rumble</th><th>Entered</th><th>Lasted</th><th>Threw out</th><th>Finish</th></tr></thead><tbody>${rows.join("")}</tbody></table></div>${P[n] && RUM[n].some(o => !o.r.ev) ? `<p class="how">Rumbles before ${OLD} are listed here but aren't counted in the matches, wins or losses on this page.</p>` : ""}`;
}
// Someone only in Rumbles before the watched shows: their page is worked out from the Rumbles alone
function renderEntrant(n, el){
  const p = O[n], all = RUM[n], a = all.filter(o => o.x.out !== "X"), c = rrCount(n), wins = a.filter(o => o.x.out === "W"), out = {}, by = {}, met = {};
  const add = (o, r, name) => { const id = rrWho(r, name); if (id !== n) (o[id] ||= new Set()).add(r); };
  const threw = ({r, x}) => r.rows.filter(y => y.n !== x.n && y.by.includes(x.n)).map(y => y.n);
  a.forEach(o => { threw(o).forEach(q => add(out, o.r, q)); o.x.by.filter(b => b[0] !== "=" && b !== o.x.n).forEach(b => add(by, o.r, b)); o.r.rows.filter(y => y.out !== "X").forEach(y => add(met, o.r, y.n)); });
  const place = ({r, x}) => x.out === "W" ? 1 : r.rows.filter(y => y.out !== "X").length - x.out + 1, best = Math.min(...a.map(place));
  const stat = (v, l, col) => `<div class="stat"><b${col ? ` style="color:${col}"` : ""}>${v}</b><span>${l}</span></div>`;
  const list = (title, o, min = 1) => { const l = Object.entries(o).map(([q, s]) => [q, [...s]]).filter(([, s]) => s.length >= min).sort((x, y) => y[1].length - x[1].length || x[0].localeCompare(y[0])), row = ([q, s]) => `<div class="row"><div><span class="nm2">${pn(q)}</span><br><span class="sm">${s.map(r => `<a class="lk" href="${BASE}rumbles/${rrSlug(r)}/">${r.date.slice(0,4)}</a>`).join(", ")}</span></div><b>${s.length}</b></div>`;
    return l.length ? `<div class="card"><h3 style="margin-top:0">${title}</h3>${l.slice(0, 8).map(row).join("")}${l.length > 8 ? `<details><summary class="how" style="cursor:pointer;padding:10px 0">Show ${l.length - 8} more</summary>${l.slice(8).map(row).join("")}</details>` : ""}</div>` : ""; };
  const names = (r, l) => and(l.map(q => rrPn(r, q)));
  const how = o => { const {r, x} = o, t = threw(o), b = x.by;
    if (x.out === "X") return `Drew number ${x.no} but didn't compete${b.length ? `: ${esc(b[0].replace(/^=/, ""))}` : ""}.`;
    const end = x.out === "W" ? (rrWins(r).length > 1 ? `Shared the win with ${names(r, rrWins(r).filter(y => y !== x).map(y => y.n))}.` : `Won, with ${rrPn(r, rrLast(r).n)} last out.`)
      : `${nth(x.out)} out${!b.length ? "" : b[0][0] === "=" ? `: ${esc(b[0].slice(1))}` : b[0] === x.n ? ", by their own doing" : `, thrown out by ${b.length > 5 ? `${b.length} wrestlers together` : names(r, b)}`}.`;
    return `Entered at number ${x.no} and lasted ${mmss(x.t)}. ${t.length ? `Threw out ${names(r, t)}. ` : ""}${end}`; };
  const g = DIED[n], also = aka(p).map(k => `${k} (${[...new Set(p.names[k].map(d => d.slice(0,4)))].join(", ")})`);
  el.innerHTML = `${backBtn("wrestlers", "All wrestlers")}<div class="hero"><span class="av">${initials(n)}</span><div><h1>${esc(n)}${dag(n)}</h1>
      <div class="how">👑 ${rrSpan(n)}</div>
      ${also.length ? `<div class="how">Also entered as ${esc(and(also))}.</div>` : ""}${g && g.aka ? `<div class="how">Also known as ${esc(g.aka)}.</div>` : ""}${seenMet(n)}</div></div>
    ${memorial(g)}
    ${a.length ? `<div class="stats small">${stat(c, c === 1 ? "Royal Rumble" : "Royal Rumbles", "var(--gold)")}${stat(wins.length, wins.length === 1 ? "win" : "wins", "var(--c5)")}${stat(a.reduce((t, o) => t + o.x.el, 0), "eliminations", "var(--c)")}${stat(best === 1 ? "Won" : nth(best), "best finish", "#5bb8ff")}${stat(mmss(rrTime(n)), "total time")}${a.length > 1 ? stat(mmss(Math.max(...a.map(o => o.x.t))), "longest in one Rumble") : ""}</div>` : ""}
    ${rumbleTable(n)}
    <div class="two">${list("Threw out", out)}${list("Thrown out by", by)}${list("Most Rumbles together", met, 2)}</div>
    <h2>Rumble by Rumble</h2><div class="card">${all.slice().reverse().map(o => `<div class="ap"><div>${o.x.out === "W" ? '<span class="res W">WON</span> ' : ""}<a class="lk" href="${BASE}rumbles/${rrSlug(o.r)}/"><b>${rrName(o.r)} ${o.r.date.slice(0,4)}</b></a>${o.x.n !== n ? ` <span class="how">as</span> ${esc(o.x.n)}` : ""}</div><div>${how(o)}</div><small>${esc(o.r.venue)}, ${esc(o.r.city)} · ${fd(o.r.date)}</small></div>`).join("")}</div>
    <p class="how">From the Royal Rumbles before ${OLD}, which don't count towards matches watched. Shared eliminations count for everyone involved.</p>`;
}
function renderWrestler(s){
  const n = Object.keys(D.people).find(k => D.people[k] === s), p = P[n], el = $("#page"); if (O[n]) return renderEntrant(n, el); if (!p) { location.replace(BASE + "#wrestlers"); return; }
  const opp = {}, mate = {}, years = {}, wins = {};
  let run = 0, best = 0, mains = 0;
  const rec = f => { const r = {W:0, L:0, D:0}; p.a.filter(f).forEach(x => r[x.res]++); return r; };
  p.a.forEach(x => {
    run = x.res === "W" ? run + 1 : 0; best = Math.max(best, run); if (x.m.main) mains++;
    const y = years[x.e.date.slice(0,4)] ||= {W:0, L:0, D:0}; y[x.res]++;
    if (x.res === "W" && x.m.fin) tally(wins, x.m.fin.replace(/^Last eliminated.*/, "Last elimination"));
    if (isElim(x.m)) return;  // a battle royal isn't really facing everyone in it
    const single = x.m.teams.length === 2 && x.m.teams.every(t => t.n.length === 1);
    x.m.teams.forEach(t => t.n.forEach(q => {
      if (q === n || !P[q]) return;
      const o = (t === x.t ? mate : opp), r = o[q] ||= {n:q, c:0, w:0, l:0, one:0};
      r.c++; if (t === x.t) { if (x.res === "W") r.w++; if (x.res === "L") r.l++; } else { if (x.res === "W" && !t.w) r.w++; if (x.res === "L" && t.w) r.l++; if (single) r.one++; }
    }));
  });
  const rank = o => Object.values(o).sort((a,b) => b.c - a.c || b.one - a.one || a.n.localeCompare(b.n));
  const opps = rank(opp), mates = rank(mate), ple = rec(x => x.e.show === "WWE PLE"), tm = rec(x => x.m.belts.length);
  const held = D.titles.filter(t => !t.guest).map(t => ({t, h:holders(t, false).find(h => h.n[0] === n)})).filter(x => x.h);
  const stat = (v, l, c) => `<div class="stat"><b${c ? ` style="color:${c}"` : ""}>${v}</b><span>${l}</span></div>`;
  const first = p.a[0].e, last = p.a[p.a.length-1].e, maxY = Math.max(...Object.values(years).map(y => y.W + y.L + y.D));
  const rows = (list, type) => `<div class="rl">${list.slice(0, 8).map(o => `<div class="row"><div><span class="nm2">${pn(o.n)}</span><br><span class="sm">${type === "opp" ? `Won ${o.w}, lost ${o.l}${o.one ? ` · ${o.one} one-on-one` : ""}` : `Won ${o.w}, lost ${o.l} together`}</span></div><button class="cntbtn" data-f="${type}" data-n="${esc(o.n)}" aria-label="Show ${o.c} matches ${type === "opp" ? "against" : "with"} ${esc(o.n)}">${o.c}</button></div>`).join("")}</div>`;
  const known = Object.values(wins).reduce((a,b) => a+b, 0);
  el.innerHTML = `${backBtn("wrestlers", "All wrestlers")}<div class="hero"><span class="av">${initials(n)}</span><div><h1>${esc(n)}${dag(n)}</h1>
      <div class="how">${Object.entries(p.shows).map(([k,c]) => `${k === "WWE PLE" ? "PLEs" : k} ${c}`).join(" · ")}</div>
      ${aka(p).length ? `<div class="how">Also wrestled as ${esc(and(aka(p).map(k => { const d = p.names[k], o = oldNames(n)[k]; return `${k} (${[d && `${plural(d.length, "match").replace("matchs", "matches")}, ${span(d)}`, o && `${o.length > 1 ? "Royal Rumbles" : "Royal Rumble"} ${span(o)}`].filter(Boolean).join("; ")})`; })))}. Each match shows the name used that night.</div>` : ""}
      ${seenMet(n)}</div></div>
    ${memorial(DIED[n])}
    <div class="stats small">${stat(p.a.length, "matches watched", "var(--gold)")}${stat(p.w, "wins", "var(--c5)")}${stat(p.l, "losses", "#ff6b79")}${p.d ? stat(p.d, "no contests or draws") : ""}${stat(pctOf(p.w, p.l), "win rate", "var(--c)")}${stat(best, "longest winning run")}${stat(mains, "main events", "#5bb8ff")}
      ${ple.W + ple.L + ple.D ? stat(`${ple.W}–${ple.L}`, "won–lost at PLEs", "var(--gold)") : ""}${tm.W + tm.L + tm.D ? stat(`${tm.W}–${tm.L}`, "won–lost in title matches", "var(--gold)") : ""}</div>
    ${held.length ? `<h2>Titles held</h2><div class="tcards">${held.map(({t, h}) => `<a class="tcard" href="${BASE}titles/${t.id}/"><div class="pt">${esc(t.name)}</div><div class="cur">${t.trophy ? plural(h.reigns, "win") : `${plural(h.reigns, "reign")}${h.now ? ' <span class="tag new">CHAMPION NOW</span>' : ""}`}</div>${t.trophy ? "" : `<div class="sm">${dayTxt(h.days)} in total · ${plural(h.def, "defence")} watched</div>`}</a>`).join("")}</div>` : ""}
    ${RUM[n] ? rumbleTable(n) : ""}
    <div class="two">${opps.length ? `<div class="card"><h3 style="margin-top:0">Most faced</h3>${rows(opps, "opp")}</div>` : ""}${mates.length ? `<div class="card"><h3 style="margin-top:0">Most teamed with</h3>${rows(mates, "mate")}</div>` : ""}
      <div class="card"><h3 style="margin-top:0">By year</h3>${Object.entries(years).map(([y,r]) => progBar(y, `${r.W}W ${r.L}L${r.D ? ` ${r.D}NC` : ""}`, (r.W+r.L+r.D)/maxY*100, "var(--c)")).join("")}<div class="how">First watched ${fd(first.date)}, last ${fd(last.date)}.</div></div>
      ${known ? `<div class="card"><h3 style="margin-top:0">How they won</h3>${Object.entries(wins).sort((a,b) => b[1]-a[1]).map(([k,c]) => progBar(k, c, c/known*100, "var(--c5)")).join("")}<div class="how">Known for ${known} of ${plural(p.w, "win")}.</div></div>` : ""}</div>
    <h2 id="wm">Matches</h2><div class="pills" id="mf"></div><p class="count" id="mc"></p><div class="card" id="ml"></div>`;
  let f = "all", who = null;
  const F = {all:["All", () => true], one:["Singles", x => x.m.teams.length > 1 && x.m.teams.every(t => t.n.length === 1) && !isElim(x.m)], tag:["Tag", x => x.t.n.length > 1], ple:["PLEs", x => x.e.show === "WWE PLE"], belt:["🏆 Title matches", x => x.m.belts.length]};
  const draw = () => {
    const list = p.a.filter(F[f][1]).filter(x => !who || (!isElim(x.m) && (who.f === "mate" ? x.t.n.includes(who.n) : x.m.teams.some(t => t !== x.t && t.n.includes(who.n))))).reverse();
    $("#mf").innerHTML = (who ? `<button class="pill on chip" data-clear="1">${who.f === "mate" ? "With" : "Against"} ${esc(who.n)} ✕</button>` : "") + Object.entries(F).filter(([k,v]) => k === "all" || p.a.some(v[1])).map(([k,v]) => `<button class="pill${k === f ? " on" : ""}" data-k="${k}">${v[0]}</button>`).join("");
    $("#mc").textContent = plural(list.length, "match").replace("matchs", "matches");
    pager($("#ml"), list, 30, x => {
      const mates = x.t.n.filter(q => q !== n), others = x.m.teams.filter(t => t !== x.t), names = x.m.belts.map(b => T[b].name), type = typeTxt(x.m);
      const rr = x.m.rr != null && D.rumbles[x.m.rr].rows.find(r => r.n === n);
      const vs = rr ? `${others.length} others` : isElim(x.m) && others.length > 3 ? `${others.length} others` : others.map(t => pnames(t.n, x.m)).join(", ") || "—";
      return `<div class="ap">${type ? `<div class="st">${esc(type)}</div>` : ""}<div><span class="res ${x.res}">${x.res === "W" ? "WON" : x.res === "L" ? "LOST" : "NC"}</span> ${used(n, x.m) !== n ? `<span class="how">as</span> ${esc(used(n, x.m))} ` : ""}${mates.length ? `<span class="how">with</span> ${pnames(mates, x.m)} ` : ""}<span class="how">vs</span> ${vs}${x.m.fin ? `<span class="fin">${esc(x.m.fin)}</span>` : ""}</div>
        ${names.length ? `<div>${names.map((b, i) => `<a class="tag" style="margin-left:0;text-decoration:none" href="${BASE}titles/${x.m.belts[i]}/">🏆 ${esc(b)}</a>`).join(" ")}${{new:x.res === "W" ? '<span class="tag new">WON THE TITLE</span>' : "", ret:x.t.c ? '<span class="tag">RETAINED</span>' : "", retdq:x.t.c ? '<span class="tag">RETAINED</span>' : ""}[x.m.out] || ""}</div>` : ""}${rr ? `<div class="how">Entered at number ${rr.no}, lasted ${mmss(rr.t)}, ${plural(rr.el, "elimination")}${rr.out === "W" ? "" : `. ${nth(rr.out)} out, ${rr.by[0] === n ? "eliminated by their own choice" : `thrown out by ${rr.by.length > 5 ? rr.by.length + " wrestlers together" : pnames(rr.by, x.m)}`}`}. <a class="lk" href="${BASE}rumbles/${rrSlug(D.rumbles[x.m.rr])}/">Full Rumble</a></div>` : ""}<small>${evLink(x.e)} · ${fd(x.e.date)}</small></div>`; });
  };
  $("#mf").onclick = e => { const b = e.target.closest(".pill"); if (!b) return; if (b.dataset.clear) who = null; else f = b.dataset.k; draw(); };
  el.querySelectorAll(".cntbtn").forEach(b => b.onclick = () => { who = {f:b.dataset.f, n:b.dataset.n}; f = "all"; draw(); $("#wm").scrollIntoView({behavior:"smooth"}); });
  draw();
}

/* ---------- in memoriam ---------- */
// People on these shows, seen live, or in a Royal Rumble before the watched shows (those have a page but don't count towards matches).
const longDate = d => `${+d.slice(8,10)} ${MONL[+d.slice(5,7)-1]} ${d.slice(0,4)}`;
function renderMemoriam(){
  const newest = (a,b) => b.date.localeCompare(a.date);
  const card = (n, name, g, sub, last) => `<div class="card mem"><div class="hero"><span class="av">${initials(n)}</span><div><h3>${name}</h3><div class="when">Died ${longDate(g.date)}, <span style="white-space:nowrap">aged ${g.age}</span></div></div></div>
    ${sub ? `<div class="how">${sub}</div>` : ""}<div>${g.note ? `${esc(g.note)} ` : ""}<a class="lk how" href="${esc(g.src)}" rel="noopener">Source</a></div><div class="last">${last}</div></div>`;
  const watched = Object.keys(DIED).filter(n => P[n]).map(n => ({n, ...DIED[n]})).sort(newest).map(g => {
    const p = P[g.n], x = p.a[p.a.length-1], m = x.m, mates = x.t.n.filter(q => q !== g.n), others = m.teams.filter(t => t !== x.t);
    const vs = isElim(m) && others.length > 3 ? `${others.length} others` : others.map(t => pnames(t.n, m)).join(", ");
    return card(g.n, `<a class="lk" href="${toPerson(g.n)}">${esc(g.n)}</a>${LIVE.has(g.n) ? " 🎟️" : ""}${MET.has(g.n) ? " 🤝" : ""}`, g,
      [aka(p).length ? `Also ${esc(aka(p).join(", "))}` : "", `${plural(p.a.length, "match").replace("matchs", "matches")} watched, ${plural(p.w, "win")}`].filter(Boolean).join(" · "),
      `<h3 style="margin:0 0 4px">Last match watched</h3><span class="res ${x.res}">${x.res === "W" ? "WON" : x.res === "L" ? "LOST" : "NC"}</span> ${mates.length ? `<span class="how">with</span> ${pnames(mates, m)} ` : ""}<span class="how">vs</span> ${vs}<br><small>${evLink(x.e)} · ${fd(x.e.date)}</small>`);
  });
  // every Rumble someone was in before the watched shows, by the name they go by here
  const past = {}; D.past.forEach(r => r.rows.forEach(x => { if (x.out !== "X") (past[rrWho(r, x.n)] ||= []).push({r, x}); }));
  const rumbled = n => { const a = past[n], won = a.filter(o => o.x.out === "W").map(o => o.r.date.slice(0,4)), best = Math.max(...a.map(o => o.x.t));
    return `<h3 style="margin:0 0 4px">👑 ${plural(a.length, "Royal Rumble")}</h3>${a.map(o => `<a class="lk" href="${BASE}rumbles/${rrSlug(o.r)}/">${o.r.date.slice(0,4)}</a>`).join(", ")}<br><small>${won.length ? `Won in ${and(won)} · ` : ""}${a.length > 1 ? "Longest" : "Lasted"} ${mmss(best)}</small>`; };
  const seenIds = (D.seenLive || []).map(g => g.id);
  const old = Object.keys(DIED).filter(n => !P[n] && past[n] && !seenIds.includes(n)).map(n => ({n, ...DIED[n]})).sort(newest).map(g => {
    const also = [...new Set([...(g.aka ? [g.aka] : []), ...past[g.n].map(o => o.x.n).filter(n => n !== g.n)])];
    return card(g.n, `<a class="lk" href="${toPerson(g.n)}">${esc(g.n)}</a>`, g, also.length ? `Also ${esc(also.join(", "))}` : "", rumbled(g.n)); });
  const live = (D.seenLive || []).slice().sort(newest).map(g => card(g.n, g.id ? `<a class="lk" href="${toPerson(g.id)}">${esc(g.n)}</a>` : esc(g.n), g, g.aka ? `Also ${esc(g.aka)}` : "",
    `<h3 style="margin:0 0 4px">🎟️ Seen live</h3>${g.seen.map(([d, t]) => { const i = Object.keys(D.liveShows).find(k => D.liveShows[k].date === d); return i ? `<div><a class="lk" href="/wrestling/#${i}">${esc(t)}</a><br><small>${fd(d)}</small></div>` : `<div>${esc(t)}<br><small>${fd(d)}</small></div>`; }).join("")}${past[g.id] ? `<div style="margin-top:10px">${rumbled(g.id)}</div>` : ""}`));
  $("#t-memoriam").innerHTML = `<h2 style="margin-top:14px">In Memoriam</h2><p class="sub">Remembering the wrestlers I've watched who are no longer with us.</p>
    <h2>From the shows</h2><div class="mems">${watched.join("")}</div>
    ${live.length ? `<h2>Seen live</h2><p class="how">From my <a class="lk" href="/wrestling/">Live Events</a>.</p><div class="mems">${live.join("")}</div>` : ""}
    ${old.length ? `<h2>Royal Rumble entrants</h2><p class="how">${old.length} more from the <a class="lk" href="${BASE}#rumbles">Royal Rumbles</a> of ${D.past[0].date.slice(0,4)} to ${D.past[D.past.length-1].date.slice(0,4)}.</p><div class="mems">${old.join("")}</div>` : ""}`;
}

/* ---------- one show ---------- */
function renderShow(id){
  const e = EVID[id], ple = e && e.show === "WWE PLE"; if (!e) { location.replace(BASE + "#shows"); return; }
  const belts = e.matches.filter(m => m.belts.length).length;
  $("#page").innerHTML = `${ple ? backBtn("ples", "All PLEs") : backBtn("shows", "All episodes")}<h1 class="ttl">${esc(e.label)}</h1>
    <p class="how" style="margin:0 0 14px">${ple ? "" : `${esc(e.show)} · `}${fd(e.date)}${e.city ? " · " + esc(e.city) : ""} · ${plural(e.matches.length, "match").replace("matchs", "matches")}${belts ? ` · 🏆 ${belts}` : ""}${ringTime(e)}${ple ? ` · <a class="lk" href="${toEvent(e.group)}">Every ${esc(e.group)}</a>` : ""}</p>${showCard(e)}`;
}

/* ---------- starting a page, tabs and the back button ---------- */
// Going back or refreshing returns to the same place, with the main page's searches and filters as they were
const KEEP = "watched:" + location.pathname, nav = performance.getEntriesByType("navigation")[0];
const kept = (() => { try { return nav && nav.type !== "navigate" && JSON.parse(sessionStorage.getItem(KEEP)) || {}; } catch { return {}; } })();
const scrolls = kept.scrolls || {}; let here = null, clicked = false;
history.scrollRestoration = "manual";
const FIELDS = ["q", "wq", "wc", "ws"];
addEventListener("pagehide", () => {
  if (here === null) return;
  const s = {scrolls}; if (!PAGE) Object.assign(s, {sf, yf, shown, wn, pgroup, pyf, rwho, rsort, rdec, fields:FIELDS.map(f => $("#" + f).value)});
  try { sessionStorage.setItem(KEEP, JSON.stringify(s)); } catch {}
});
addEventListener("scroll", () => { if (here !== null) scrolls[here] = scrollY; }, {passive:true});
const PAGES = {wrestler:["wrestlers", renderWrestler], title:["titles", renderTitle], titles:["titles", renderTitleGroup], show:["shows", renderShow], rumble:["rumbles", renderRumble], event:["events", renderEvent]};
function startPage(){
  PAGES[PAGE][1](document.body.dataset.id);
  grow($("#page")); tabInView();
  scrollTo(0, scrolls.page || 0); here = "page";
}
function startHub(){
  if (kept.fields) { ({sf, yf, shown, wn = 60, pgroup, pyf, rwho, rsort, rdec} = kept); FIELDS.forEach((f, i) => $("#" + f).value = kept.fields[i]); }
  renderOverview(); setupShows(); renderPLEs(); renderRumbles(); renderPeople(); renderTitles(); renderMemoriam();
  $("#pgf").onclick = e => { const b = e.target.closest(".pill"); if (b) { pgroup = b.dataset.g; pyf = "All"; renderPLEs(); } };
  $("#pyf").onclick = e => { const b = e.target.closest(".pill"); if (b) { pyf = b.dataset.y; renderPLEs(); } };
  $("#wq").oninput = $("#ws").onchange = $("#wc").onchange = () => { wn = 60; renderPeople(); };
  document.addEventListener("click", e => { const a = e.target.closest("a[href]"); if (a && a.hash && a.pathname === location.pathname) clicked = a.hash !== location.hash; });
  addEventListener("hashchange", route);
  route();
}
function route(){
  const h = decodeURIComponent(location.hash.slice(1)) || "overview", first = here === null;
  // addresses from when these pages opened inside this one, such as #wrestler-cody-rhodes
  const [, page, id] = h.match(/^(wrestler|title|show|rumble|event)-(.+)$/) || [];
  if (page) { location.replace(`${BASE}${PAGES[page][0]}/${encodeURIComponent(id)}/`); return; }
  if (h === here) return;
  here = h; showTab(h);
  // a tapped tab starts at the top of the list; going back returns to where you were
  if (first) scrollTo(0, scrolls[h] || 0);
  else scrollTo(0, clicked ? Math.min(scrollY, $("#cover").offsetTop + $("#cover").offsetHeight) : scrolls[h] || 0);
  clicked = false;
}
const tabInView = () => { const on = $("nav.tabs a.on"); if (on) $("#tabs").scrollLeft = on.offsetLeft - 60; };
function showTab(sec){
  if (!document.getElementById("t-" + sec)) sec = "overview";
  document.querySelectorAll("nav.tabs a").forEach(a => a.classList.toggle("on", a.dataset.t === sec));
  tabInView();
  document.querySelectorAll("section").forEach(s => s.classList.toggle("on", s.id === "t-" + sec));
  const el = document.getElementById("t-" + sec); el.querySelectorAll(".bar i").forEach(b => b.style.width = 0); grow(el);
}
