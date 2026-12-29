// Sumi charts: the deck list chart (heatmap or momentum) and the All stats page. Numbers come from ridge.py.
(() => {
// Bento's words in the language picked (window.bentoWords, from helper/i18n.py); the English is the key and the fallback
const bt = (s, v) => { s = (globalThis.bentoWords || {})[s] || s; return v ? s.replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m) : s; };
// dates in Anki's language, read each time: the page sets bentoLang and bentoLocale after this file loads.
// English keeps Bento's own NZ style; any other language is its own locale (Intl), with a safe fallback
const JA = () => globalThis.bentoLang === "ja", EN = () => (globalThis.bentoLang || "en") === "en";
const loc = () => { if (EN()) return "en-NZ"; try { return Intl.getCanonicalLocales(globalThis.bentoLocale || globalThis.bentoLang)[0]; } catch (e) { return "en-NZ"; } };
const NS = "http://www.w3.org/2000/svg", W = 680;
const RANGE = { 90: "3 months", 182: "6 months", 365: "1 year" };  // the ranges there are (names: rangeNav)
const el = (p, tag, a) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
const num = v => v.toLocaleString(loc());
// one: bt('{n} card'), many: bt('{n} cards'); {n} gets the number
const pl = (v, one, many) => (v === 1 ? one : many).replace("{n}", num(v));
// one formatter each: toLocaleDateString builds a new one per call, ~0.25 ms × every heatmap cell on each deck list open
const dtf = o => { let f, l; return d => { if (l !== loc()) f = new Intl.DateTimeFormat(l = loc(), o); return f.format(d); }; };
const fmt = dtf({ weekday: "short", day: "numeric", month: "short" });
const mon = dtf({ month: "short" });
const monthName = dtf({ month: "long", year: "numeric" });
const dmf = dtf({ day: "numeric", month: "short" }), myf = dtf({ month: "short", year: "numeric" }), dmyf = dtf({ day: "numeric", month: "short", year: "numeric" });
const dm = d => EN() ? d.getDate() + " " + mon(d) : dmf(d);  // 3 Mar, 3月3日, 3 mar
const my = d => EN() ? mon(d) + " " + d.getFullYear() : myf(d);   // Mar 2026, 2026年3月, mar 2026
const nice = v => { v = Math.max(1, v); const p = 10 ** Math.floor(Math.log10(v)); return [1, 2, 2.5, 5, 10].map(m => m * p).find(m => m >= v); };
const mean = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0;
const sum = (a, k) => a.reduce((s, x) => s + (x[k] || 0), 0);
const pct = (part, all) => all ? Math.round(100 * part / all) : 0;
const esc = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
const time = s => s < 3600 ? bt("{n} min", { n: Math.round(s / 60) }) : bt("{n} h", { n: num(+(s / 3600).toFixed(s < 36000 ? 1 : 0)) });
// the picked range, view, sections and fold, kept between visits and between Anki starts: in Bento's config (bento:pref),
// handed back in window.bentoGear.prefs. Anki's pages keep no localStorage past a restart (an off-the-record profile)
const store = {
  get(k, d) { const p = (window.bentoGear && window.bentoGear.prefs) || {}; return p[k] ?? d; },
  set(k, v) {
    const g = window.bentoGear = window.bentoGear || {};
    g.prefs = g.prefs || {};
    if (JSON.stringify(g.prefs[k]) === JSON.stringify(v)) return;  // a redraw that changes nothing writes nothing
    g.prefs[k] = JSON.parse(JSON.stringify(v));  // a copy: a caller that changes its object later (secs) must still differ
    try { pycmd("bento:pref:" + JSON.stringify({ [k]: v })); } catch (e) { }
  },
};
const ALL = 9999;  // All time: the deck list chart only (All stats sums by these fixed windows)
// tight labels, the same on the deck list and All stats; the full name stays for screen readers
const rangeNav = all => { const name = { 90: bt("3 months"), 182: bt("6 months"), 365: bt("1 year"), [ALL]: bt("All time") },
  short = { 90: bt("3M"), 182: bt("6M"), 365: bt("1Y"), [ALL]: bt("All") };
  return `<nav class="range" aria-label="${bt("How far back")}">${Object.keys(all ? { ...RANGE, [ALL]: 1 } : RANGE)
  .map(v => `<button class="btn" data-r="${v}" aria-label="${name[v]}" title="${name[v]}">${short[v]}</button>`).join("")}</nav>`; };

// ridge.py's history -> days (oldest first, the last one is today) and the days ahead with cards due
function unpack(h) {
  const end = new Date(h.end + "T12:00"), n = h.days.length;
  const at = k => { const d = new Date(end); d.setDate(d.getDate() + k); return d; };
  return {
    // ext: how many of the day's reviews were imported (user_files/history_*.json). They have no answers or times,
    // so % right and minutes come from the rest
    days: h.days.map(([r, fresh, secs, again, ext = 0], i) => ({ d: at(i - n + 1), r, fresh, secs, again, ext, today: i === n - 1 })),
    due: h.due.map((r, k) => ({ d: at(k + 1), r, due: true })),
  };
}

// what the readout says for one day
function dayText(x) {
  const head = `<b>${dayHead(x)}</b>`, own = x.r - (x.ext || 0), revs = pl(x.r, bt("{n} review"), bt("{n} reviews"));
  if (x.due) return head + `<span>${pl(x.r, bt("{n} card due"), bt("{n} cards due"))}</span>`;
  if (!x.r) return head + `<span>${bt("No reviews")}</span>`;
  if (!own) return head + `<span>${revs}</span>`;
  const m = x.secs < 60 ? bt("under a minute") : bt("{n} min", { n: Math.round(x.secs / 60) });
  return head + `<span>${revs} · ${pl(x.fresh, bt("{n} new card"), bt("{n} new cards"))}</span>
    <span>${m} · ${bt("{n}% right", { n: pct(own - x.again, own) })}</span>`;
}

// the deck list's click card: a heading with a small tag, a few figures, and a thin bar for % right
function card(head, tag, rows, right, off) {
  return `<div class="ch"><b>${head}</b>${tag ? `<em${off ? ' class="off"' : ""}>${tag}</em>` : ""}</div>`
    + `<dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>`
    + (right == null ? "" : `<div class="acc"><i style="width:${right}%"></i></div><div class="accl"><span>${bt("Right")}</span><span>${right}%</span></div>`);
}
const dayHead = x => x.today ? bt("{date} (today)", { date: fmt(x.d) }) : fmt(x.d);
const dayRows = x => x.due ? [[bt("Due"), num(x.r)]] : !x.r ? [[bt("No reviews"), ""]] : x.ext === x.r ? [[bt("Reviews"), num(x.r)]]
  : [[bt("Reviews"), num(x.r)], [bt("New cards"), num(x.fresh)], [bt("Time"), dur(x.secs)]];
const dayRight = x => { const own = x.r - (x.ext || 0); return x.due || !own ? null : pct(own - x.again, own); };

// slide a readout so it sits over px (in the box's own pixels), kept inside the box
function place(tip, box, px) {
  tip.style.left = Math.min(Math.max(px - tip.offsetWidth / 2, 0), box.clientWidth - tip.offsetWidth) + "px";
}
const boxes = new Set();  // each chart box sets box.reshow; re-place the readouts when the window changes size
addEventListener("resize", () => boxes.forEach(b => b.reshow && b.reshow()));
// a press anywhere outside a chart closes its pinned card. Pointerdown runs before click, so a day click elsewhere can still open one
addEventListener("pointerdown", e => boxes.forEach(b => b.close && !b.contains(e.target) && b.close()));

// ---------------- the deck list chart ----------------
const x0 = 52, TOP = 34, BASE = 160;
const dur = s => s < 60 ? bt("{n}s", { n: Math.round(s) }) : time(s);  // 4s, 12 min, 3.5 h
const ICON = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"
  stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
const CHEVRON = ICON("M9 6l6 6-6 6"), BACK = ICON("M15 6l-6 6 6 6");
// the deck list's sections, and what each one is, in plain words. Settings shows and hides them (window.sumiSecs)
const SECTIONS = () => [
  ["chart", bt("Chart"), bt("Heatmap or Momentum, over the range you pick.")],
  ["row", bt("Numbers"), bt("Cards, this week, momentum and streak, for today or the day you point at.")],
];
const zone = v => v >= 70 ? bt("Strong") : v >= 40 ? bt("Steady") : bt("Slipping");
// the range card: cards in what the chart shows (days a to b) against the same length of time just before, as a count
// (a percentage blows up after a quiet stretch). r: the range, 0 for a picked span. Bars split the range evenly, each with
// the same stretch one range earlier as a faint ghost (g). All time: a bar a year, no ghosts
const rangeCap = r => ({ 90: bt("Past 3 months"), 182: bt("Past 6 months"), 365: bt("Past year"), [ALL]: bt("All time") })[r] || bt("Picked days");
// d more (or fewer) cards than the same stretch just before: one whole line per range, so each reads right in Japanese too
const against = (d, r, len) => { const v = { n: num(Math.abs(d)), days: num(len) };
  if (r === 90) return d > 0 ? bt("{n} above the 3 months before", v) : d < 0 ? bt("{n} below the 3 months before", v) : bt("Same as the 3 months before");
  if (r === 182) return d > 0 ? bt("{n} above the 6 months before", v) : d < 0 ? bt("{n} below the 6 months before", v) : bt("Same as the 6 months before");
  if (r === 365) return d > 0 ? bt("{n} above the year before", v) : d < 0 ? bt("{n} below the year before", v) : bt("Same as the year before");
  return d > 0 ? bt("{n} above the {days} days before", v) : d < 0 ? bt("{n} below the {days} days before", v) : bt("Same as the {days} days before", v); };
const since = d => bt("since {date}", { date: new Date(d).toLocaleDateString(loc(), { month: "short", year: "numeric" }) });
function rangeCard(days, a, b, r) {
  const len = b - a + 1, sum = (p, q) => { let s = 0; for (let k = Math.max(0, p); k <= q; k++) s += days[k].r; return s; };
  const n = sum(a, b), d = n - sum(a - len, a - 1), first = days.findIndex(x => x.r), bars = [];
  if (r === ALL) for (let k = a; k <= b; k++) { const y = new Date(days[k].d).getFullYear(), c = bars.at(-1);
    if (c && c.y === y) { c.b = k; c.r += days[k].r; } else bars.push({ y, a: k, b: k, r: days[k].r, g: 0 }); }
  else { const nb = Math.min(len, { 90: 13, 182: 6, 365: 12 }[r] || Math.max(1, Math.min(13, Math.round(len / (len < 98 ? 7 : 30.4)))));
    for (let j = 0; j < nb; j++) { const s = a + Math.floor(j * len / nb), e = a + Math.floor((j + 1) * len / nb) - 1;
      bars.push({ a: s, b: e, r: sum(s, e), g: sum(s - len, e - len) }); } }
  // nothing before the range to compare with (All time, or a range that starts at your first review): say when it began
  const sub = first < 0 ? bt("No reviews yet") : r === ALL || first >= a ? since(days[first].d) : against(d, r, len);
  return { cap: rangeCap(r), n, bars, ghosts: r !== ALL, sub };
}
// one day against your usual day, as a count
const daySay = (r, avg) => { const a = Math.round(avg);
  return !r ? bt("Day off") : r === a ? bt("Your usual day") : r > a ? bt("{n} over your usual day", { n: num(r - a) }) : bt("{n} under your usual day", { n: num(a - r) }); };
// the streak at the end of day i. live: today, which doesn't break it until it's over
const streakAt = (days, i, live) => { let j = live && !days[i].r ? i - 1 : i, n = 0; while (j >= 0 && days[j].r) { n++; j--; } return n; };
// four gold levels: cuts at the 25th, 50th and 80th percentile of the studied days. 0 is a day off
const levels = counts => { const s = counts.filter(Boolean).sort((a, b) => a - b), q = p => s[Math.floor(p * (s.length - 1))];
  if (!s.length) return r => r ? 4 : 0;
  const c = [q(.25), q(.5), q(.8)]; return r => !r ? 0 : r <= c[0] ? 1 : r <= c[1] ? 2 : r <= c[2] ? 3 : 4; };
// a typed date: "1 Sept 2025" (any month name of 3+ letters), 2025-09-01 or 2025年9月1日. null when it isn't a real day
const MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
function parseDay(s) {
  s = String(s || "").trim().toLowerCase(); let m, y, mo, d;
  if ((m = s.match(/^(\d{4})\s*[-/年]\s*(\d{1,2})\s*[-/月]\s*(\d{1,2})日?$/))) [y, mo, d] = [+m[1], +m[2], +m[3]];  // also 2025年9月1日, 2025/9/1
  else if ((m = s.match(/^(\d{1,2})\s+([a-z]{3,})\.?,?\s+(\d{4})$/))) [d, mo, y] = [+m[1], MONTHS.findIndex(n => n.startsWith(m[2])) + 1, +m[3]];
  else return null;
  const t = new Date(y, mo - 1, d, 12);
  return mo && t.getMonth() === mo - 1 && t.getDate() === d ? t.toLocaleDateString("en-CA") : null;
}
// All time as year strips: a square per week (in its Monday's year), each year's total summed by day.
// i: the week's last day (the row follows it). When the span ends today the rest of this year waits as dashed squares (fut)
function yearWeeks(days, a, b) {
  const ys = new Map(), year = y => ys.get(y) || ys.set(y, { y, total: 0, weeks: [] }).get(y);
  for (let k = a; k <= b; k++) year(new Date(days[k].d).getFullYear()).total += days[k].r;
  const d0 = new Date(days[a].d), back = (d0.getDay() + 6) % 7, end = new Date(days[b].d).getFullYear(), now = b === days.length - 1;
  // a first week that starts in late December (the span opens 1-6 Jan) joins the year's first full week: one square,
  // not two in column 0
  let carry = null;
  for (let w = 0; ; w++) {
    const m = a - back + 7 * w, md = new Date(d0.getFullYear(), d0.getMonth(), d0.getDate() - back + 7 * w, 12), early = md.getFullYear() < d0.getFullYear();
    const y = early ? d0.getFullYear() : md.getFullYear();
    if (m > b && (!now || y > end)) break;
    let r = 0; for (let k = Math.max(a, m); k <= Math.min(b, m + 6); k++) r += days[k].r;
    if (early) { carry = { d: md, r, i: Math.min(b, m + 6) }; continue; }
    year(y).weeks.push({ w: Math.min(52, Math.floor((md - new Date(y, 0, 1, 12)) / 6048e5 + 1 / 14)), d: carry && y === d0.getFullYear() ? carry.d : md,
      r: r + (carry && y === d0.getFullYear() ? carry.r : 0), i: Math.min(b, m + 6), fut: m > b });
    carry = null;
  }
  if (carry) year(d0.getFullYear()).weeks.push({ w: 0, d: carry.d, r: carry.r, i: carry.i, fut: false });  // the span ended inside that week
  return [...ys.values()].sort((p, q) => p.y - q.y);
}
// (no "35 if you study today" before a first review: the number means nothing yet)
// the row's numbers for day i. c: avg, waiting, goal, current, longest, ifToday, momNow (today's settled score), first, done
function rowData(days, mom, i, c) {
  const live = i === days.length - 1, x = days[i], avg = Math.round(c.avg) || 1, rs = k => k >= 0 ? days[k].r : 0;
  const span = (a, b) => { const o = []; for (let k = a; k <= b; k++) o.push(rs(k)); return o; };
  const mark = c.goal || avg, year = days.slice(-365), on = year.filter(d => d.r).length;
  let upto = 0, all = 0; days.forEach((d, k) => { all += d.r; if (k <= i) upto += d.r; });
  const m = live ? Math.round(c.momNow) : Math.round(mom[i]), seg = mom.slice(Math.max(0, i - 59), i + 1).map(Math.round);
  if (live) seg[seg.length - 1] = m;
  const long = d => new Date(d).toLocaleDateString(loc(), { day: "numeric", month: "short", year: "numeric" });
  return { live,
    day: { n: x.r, mark, top: Math.max(2 * mark, x.r), sub: !live ? daySay(x.r, avg) : c.waiting ? bt("of {n} waiting", { n: num(c.waiting) }) : bt("Nothing waiting") },
    mom: { n: m, zone: c.first < 0 ? bt("Starts with your first review") : zone(m), ifToday: live && c.first >= 0 && c.ifToday > m ? c.ifToday : 0, when: c.done ? "tomorrow" : "today", seg, none: c.first < 0 },
    // no reviews yet: 0, not the 1 the maths falls back on
    usual: { n: c.first < 0 ? 0 : avg, pct: pct(on, year.length - year.findIndex(d => d.r)), none: c.first < 0 },
    streak: { n: live ? c.current : streakAt(days, i, false), sub: bt("longest {n}", { n: num(c.longest) }),
      last: span(i - 13, i).map((r, k) => ({ r, today: i - 13 + k === days.length - 1 })) },
    all: { n: upto, frac: all ? upto / all : 0, sub: c.first < 0 ? bt("No reviews yet")
      : live ? since(days[c.first].d) : bt("by {date}", { date: long(x.d) }) } };
}
// the second row for day i: Coming up (always from today), Answered right and New cards over the 7 days to i, Time on day i.
// Imported reviews (ext) have no answers or times, so % right and seconds a card leave them out. Usual: the last year's
function moreData(days, due, i) {
  const sum = (a, f) => a.reduce((s, x) => s + f(x), 0), asked = x => x.r - (x.ext || 0), year = days.slice(-365);
  const wk = days.slice(Math.max(0, i - 6), i + 1), x = days[i];
  const pc = a => { const n = sum(a, asked); return n ? Math.round(100 * (1 - sum(a, d => d.again) / n)) : null; };
  const timed = year.filter(d => d.secs > 0), perCard = sum(timed, d => d.secs) / Math.max(1, sum(timed, asked));
  const from = year.findIndex(d => d.r), span = from < 0 ? 0 : year.length - from, next = due.slice(0, 7).map(d => d.r);
  return {
    ahead: { n: next[0] || 0, mins: Math.round((next[0] || 0) * perCard / 60), week: next.reduce((a, b) => a + b, 0), bars: next },
    right: { n: pc(wk), usual: pc(year), line: wk.map(d => pc([d])) },
    time: { n: Math.round(x.secs / 60), usual: Math.round(sum(timed, d => d.secs) / Math.max(1, timed.length) / 60),
      per: asked(x) && x.secs ? Math.round(x.secs / asked(x)) : 0, bars: days.slice(Math.max(0, i - 13), i + 1).map(d => d.secs) },
    // usual new cards: over a week at least (12 added on day one is not 84 a week)
    newc: { n: sum(wk, d => d.fresh), usual: span ? Math.round(7 * sum(year, d => d.fresh) / Math.max(7, span)) : 0, bars: wk.map(d => d.fresh) } };
}
window.sumiMoreData = moreData;
window.sumiDaySay = daySay; window.sumiStreakAt = streakAt; window.sumiLevels = levels; window.sumiParseDay = parseDay;
window.sumiLevelOf = (counts, rs) => rs.map(levels(counts)); window.sumiYearWeeks = yearWeeks; window.sumiRowData = rowData;
// Momentum, 0 to 100: your recent pace against your usual. Pace is cards a day with older days counting less (it halves
// every 4 days), in usual days: 1 is your average. Momentum is 100 x/(x+.3), so 70 (Strong) is 70% of your usual pace,
// your usual pace is 77 and double it is 87. One day counts at most 3x your average. Studying never costs you momentum; a day off does.
const PACE = 1 - Math.pow(.5, 1 / 4), K = .3;
const momOf = x => 100 * x / (x + K), paceOf = m => K * m / (100 - m);
const momStep = (m, r, avg) => { const x = paceOf(m);
  return r ? Math.max(m, momOf(x + PACE * (Math.min(r, 3 * avg) / avg - x))) : momOf(x * (1 - PACE)); };
// usual days of study (r = avg) from this momentum until Strong
const daysToStrong = m => { let n = 0; while (m < 70 && n < 99) { m = momStep(m, 1, 1); n++; } return n; };
window.sumiMomRun = (avg, days) => { let m = 0; return days.map(r => (m = momStep(m, r, avg))); };
window.sumiDaysToStrong = daysToStrong;
// the span's name on the Dates button and the card: the years only when it crosses one
function spanLabel(a, b) {
  const [x, y] = [a, b].map(v => new Date(v + "T12:00")), yr = x.getFullYear() !== y.getFullYear();
  const say = d => EN() ? dm(d) + (yr ? " " + d.getFullYear() : "") : yr ? dmyf(d) : dm(d);
  return say(x) + " – " + say(y);
}
// the summary card's numbers for those days. right is null with no reviews, so it never says 0%
const spanSum = days => { const r = sum(days, "r"), own = r - sum(days, "ext"), again = sum(days, "again");
  return { n: days.length, on: days.filter(x => x.r).length, r, right: own ? Math.round(100 * (own - again) / own) : null, secs: sum(days, "secs") }; };
// a short span has few or no 1sts of the month, so the momentum line gets a date every few days. 0: month names
const dayStep = len => len < 62 ? Math.ceil(len / 6) : 0;
// up to a year the heatmap is one row of days; a longer span is the month grid
const byMonth = len => len > 400;
window.sumiByMonth = byMonth;
window.sumiRangeCard = rangeCard;  // the tests call them straight
window.sumiSpanSum = spanSum; window.sumiDayStep = dayStep; window.sumiSpanLabel = spanLabel;
// a typed date before the first review or after today snaps to that edge (ISO strings sort as dates). Blank: none
// the grid button's name, which Python sends in English (kanji.grid_name)
const grid = k => ({ "Kanji Grid": bt("Kanji Grid"), "Hanzi Grid": bt("Hanzi Grid") })[k] || k;
const pickDay = (v, first, last) => !v ? null : v < first ? first : v > last ? last : v;
window.sumiPickDay = pickDay;
// checked each time, not once: Settings can turn motion to Reduced while the page is open (data-still)
const moving = () => matchMedia("(prefers-reduced-motion: no-preference)").matches && !("still" in document.documentElement.dataset);
// smooth curve through every point (Catmull-Rom)
const curve = P => P.reduce((d, c, i) => {
  if (!i) return `M${c[0]} ${c[1]}`;
  const a = P[i - 2] || P[i - 1], b = P[i - 1], e = P[i + 1] || c;
  return d + `C${b[0] + (c[0] - a[0]) / 6} ${b[1] + (c[1] - a[1]) / 6} ${c[0] - (e[0] - b[0]) / 6} ${c[1] - (e[1] - b[1]) / 6} ${c[0]} ${c[1]}`;
}, "");

window.sumiRidge = (root, data, mini) => {
  const { days: DAYS, due: DUE } = unpack(data), N = DAYS.length;
  // all study time, imported history included (the deck list only: a deck's page has none)
  const YEAR = DAYS.slice(-365), AVG = mean(YEAR.filter(x => x.r).map(x => x.r)) || 1;  // one average everywhere: the last year's
  const step1 = (m, r) => momStep(m, r, AVG);  // the maths is at the top of the file
  const MOM = [], STREAK = [];
  // history before the first day shown is unknown, so warm up as if it looked like the first four weeks
  const seed = DAYS.slice(0, 28).reduce((m, x) => step1(m, x.r), 0);
  // the very first review day counts as a usual day (77), not a slow start from nothing: day one read "35, Slipping"
  let met = false;
  DAYS.reduce(([m, s], x) => { m = !met && x.r ? Math.max(step1(m, x.r), momOf(1)) : step1(m, x.r); met = met || !!x.r;
    s = x.r ? s + 1 : 0; MOM.push(m); STREAK.push(s); return [m, s]; }, [seed, 0]);
  let span = null, range = store.get("range", 182), view = store.get("view", "heat"), first = true;
  if (!RANGE[range] && range !== ALL) range = 182;
  if (!["heat", "mom"].includes(view)) view = "heat";
  // stats hidden: one quiet button to bring them back. The class also hides Bento Helper's numbers
  // the swap cross-fades (a view transition), unless motion is reduced (checked live: Settings can change it)
  // returns when the new block is in, so Settings redraws its rows from the new window.sumiSecs (not the old "Hidden")
  const on = store.get("stats", true), redraw = v => { store.set("stats", v); const go = () => sumiRidge(root, data, mini);
    return document.startViewTransition && moving() ? document.startViewTransition(go).updateCallbackDone : go(); };
  document.documentElement.classList.toggle("sumi-nostats", !on);
  const ALLROW = ["stats", bt("Stats block"), bt("The whole block. If you hide it, one button brings it back.")];
  if (!mini) window.sumiSecs = { rows: () => [[...ALLROW, on]], set: (k, v) => k === "stats" && redraw(v) };
  if (!on) { root._drag?.abort(); root.innerHTML = `<button class="btn" data-show>${bt("Show stats")}</button>`; root.firstChild.onclick = () => redraw(true); return; }

  if (mini) {  // the deck overview: just this deck's Days chart, 6 months, no controls
    // a new deck: one quiet line, not six months of empty squares under rows of zeros
    const none = !DAYS.some(x => x.r);
    root.innerHTML = `<span class="cap">${bt("Past 6 months")}</span>${none ? `<p class="cap none">${bt("No reviews yet")}</p>` : ""}<div class="chart heat"${none ? " hidden" : ""}><div class="tip" aria-live="polite"></div>
      <svg tabindex="0" role="img" aria-label="${bt("Cards studied in this deck each day. Use the arrow keys to move between days.")}"></svg></div>
      <div class="ctrl"><span class="grow"></span>${window.sumiKanji ? `<button class="btn" data-kanji>${grid(window.sumiKanji)}</button>` : ""}<button class="btn" data-hide>${bt("Hide stats")}</button></div>`;
    root.querySelector("[data-hide]").onclick = () => redraw(false);
    const kg = root.querySelector("[data-kanji]"); if (kg) kg.onclick = () => window.bentoKanji && window.bentoKanji();
    const box = root.querySelector(".chart"), days = DAYS.slice(-182), list = days.concat(DUE.slice(0, 14));
    // the day pinned at first: the last one with reviews in this deck (yesterday was often a day off here), else today
    const t = days.length - 1, k = days.findLastIndex(x => x.r), p = k < 0 ? t : k;
    return mount(box, heatView({ svg: box.querySelector("svg"), days, list, t, p, off: N - days.length }), p);
  }

  // view 1: momentum as a gold line through faint Strong / Steady / Slipping bands, ending on today's score.
  // All time passes months (mo, ms): each point is that month's average, the last one is now
  function momentumView({ svg, list, p, m, mo, ms, off }) {
    const H = BASE + 24, n = p + 1, L = x0, step = (W - 8 - L) / n, X = i => L + step * (i + .5), Y = v => TOP + (BASE - TOP) * (1 - v / 100);
    [[70, 100, bt("Strong"), "z1"], [40, 70, bt("Steady"), "z2"], [0, 40, bt("Slipping"), "z3"]].forEach(([a, b, t, c]) => {
      el(svg, "rect", { x: L, y: Y(b), width: W - 8 - L, height: Y(a) - Y(b), class: c });
      el(svg, "text", { x: L + 6, y: Y(b) + 14 }).textContent = t; });
    [0, 40, 70, 100].forEach(v => el(svg, "text", { x: 0, y: Y(v) + 4 }).textContent = v);
    const cursor = el(svg, "line", { class: "cursor" });
    const P = m.slice(0, n).map((v, i) => [X(i), Y(v)]);
    el(svg, "path", { d: curve(P), class: "mline" });
    const many = mo || n > 550;  // years of history: just the years, month names would crowd
    const every = mo ? 0 : dayStep(n);
    let named = false;
    list.slice(0, n).forEach((x, i) => { const d = x.d; if (every ? i % every : d.getDate() !== 1 || many && d.getMonth() || mo && !i) return;
      el(svg, "text", { x: X(i), y: BASE + 17, "text-anchor": "middle" }).textContent = every ? dm(d) : many ? d.getFullYear()
        : n > 200 && (!named || !d.getMonth()) ? my(d) : mon(d);
      named = true; });
    el(svg, "circle", { cx: P[p][0], cy: P[p][1], r: 4, class: "mdot" });
    const pts = list.slice(0, n).map((x, i) => {
      const v = Math.round(m[i]), dv = i ? v - Math.round(m[i - 1]) : 0;
      return { x: P[i][0], y: P[i][1], c: [X(i), TOP, X(i), BASE], r: 3.5, hide: i === p,
        get card() { return mo ? card(monthName(x.d), "", [[i === p ? bt("Momentum now") : bt("Average momentum"), v]])
          : card(dayHead(x), zone(v), [...dayRows(x), [bt("Momentum"), `${v} · ${dv > 0 ? "+" : dv < 0 ? "−" : "±"}${Math.abs(dv)}`]], dayRight(x)); } };
    });
    return { h: H, pts, cursor, day: k => mo ? ms[k].e : off + k, at: fx => Math.floor((fx - L) / step), keys: { ArrowLeft: -1, ArrowRight: 1 },
      band: (lo, hi) => [L + step * lo, step * (hi - lo + 1)] };
  }

  // view 2: the heatmap, a gold square a day. Four levels of gold by the range's own quartiles, a faint square for a day off,
  // a dashed outline for the days ahead, a gold edge on today. One row of weeks, up to a year (longer spans use stripView)
  function heatView({ svg, days, list, t, p, off }) {
    const long = list.length > 200, gap = (a, b) => Math.round((b - a) / 864e5), dow = d => (d.getDay() + 6) % 7;
    const segs = [[0, list[0].d]];
    const rows = segs.map(([s, d], k) => ({ s, e: k + 1 < segs.length ? segs[k + 1][0] - 1 : list.length - 1,
      a: new Date(d.getFullYear(), d.getMonth(), d.getDate() - dow(d), 12) }));  // a: the Monday each row lines up from
    const per = Math.max(...rows.map(r => Math.floor(gap(r.a, list[r.e].d) / 7) + 1));
    const cell = Math.min(28, (W - 8 - x0) / per), sq = cell - Math.max(2, cell * .16), gy = 24, band = 7 * cell + 30, h = gy + rows.length * band + 20;
    const rowOf = i => rows.findIndex(r => i <= r.e);
    const at = i => { const k = rowOf(i), d = list[i].d;
      return [x0 + cell * (Math.floor(gap(rows[k].a, d) / 7) + .5), gy + k * band + cell * (dow(d) + .5)]; };
    const lvl = levels(days.map(x => x.r));

    rows.forEach((_, k) => [[bt("Mon"), 0], [bt("Wed"), 2], [bt("Fri"), 4]].forEach(([d, r]) =>
      el(svg, "text", { x: 0, y: gy + k * band + cell * (r + .5) + 4 }).textContent = d));
    let named = false, end = [], measure = null;  // the first month and each January carry the year; a name that would overlap the last one is skipped
    list.forEach((x, i) => {
      const [cx, cy] = at(i), d = x.d, k = rowOf(i), lx = cx - cell / 2 + 2;
      if ((d.getDate() === 1 || i === rows[k].s && (d.getDate() < 20 || span)) && lx > (end[k] || 0)) {  // each month's name sits under its first day
        const tx = el(svg, "text", { x: lx, y: gy + k * band + 7 * cell + 16 });
        tx.textContent = long && (!named || !d.getMonth()) ? my(d) : mon(d);
        // a canvas measure: getComputedTextLength lays out the whole page again for every month name. SVG text has no
        // font shorthand (it came back empty, so the canvas measured in its 10px default): the font from its parts
        if (!measure) { measure = document.createElement("canvas").getContext("2d"); const cs = getComputedStyle(tx); measure.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`; measure.letterSpacing = cs.letterSpacing; }
        end[k] = lx + (measure.measureText(tx.textContent).width || tx.textContent.length * 6) + 6;
        named = true;
      }
      const cls = i > t ? "h-fut" : x.r ? "h-l" + lvl(x.r) : "h-off";
      el(svg, "rect", { x: cx - sq / 2, y: cy - sq / 2, width: sq, height: sq, rx: 2, "data-i": i, class: cls + (off + i === N - 1 ? " h-today" : "") });
    });

    // the key: less to more in the four golds, the best day on the right
    const studied = days.filter(x => x.r).map(x => x.r);
    if (studied.length) {
      const ly = h - 6, less = el(svg, "text", { x: x0, y: ly + 4 });
      less.textContent = bt("Less");
      // the squares start after the word as wide as it is (Menos ran into them at a fixed 34px, 28/12/2026)
      if (!measure) { measure = document.createElement("canvas").getContext("2d"); const cs = getComputedStyle(less); measure.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`; measure.letterSpacing = cs.letterSpacing; }
      const kx = x0 + Math.max(34, Math.ceil(measure.measureText(less.textContent).width || less.textContent.length * 6) + 8);
      [1, 2, 3, 4].forEach(v => el(svg, "rect", { x: kx + (v - 1) * 14, y: ly - 5, width: 10, height: 10, rx: 2, class: "h-l" + v }));
      el(svg, "text", { x: kx + 4 * 14 + 4, y: ly + 4 }).textContent = bt("More");
      el(svg, "text", { x: x0 + per * cell, y: ly + 4, "text-anchor": "end" }).textContent = bt("Best day: {n}", { n: num(Math.max(...studied)) });
    }

    const pts = list.map((x, i) => {
      // a streak is yours, not a deck's: the deck page (mini) counts one deck's days, so it says nothing about streaks
      const [cx, cy] = at(i), s = STREAK[off + i], say = mini || i > p ? "" : s ? bt("Day {n}", { n: s }) : bt("Streak broken");
      return { x: cx, y: cy, sq, fut: i > t,
        html: dayText(x) + (!say ? "" : s ? `<span>${bt("Day {n} of a streak", { n: s })}</span>` : `<span>${say}</span>`),
        get card() { return card(dayHead(x), say, dayRows(x), dayRight(x), !!say && !s); } };  // built on hover, not per day on every open
    });
    const clamp = (v, hi) => Math.max(0, Math.min(hi, Math.floor(v)));
    return { h, pts, day: k => off + k, at: (fx, fy) => { const k = clamp((fy - gy) / band, rows.length - 1), r = rows[k];
        const i = r.s + gap(list[r.s].d, r.a) + clamp((fx - x0) / cell, per - 1) * 7 + clamp((fy - gy - k * band) / cell, 6);
        return Math.max(r.s, Math.min(r.e, i)); },
      keys: { ArrowLeft: -7, ArrowRight: 7, ArrowUp: -1, ArrowDown: 1 } };
  }

  // view 2 for All time and spans over 400 days: a strip of weekly squares per year, the year's total on the right
  // (summed by day), and the whole total at the foot. A square's day (for the row) is its week's last day
  function stripView({ svg, a, b }) {
    const ys = yearWeeks(DAYS, a, b), R = 64, pitch = (W - x0 - R) / 53, sq = pitch - 2.4, gy = 20, rh = sq + 14;
    const lvl = levels(ys.flatMap(y => y.weeks.filter(w => !w.fut).map(w => w.r)));
    const grid = {}, pts = [], last = ys.length - 1;
    [0, 3, 6, 9].forEach((m, k) => el(svg, "text", { x: x0 + 13 * k * pitch, y: 11 }).textContent = mon(new Date(2000, m, 1, 12)));  // Jan Apr Jul Oct
    ys.forEach((Y, row) => { const top = gy + row * rh, now = row === last ? " now" : "";
      el(svg, "text", { x: 0, y: top + sq, class: "big" + now }).textContent = Y.y;
      el(svg, "text", { x: W - 2, y: top + sq, "text-anchor": "end", class: "big" + now }).textContent = num(Y.total);
      Y.weeks.forEach(w => { const x = x0 + w.w * pitch, k = pts.length;
        el(svg, "rect", { x, y: top, width: sq, height: sq, rx: 2, "data-i": k,
          class: (w.fut ? "h-fut" : w.r ? "h-l" + lvl(w.r) : "h-off") + (!w.fut && w.i === N - 1 ? " h-today" : "") });
        grid[row * 53 + w.w] = k;
        pts.push({ x: x + sq / 2, y: top + sq / 2, sq, fut: w.fut, i: w.i, row, col: w.w,
          card: card(bt("Week of {date}", { date: w.d.toLocaleDateString(loc(), { day: "numeric", month: "short", year: "numeric" }) }), w.fut ? bt("To come") : "",
            w.fut ? [[bt("Not yet"), ""]] : [[bt("Reviews"), num(w.r)]]) }); });
    });
    const h = gy + ys.length * rh + 26, ly = h - 6;
    el(svg, "line", { x1: x0, x2: W, y1: h - 22, y2: h - 22, class: "base" });
    el(svg, "text", { x: x0, y: ly }).textContent = bt("One square a week");
    if (range === ALL && !span) {
      const first = DAYS.findIndex(x => x.r), t = el(svg, "text", { x: W - 2, y: ly, "text-anchor": "end" });
      t.textContent = first < 0 ? bt("No reviews yet") : bt("All time since {date}", { date: DAYS[first].d.toLocaleDateString(loc(), { month: "short", year: "numeric" }) }) + "  ";
      if (first >= 0) el(t, "tspan", { class: "acc" }).textContent = num(sum(DAYS, "r"));
    }
    const clamp = (v, hi) => Math.max(0, Math.min(hi, Math.floor(v)));
    const start = Math.max(0, pts.findIndex(q => q.i === N - 1 && !q.fut), pts.filter(q => !q.fut).length - 1);
    return { h, pts, start, day: k => pts[k].i,
      at: (fx, fy) => { const row = clamp((fy - gy) / rh, last), col = clamp((fx - x0) / pitch, 52);
        if (grid[row * 53 + col] !== undefined) return grid[row * 53 + col];
        let best = 0, bd = 1e9; pts.forEach((q, k) => { const dd = Math.abs(q.row - row) * 99 + Math.abs(q.col - col); if (dd < bd) { bd = dd; best = k; } });
        return best; },
      keys: { ArrowLeft: -1, ArrowRight: 1 } };
  }

  // the row: four numbers for today, or for the day you point at on the chart. One waiting count, said once (Cards)
  const FIRST = DAYS.findIndex(x => x.r), USUAL = Math.round(AVG), pNow = DAYS[N - 1].r ? N - 1 : Math.max(0, N - 2);
  const ifToday = Math.round(DAYS[N - 1].r ? step1(MOM[N - 1], DUE[0]?.r || USUAL) : step1(MOM[pNow], USUAL));
  const HELP = {
    day: () => data.goal ? bt("Reviews done that day. The line is your goal, {n}.", { n: num(data.goal) })
      : FIRST < 0 ? bt("Reviews done that day. Once you’ve studied a while, a line marks your usual day.") : bt("Reviews done that day. The line is your usual day, {n}.", { n: num(USUAL) }),
    range: () => bt("Cards in the range the chart shows. The faint bars are the same stretch of time just before, and the line underneath says how the two compare. The coloured bar is the newest."),
    mom: () => FIRST < 0 ? bt("It starts with your first review, then weighs your last couple of weeks against your usual day. Recent days count most. A usual day nudges it up and a big day pushes it more. A day off lets it slide. 70 and up is Strong, under 40 is Slipping.")
      : bt("Your last couple of weeks against your usual {n} a day. Recent days count most. A usual day nudges it up and a big day pushes it more. A day off lets it slide. 70 and up is Strong, under 40 is Slipping.", { n: num(USUAL) }),
    streak: () => bt("Days in a row with at least one review. Today doesn’t break it until it’s over."),
    ahead: () => bt("Cards due each of the next 7 days, tomorrow first. The minutes use your usual time a card."),
    right: () => bt("Reviews you got right over the last 7 days, against your usual. Below your usual for a while? Add fewer new cards."),
    time: () => bt("Minutes studied that day. The bars are the last 2 weeks."),
    newc: () => bt("New cards first studied over the last 7 days, against your usual week."),
  };
  const CELLS = [["day", bt("Cards")], ["range", ""], ["mom", bt("Momentum")], ["streak", bt("Streak")]];
  const CELLS2 = [["ahead", bt("Coming up")], ["right", bt("Answered right")], ["time", bt("Time")], ["newc", bt("New cards")]];
  const cellsHTML = list => list.map(([k, cap]) => `<div class="fc" data-k="${k}">
      <span class="cap help" tabindex="0" aria-describedby="sumi-h-${k}">${cap}</span><span class="hcard" role="tooltip" id="sumi-h-${k}">${HELP[k]()}</span>
      <b><span data-n>0</span><small></small></b><div class="fg" aria-hidden="true">${SKEL[k] || ""}</div><p data-s></p></div>`).join("");
  const rowHTML = () => `<div class="fhead"><span class="fwhen"></span><span class="grow"></span><span>${bt("Point at a day on the chart to see it here")}</span></div>
    <div class="frow">${cellsHTML(CELLS)}</div><div class="frow frow2">${cellsHTML(CELLS2)}</div>`;
  // small bar strips for the second row: one bar a day, an empty day a faint stub, bar `acc` in the accent
  const bars = (vs, acc) => { const k = vs.length, p = 90 / k, w = p * .7, top = Math.max(1, ...vs), f = v => +v.toFixed(2);
    return `<svg viewBox="0 0 90 26">${vs.map((v, j) => { const h = v ? Math.max(2, 26 * v / top) : 2;
      return `<rect x="${f(j * p + (p - w) / 2)}" y="${f(26 - h)}" width="${f(w)}" height="${f(h)}" rx="1" class="${j === acc ? "g-acc" : v ? "g-ink" : "g-miss"}"/>`; }).join("")}</svg>`; };
  // numbers count to the new value (260 ms, ease-out); reduced motion sets them at once. No number (null) shows a dash
  const count = (e, to, now) => { if (to == null) { cancelAnimationFrame(e._raf); e.dataset.v = 0; e.textContent = "–"; return; }
    const from = +e.dataset.v || 0; e.dataset.v = to; cancelAnimationFrame(e._raf);
    if (now || from === to || !moving()) { e.textContent = num(to); return; }
    const t0 = performance.now(), step = t => { const p = Math.max(0, Math.min(1, (t - t0) / 260))  /* a slow redraw (All time) hands a frame time from before t0 */, k = 1 - (1 - p) ** 3;
      e.textContent = num(Math.round(from + (to - from) * k)); if (p < 1) e._raf = requestAnimationFrame(step); };
    e._raf = requestAnimationFrame(step); };
  let shown = N - 1, backT;
  const rowBack = () => { clearTimeout(backT); backT = setTimeout(() => shown !== N - 1 && paintRow(N - 1, true), 600); };  // off the chart: back to today, at once
  function paintRow(i, now) {
    clearTimeout(backT); shown = i;
    if (!q(".frow")) return;  // stats hidden since this was drawn: a new goal from Settings has no row to paint
    const R = rowData(DAYS, MOM, i, { avg: AVG, waiting: data.due_today, goal: data.goal, longest: data.longest, current: data.current,
      first: FIRST, done: DAYS[N - 1].r > 0, momNow: MOM[pNow], ifToday }), $ = k => q(`.fsec [data-k="${k}"]`);
    const set = (k, n, unit, sub, g) => { const c = $(k); count(c.querySelector("[data-n]"), n, now); c.querySelector("small").textContent = unit;
      c.querySelector("[data-s]").innerHTML = sub; if (g) g(c.querySelector(".fg")); };
    root.querySelectorAll(".frow").forEach(r => r.classList.toggle("past", !R.live)); q(".fhead").classList.toggle("past", !R.live);
    q(".fwhen").innerHTML = R.live ? "" :`${DAYS[i].d.toLocaleDateString(loc(), { weekday: "short", day: "numeric", month: "short", year: "numeric" })}<button class="btn" data-today>${bt("Back to today")}</button>`;
    // Cards: a bar against twice the usual day (or goal), a tick at it
    set("day", R.day.n, data.goal ? `/ ${num(data.goal)}` : "", R.day.sub, g => {
      g.querySelector(".bar").style.transform = `scaleX(${Math.min(1, R.day.n / R.day.top)})`;
      g.querySelector(".tick").style.transform = `translateX(${90 * R.day.mark / R.day.top}px)`; });
    $("day").querySelector(".hcard").textContent = HELP.day();
    // the range card: what the chart shows, the stretch before it as faint ghosts, the newest bar gold. A day you point at lights its bar
    const [ra, rb] = span || [range === ALL ? 0 : Math.max(0, N - range), N - 1], RC = rangeCard(DAYS, ra, rb, span ? 0 : range);
    const sel = R.live ? -1 : RC.bars.findIndex(x => i >= x.a && i <= x.b);
    $("range").querySelector(".cap").textContent = RC.cap;
    set("range", RC.n, "", RC.sub, g => { const B = RC.bars, k = B.length, pitch = 90 / k, gw = pitch * .86, bw = RC.ghosts ? gw * .4 : Math.min(gw * .75, 12);
      const top = Math.max(1, ...B.map(x => Math.max(x.r, x.g))), h = v => Math.max(v ? 2 : 0, 26 * v / top), f = v => +v.toFixed(2);
      g.innerHTML = `<svg viewBox="0 0 90 26"${sel < 0 ? "" : ' class="pt"'}>${B.map((x, j) => { const c = j * pitch + pitch / 2;
        return (RC.ghosts ? `<rect x="${f(c - gw / 2)}" y="${f(26 - h(x.g))}" width="${f(gw)}" height="${f(h(x.g))}" class="g-ghost"/>` : "")
          + `<rect x="${f(c - bw / 2)}" y="${f(26 - h(x.r))}" width="${f(bw)}" height="${f(h(x.r))}" class="${j === k - 1 ? "g-acc" : "g-ink"}${j === sel ? " sel" : ""}"/>`
          + (j === sel ? `<rect x="${f(c - gw / 2 - 1)}" y="0" width="${f(gw + 2)}" height="26.5" rx="1.5" class="g-out"/>` : ""); }).join("")}</svg>`; });
    // Momentum: the last 60 days with dashed 40 and 70, a gold dot that slides
    const ifNum = { zone: R.mom.zone, n: `<span class="acc">${R.mom.ifToday}</span>` };
    set("mom", R.mom.n, "", !R.mom.ifToday ? R.mom.zone : R.mom.when === "tomorrow" ? bt("{zone} · {n} if you study tomorrow", ifNum) : bt("{zone} · {n} if you study today", ifNum), g => {
      const y = v => 24 - 22 * v / 100, n = R.mom.seg.length;
      // no reviews yet: only the two dashed marks. A flat line to a dot at 0 read as a full bar
      g.querySelector(".line").setAttribute("points", R.mom.none ? "" : R.mom.seg.map((v, j) => `${(n > 1 ? j * 90 / (n - 1) : 90).toFixed(1)},${y(v).toFixed(1)}`).join(" "));
      g.querySelector(".dot").style.visibility = R.mom.none ? "hidden" : "";
      g.querySelector(".dot").style.transform = `translateY(${y(R.mom.n)}px)`; });
    // Streak: the last 14 days as squares, today a gold outline until studied
    set("streak", R.streak.n, R.streak.n === 1 ? bt("day") : bt("days"), R.streak.sub, g => {
      g.innerHTML = `<svg viewBox="0 0 90 10">${R.streak.last.map((x, j) => `<rect x="${j * 6.5}" y="1" width="5" height="8" rx="1" class="${x.today ? (x.r ? "g-acc" : "g-accw") : x.r ? "g-ink" : "g-miss"}"/>`
        // today, not studied yet: an open day with an accent bar under it (svg overflow shows it), like a text cursor
        + (x.today && !x.r ? `<rect x="${j * 6.5}" y="10.2" width="5" height="1.8" rx=".9" class="g-acc"/>` : "")).join("")}</svg>`; });
    // the second row. Coming up is always from today; the rest follow the day pointed at
    const M = moreData(DAYS, DUE, i), A = M.ahead, P = M.right, T = M.time, W7 = M.newc;
    set("ahead", A.n, bt("tomorrow"), [A.n ? (A.mins ? bt("about {n} min at your pace", { n: num(A.mins) }) : bt("under a minute at your pace")) : bt("Nothing due tomorrow"),
      bt("{n} in the next 7 days", { n: num(A.week) })].join(" · "), g => { g.innerHTML = bars(A.bars, 0); });
    set("right", P.n, P.n == null ? "" : "%", P.n == null ? bt("No reviews in these 7 days") : P.usual == null ? "" : `${bt("usual {n}%", { n: P.usual })} · ${
      P.n - P.usual >= 3 ? bt("above usual") : P.usual - P.n >= 3 ? bt("below usual") : bt("steady")}`, g => {
      const pts = P.line.map((v, j) => [v, j * 90 / Math.max(1, P.line.length - 1)]).filter(([v]) => v != null);
      const lo = Math.max(0, Math.min(P.usual ?? 100, ...pts.map(([v]) => v)) - 5), y = v => (24 - 22 * (v - lo) / Math.max(1, 100 - lo)).toFixed(1), end = pts[pts.length - 1];
      g.innerHTML = `<svg viewBox="0 0 90 26">${P.usual == null ? "" : `<line x1="0" x2="90" y1="${y(P.usual)}" y2="${y(P.usual)}" class="g-dash"/>`}${pts.length > 1
        ? `<polyline class="g-line" points="${pts.map(([v, px]) => `${px.toFixed(1)},${y(v)}`).join(" ")}"/>` : ""}${end ? `<circle cx="${end[1].toFixed(1)}" cy="${y(end[0])}" r="2.4" class="g-acc"/>` : ""}</svg>`; });
    set("time", T.n, bt("min"), [T.usual && bt("usual {n} min", { n: num(T.usual) }), T.per && bt("{n} s a card", { n: T.per })].filter(Boolean).join(" · "),
      g => { g.innerHTML = bars(T.bars, -1); });
    set("newc", W7.n, R.live ? bt("this week") : bt("that week"), bt("usual {n} a week", { n: num(W7.usual) }), g => { g.innerHTML = bars(W7.bars, -1); });
  }
  // the graphics that move rather than redraw: a bar, a tick, the momentum dot
  const SKEL = {
    day: `<svg viewBox="0 0 90 10"><rect width="90" height="4" y="3" rx="2" class="g-base"/><rect width="90" height="4" y="3" rx="2" class="g-acc bar f-ease"/>
      <line x1="0" x2="0" y1="0" y2="10" class="g-tick tick f-ease"/></svg>`,
    mom: `<svg viewBox="0 0 90 26"><line x1="0" x2="90" y1="${24 - 22 * .7}" y2="${24 - 22 * .7}" class="g-dash"/><line x1="0" x2="90" y1="${24 - 22 * .4}" y2="${24 - 22 * .4}" class="g-dash"/>
      <polyline class="g-line line"/><circle cx="90" cy="0" r="2.8" class="g-acc dot f-ease"/></svg>`,
  };
  root.innerHTML = `<div class="ctrl"><button class="btn" data-chart aria-controls="sumi-heat"></button><nav class="range views" aria-label="${bt("Chart")}">${[["heat", bt("Heatmap")], ["mom", bt("Momentum")]].map(([v, t]) =>
      `<button class="btn" data-v="${v}">${t}</button>`).join("")}</nav>
      ${rangeNav(true)}<button class="btn" data-custom aria-expanded="false" aria-controls="sumi-custom">${bt("Custom")}</button><span class="grow"></span>
      ${window.sumiKanji ? `<button class="btn" data-kanji>${grid(window.sumiKanji)}</button>` : ""}<button class="btn ico" data-stats aria-label="${bt("All stats")}" title="${bt("All stats")}">${CHEVRON}</button></div>
    <div class="custom" id="sumi-custom" hidden><label>${bt("From")} <input class="from" spellcheck="false" placeholder="${bt("1 Sept 2025")}"></label>
      <label>${bt("To")} <input class="to" spellcheck="false" placeholder="${bt("7 Dec 2026")}"></label><button class="btn" data-go>${bt("Show")}</button>
      <span class="note">${bt("Or drag across the chart.")}</span></div>
    <div class="chart heat" id="sumi-heat"><div class="tip" aria-live="polite"></div><svg tabindex="0" role="img"
      aria-label="${bt("Cards studied each day, one ink drop per day. Use the arrow keys to move between days.")}"></svg></div>
    <div class="chart mom"><div class="tip" aria-live="polite"></div><svg tabindex="0" role="img"
      aria-label="${bt("Your study momentum each day. Use the left and right arrow keys to read each day.")}"></svg>
      <p class="mcap">${FIRST < 0 ? bt("Momentum starts with your first review. 70 and up is Strong, under 40 is Slipping.")
        : bt("Your last couple of weeks against your usual {n} a day. 70 and up is Strong, under 40 is Slipping.", { n: num(Math.round(AVG)) })}</p></div>
    <div class="sum" hidden></div>
    <section class="fsec" aria-label="${bt("Your numbers")}">${rowHTML()}</section>`;
  const q = s => root.querySelector(s);
  // each section on or off from Settings, kept between visits. Hidden sections are a class on the root
  const saved = store.get("sections", {}), secs = Object.fromEntries(SECTIONS().map(([k]) => [k, saved[k] ?? true]));  // an old "mom" key is dropped
  // with every section off the control row goes too (no-all), so nothing is left behind
  // each number under the chart on its own too (Settings' Home); with all four off the row itself goes
  const cells = Object.assign(Object.fromEntries([...CELLS, ...CELLS2].map(([k]) => [k, true])), store.get("cells", {}));
  // each row as wide as its shown numbers; a row with none shown goes
  const sync = () => { SECTIONS().forEach(([k]) => root.classList.toggle("no-" + k, !secs[k])); root.classList.toggle("no-all", SECTIONS().every(([k]) => !secs[k]));
    root.querySelectorAll(".frow .fc").forEach(c => { c.hidden = cells[c.dataset.k] === false; });
    root.querySelectorAll(".frow").forEach(r => { const n = r.querySelectorAll(".fc:not([hidden])").length; r.hidden = !n; r.style.setProperty("--cells", Math.max(1, n)); }); };
  const setSec = (k, v) => { secs[k] = v; folding(); store.set("sections", secs); sync(); if (k === "chart") showView(); };
  window.sumiSecs = { rows: () => [...SECTIONS().map(([k, n, say]) => [k, n, say, secs[k]]), [...ALLROW, true]],
    set: (k, v) => k === "stats" ? redraw(v) : k in secs && setSec(k, v),
    // Settings' Chart opens on (the view the chart was last left on) and the numbers one by one
    view: () => view, setView: v => setView(v),
    // a cell shows only while the row does: one turned on in a hidden row brings the row back with just that one
    cells: () => Object.fromEntries(Object.entries(cells).map(([k, v]) => [k, v && secs.row])),
    setCell: (k, v) => { if (!secs.row) Object.keys(cells).forEach(c => { cells[c] = false; });
      cells[k] = v; store.set("cells", { ...cells }); setSec("row", Object.values(cells).some(Boolean)); } };
  // .anim lets a toggled section fold in (sumi.css). Only for the fold: left on, a chart shown by the view switch would fold in too
  let foldT; const folding = () => { root.classList.add("anim"); clearTimeout(foldT); foldT = setTimeout(() => root.classList.remove("anim"), 400); };
  sync();
  // the chart folds away to the one row of numbers, so the deck list fits one screen; one button brings it back (remembered)
  let folded = store.get("chartfold", true) === true;
  const fold = (v, glide) => {
    folded = v; store.set("chartfold", v); if (glide) folding();
    root.classList.toggle("folded", v);
    const b = q("[data-chart]"); b.setAttribute("aria-expanded", !v); b.textContent = v ? bt("Show chart") : bt("Hide chart");
    if (!v && !first) showView(); if (glide) refit();
  };
  // one chart slot: the Days / Momentum toggle picks which one shows
  function showView(fade) {
    root.querySelectorAll("[data-v]").forEach(b => b.setAttribute("aria-pressed", b.dataset.v === view));
    ["heat", "mom"].forEach(k => { q(".chart." + k).hidden = k !== view; });
    const box = q(".chart." + view);
    if (box.reshow) box.reshow();
    if (fade && moving()) box.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
  }

  // hover, arrow keys and the readout for one chart
  function mount(box, v, start) {
    const svg = box.querySelector(":scope > svg"), tip = box.querySelector(".tip"), hdot = el(svg, "circle", { class: "hdot" }), hsq = el(svg, "rect", { class: "hsq", rx: 3 });
    svg.setAttribute("viewBox", `0 0 ${W} ${v.h}`);
    boxes.add(box);
    let sel, open = null;  // open: the drop whose card is showing. The deck list's card only opens on a click
    function pin() {  // the card sits beside its drop: to the right, or to the left near the edge
      tip.hidden = open === null;
      if (open === null) return;
      // z: the page's zoom on wide windows. Screen sizes are divided by it, the card's left and top are unzoomed
      const bb = box.getBoundingClientRect(), z = bb.width / box.offsetWidth || 1;
      const pt = v.pts[open], b = svg.getBoundingClientRect(), sc = b.width / z / W, gap = (pt.r || pt.sq / 2) * sc + 12;
      const x = pt.x * sc, y = (b.top - bb.top) / z + pt.y * sc;
      tip.innerHTML = pt.card;
      const w = tip.offsetWidth, h = tip.offsetHeight;
      tip.style.left = (x + gap + w <= box.clientWidth ? x + gap : x - gap - w) + "px";
      tip.style.top = Math.max(-8, Math.min(box.clientHeight - h + 8, y - h / 2)) + "px";
    }
    // quiet: put the marker back without moving the row (leaving the chart, a resize, the first draw)
    function show(i, pick, quiet) {
      sel = Math.min(v.pts.length - 1, Math.max(0, i));
      const pt = v.pts[sel];
      if (!pt) return;
      // the row follows the day you point at (days ahead leave it be): only when that day changes, and at once, no count-up.
      // Every pointer move used to rebuild the whole row and roll its numbers, so a mouse passing over flickered it
      if (!mini && !quiet && !pt.fut && v.day && v.day(sel) !== shown) paintRow(v.day(sel), true);
      if (v.cursor) ["x1", "y1", "x2", "y2"].forEach((k, j) => v.cursor.setAttribute(k, pt.c[j]));
      const rest = quiet && !mini && open === null;  // pointer off the chart: no frame, the row is back on today
      hsq.setAttribute("visibility", pt.sq && !rest ? "visible" : "hidden");  // a square: an ink frame around it
      if (pt.sq) { const z = pt.sq + 4; hsq.setAttribute("x", pt.x - z / 2); hsq.setAttribute("y", pt.y - z / 2); hsq.setAttribute("width", z); hsq.setAttribute("height", z); }
      hdot.setAttribute("visibility", pt.hide || pt.sq || rest ? "hidden" : "visible");
      if (pt.r) { hdot.setAttribute("r", pt.r); hdot.setAttribute("cx", pt.x); hdot.setAttribute("cy", pt.y); }
      if (mini) { tip.innerHTML = pt.html; place(tip, box, pt.x / W * svg.getBoundingClientRect().width); return; }
      if (pick) open = pick === "toggle" && open === sel ? null : sel;
      pin();
    }
    svg.onpointermove = e => { const b = svg.getBoundingClientRect(), k = W / b.width;
      show(v.at((e.clientX - b.left) * k, (e.clientY - b.top) * k)); };
    svg.onpointerleave = () => open !== null ? show(open) : (show(start, 0, true), mini || rowBack());  // the deck page (mini) has no row
    svg.onblur = () => { open = null; show(start, 0, true); mini || rowBack(); };
    svg.onclick = () => show(sel, "toggle");
    svg.onkeydown = e => { const d = v.keys[e.key], k = d !== undefined ? sel + d : { Home: 0, End: start }[e.key];
      if (k !== undefined) { e.preventDefault(); show(k, open !== null); }
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(sel, "toggle"); }
      else if (e.key === "Escape" && open !== null) { open = null; show(sel); } };
    box.reshow = () => show(sel, 0, true);
    box.len = v.pts.length; box.band = v.band;
    box.at = e => { const b = svg.getBoundingClientRect(), k = W / b.width;
      return Math.max(0, Math.min(v.pts.length - 1, v.at((e.clientX - b.left) * k, (e.clientY - b.top) * k))); };
    box.close = () => { if (open !== null) { open = null; show(start, 0, true); mini || rowBack(); } };
    show(start, 0, true);
  }

  function draw() {
    root.querySelectorAll("[data-r]").forEach(b => b.setAttribute("aria-pressed", !span && +b.dataset.r === range));
    // a picked span shows just its days: no days ahead, and a past span is all settled
    const days = span ? DAYS.slice(span[0], span[1] + 1) : DAYS.slice(-range), list = span ? days : days.concat(DUE.slice(0, range > 200 ? 30 : 14));
    const t = days.length - 1, off = span ? span[0] : N - days.length, done = days[t].r > 0 || off + t < N - 1, p = done ? t : Math.max(0, t - 1);  // p: the last day that's settled
    // past momentum, up to the last settled day (the chart draws no line past it)
    const m = list.map((_, i) => i <= p ? MOM[off + i] : null);

    // All time and spans over 400 days: the heatmap is year strips, a square a week. All time's momentum goes by month
    const all = range === ALL && !span, long = all || byMonth(days.length), hs = q(".chart.heat > svg");
    const byDay = k => Math.min(N - 1, off + k);  // a point's first (or last) day, for drag-to-pick
    let heat = () => heatView({ svg: hs, days, list, t, p, off }), mom = () => momentumView({ svg: q(".chart.mom > svg"), list, p, m, off }), byMon = byDay;
    if (long) heat = () => stripView({ svg: hs, a: off, b: off + t });
    hs.setAttribute("aria-label", long ? bt("Reviews each week, one square per week and a row per year. Use the arrow keys to move between weeks.")
      : bt("Cards studied each day, one square per day. Use the arrow keys to move between days."));
    if (all) {
      const ms = [];
      days.forEach((x, j) => { const i = off + j, d = x.d, k = d.getFullYear() * 12 + d.getMonth(), c = ms.at(-1);
        if (c && c.k === k) { c.r += x.r; c.n += x.r ? 1 : 0; c.secs += x.secs; c.again += x.again; c.mom += MOM[i]; c.len++; c.e = i; }
        else ms.push({ k, d: new Date(d.getFullYear(), d.getMonth(), 1, 12), r: x.r, n: x.r ? 1 : 0, secs: x.secs, again: x.again, mom: MOM[i], len: 1, e: i }); });
      const mm = ms.map(c => c.mom / c.len); mm[mm.length - 1] = m[p];  // the line ends on today's momentum
      mom = () => momentumView({ svg: q(".chart.mom > svg"), list: ms, p: ms.length - 1, m: mm, mo: true, ms });
      byMon = (k, end) => end ? ms[k].e : ms[k].e - ms[k].len + 1;
    }
    [["heat", heat], ["mom", mom]].forEach(([k, view]) => {
      const box = q(".chart." + k), svg = box.querySelector(":scope > svg");
      svg.innerHTML = "";
      const v = view();
      box.toDay = k === "mom" ? (all ? byMon : byDay) : long ? (j, end) => end ? v.pts[j].i : Math.max(off, v.pts[j].i - 6) : byDay;
      mount(box, v, k === "heat" ? (long ? v.start : p) : all ? v.pts.length - 1 : p);
      if (!first && moving()) svg.animate([{ opacity: .2 }, { opacity: 1 }], { duration: 280, easing: "ease-out" });  // a new range fades in
    });

    first = false;
  }

  // a new goal from Settings: the Cards cell redraws at once, behind the open sheet (theme/__init__.py _set)
  window.sumiGoal = g => { data.goal = g; paintRow(shown, true); };

  // a new range or view is a new page height: refit the zoom both ways (inside a page it otherwise only shrinks,
  // so after a tall 3M the deck list stayed small on 6M)
  const refit = () => window.sumiZoom && sumiZoom({ type: "range" });
  const setView = v => { if (v !== view) { view = v; store.set("view", view); showView(true); refit(); } };
  function act(t) {
    const b = t.closest("button"), d = b ? b.dataset : {};
    if (d.r && (+d.r !== range || span)) { span = null; range = +d.r; store.set("range", range); draw(); paint(); paintRow(shown); refit(); return; }
    if ("chart" in d) return fold(!folded, true);
    if ("clear" in d) return setSpan(null);
    if ("custom" in d) return openCustom(cust.hidden);
    if ("go" in d) return go();
    if (d.v) return setView(d.v);
    if ("kanji" in d) return window.bentoKanji && window.bentoKanji();
    if ("today" in d) return paintRow(N - 1);
    if (t.closest("[data-stats]")) return openStats();  // the chevron
  }
  // a picked span: Custom's From and To boxes (typed as "1 Sept 2025"), a drag across either chart, and a card that sums it up
  const sm = q(".sum"), cust = q(".custom"), fromBox = cust.querySelector(".from"), toBox = cust.querySelector(".to");
  const iso = i => DAYS[i].d.toLocaleDateString("en-CA"), say = (a, b) => spanLabel(iso(a), iso(b));
  // parseDay reads English, Japanese and 2025-09-01: other languages get that last one in the boxes
  const long = i => EN() || JA() ? DAYS[i].d.toLocaleDateString(loc(), { day: "numeric", month: "short", year: "numeric" }) : iso(i);
  const dayOf = v => DAYS.findIndex((_, i) => iso(i) === v);
  const openCustom = v => { cust.hidden = !v; q("[data-custom]").setAttribute("aria-expanded", v); if (v) fromBox.select(); };
  // a box that isn't a real day is marked and nothing moves; a day before the first review or after today snaps to that edge
  function go() {
    const [f, t] = [fromBox, toBox].map(b => { const v = parseDay(b.value); b.setAttribute("aria-invalid", !v); return v && pickDay(v, iso(0), iso(N - 1)); });
    if (f && t) { setSpan(dayOf(f), dayOf(t)); openCustom(false); }
  }
  cust.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); go(); } else if (e.key === "Escape") { openCustom(false); q("[data-custom]").focus(); } };
  function setSpan(a, b) { span = a == null ? null : [Math.min(a, b), Math.max(a, b)]; draw(); paint(); paintRow(shown); }
  function paint() {
    const [a, b] = span || [range === ALL ? 0 : Math.max(0, N - range), N - 1];  // no pick yet: what's on screen
    fromBox.value = long(a); toBox.value = long(b); [fromBox, toBox].forEach(b => b.removeAttribute("aria-invalid"));
    q("[data-custom]").setAttribute("aria-pressed", !!span);
    sm.hidden = !span;
    if (!span) return;
    const s = spanSum(DAYS.slice(a, b + 1));
    sm.innerHTML = `<div class="hd">${say(a, b)}<small>${pl(s.n, bt("{n} day"), bt("{n} days"))}</small></div>
      <div><b>${num(s.r)}</b><span>${bt("reviews")}</span></div>
      <div><b>${s.on}<small> ${bt("of {n}", { n: s.n })}</small></b><span>${bt("days studied")}</span></div>
      <div><b>${s.right == null ? "–" : s.right + "%"}</b><span>${bt("right")}</span></div>
      <div><b>${s.secs ? time(s.secs) : "–"}</b><span>${bt("time")}</span></div>
      <button class="btn" data-clear>${bt("Clear")}</button>`;
  }
  // drag: points under the pointer, faded drops or a band while it moves, the span on release
  let from = null, to = null, moved = false, dragBox = null;
  function mark(a, b) {
    const lo = Math.min(a, b), hi = Math.max(a, b);
    dragBox.querySelectorAll("[data-i]").forEach(c => c.classList.toggle("out", a != null && (+c.dataset.i < lo || +c.dataset.i > hi)));
    const ms = q(".chart.mom > svg"); ms.querySelector("rect.band")?.remove();
    if (a == null || dragBox !== q(".chart.mom")) return;
    const [bx, bw] = dragBox.band(lo, hi);
    el(ms, "rect", { class: "band", x: bx, width: bw, y: TOP, height: BASE - TOP });
  }
  // each draw replaces the last one's listeners: a redraw (stats hidden then shown) would stack another set
  root._drag?.abort(); const drag = { capture: true, signal: (root._drag = new AbortController()).signal };
  addEventListener("pointerdown", e => { if (!cust.hidden && !cust.contains(e.target) && !e.target.closest("[data-custom]")) openCustom(false); }, drag);
  root.addEventListener("pointerdown", e => { dragBox = !e.button && e.target.closest(".chart:not([hidden])");
    if (dragBox?.at) { from = to = dragBox.at(e); moved = false; } }, drag);
  root.addEventListener("pointermove", e => { if (from == null || !e.buttons) return; const k = dragBox.at(e);
    if (k !== to) { to = k; moved = true; mark(from, to); } }, drag);
  addEventListener("pointerup", () => { if (from == null) return; const lo = Math.min(from, to), hi = Math.max(from, to); from = null;
    if (!moved) return; mark(null); const a = dragBox.toDay(lo), b = dragBox.toDay(hi, true); if (b > a) setSpan(a, b); }, drag);
  root.addEventListener("click", e => { if (moved && e.target.closest(".chart")) { e.stopPropagation(); moved = false; } }, drag);
  root.onclick = e => act(e.target);
  root.onkeydown = e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches('[role="button"]')) { e.preventDefault(); act(e.target); } };
  showView();
  draw();
  paint();
  showView();
  fold(folded);
  paintRow(N - 1, true);
};

// ---------------- the All stats page ----------------
const hr = h => h === 12 ? bt("noon") : h < 12 ? bt("{h} am", { h: h % 12 || 12 }) : bt("{h} pm", { h: h % 12 });

// an svg with a readout above it; hover, or arrow keys, picks the nearest point
function frame(root, h, label) {
  root.innerHTML = `<div class="tip" aria-live="polite"></div><svg viewBox="0 0 ${W} ${h}" tabindex="0" role="img" aria-label="${label}"></svg>`;
  boxes.add(root);
  return root.querySelector("svg");
}
function hover(root, svg, xs, text, start) {
  const tip = root.querySelector(".tip"), marks = svg.querySelectorAll("[data-i]");
  const cur = el(svg, "line", { y1: 0, y2: svg.viewBox.baseVal.height - 22, class: "cursor" });
  svg.prepend(cur);
  let sel;
  function show(i) {
    sel = Math.min(xs.length - 1, Math.max(0, i));
    marks.forEach(m => m.classList.toggle("on", +m.dataset.i === sel));
    cur.setAttribute("x1", xs[sel]); cur.setAttribute("x2", xs[sel]);
    tip.innerHTML = text(sel);
    place(tip, root, xs[sel] / W * svg.getBoundingClientRect().width);
  }
  svg.onpointermove = e => { const b = svg.getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W;
    show(xs.reduce((best, v, i) => Math.abs(v - x) < Math.abs(xs[best] - x) ? i : best, 0)); };
  svg.onpointerleave = svg.onblur = () => show(start);
  root.reshow = () => show(sel);
  svg.onkeydown = e => { const k = { ArrowLeft: sel - 1, ArrowRight: sel + 1, Home: 0, End: xs.length - 1 }[e.key];
    if (k !== undefined) { e.preventDefault(); show(k); } };
  show(start);
}
function bars(root, values, label, xlab, text, start) {
  const svg = frame(root, 130, label), BASE = 108, TOP = 8, step = W / values.length, bw = step * .62;
  const top = nice(Math.max(...values)), xs = values.map((_, i) => step * (i + .5));
  el(svg, "line", { x1: 0, x2: W, y1: BASE, y2: BASE, class: "base" });
  values.forEach((v, i) => { const h = (BASE - TOP) * v / top;
    el(svg, "rect", { x: xs[i] - bw / 2, y: BASE - h, width: bw, height: h, class: "bar", "data-i": i }); });
  xlab.forEach(([i, t]) => el(svg, "text", { x: xs[i], y: BASE + 18, "text-anchor": i ? "middle" : "start" }).textContent = t);
  hover(root, svg, xs, text, start);
}

// data: {h: history, x: extras} for all decks, decks: per-deck rows, names: the deck picker's top-level decks
window.sumiStats = (root, data) => {
  root.innerHTML = `<header><h1>${bt("Stats")}</h1>
      <p class="sub">${bt("Read straight from your collection each time you open it. Reviews from your phone show up after you sync.")}</p>
      <div class="controls"><label><span class="sub">${bt("Deck")} </span><select><option value="-1">${bt("All decks")}</option>
        ${data.names.map((n, i) => `<option value="${i}">${esc(n)}</option>`).join("")}</select></label>${rangeNav()}</div></header>
    <section><h2>${bt("Totals")}</h2><dl></dl></section>
    <section><h2>${bt("Answered right, by month")}</h2><div class="chart" data-c="month"></div></section>
    <section><h2>${bt("When you study")}</h2><div class="chart" data-c="hours"></div><p class="note" data-n="hours"></p></section>
    <section><h2>${bt("Coming up")}</h2><div class="chart" data-c="due"></div><p class="note" data-n="due"></p></section>
    <section><h2>${bt("Your cards")}</h2><div class="mix"></div><div class="legend"></div></section>
    <section><h2>${bt("By deck")}</h2><table>
      <thead><tr><th>${bt("Deck")}</th><th>${bt("Reviews")}</th><th>${bt("Answered right")}</th><th>${bt("Due tomorrow")}</th><th>${bt("Time")}</th></tr></thead>
      <tbody></tbody></table></section>`;
  const q = s => root.querySelector(s);
  let range = store.get("range", 182), D, X, H;
  if (!RANGE[range]) range = 182;
  const load = d => { H = d.h; X = d.x; D = unpack(d.h); };

  function totals() {
    const days = D.days.slice(-range), r = sum(days, "r"), studied = days.filter(x => x.r).length;
    let longest = 0, run = 0; days.forEach(x => { run = x.r ? run + 1 : 0; longest = Math.max(longest, run); });
    const rows = [
      [bt("Cards reviewed"), num(r)],
      [bt("Time spent"), time(sum(days, "secs")).replace(/ (min|h)$/, " <span>$1</span>")],
      [bt("Days studied"), `${studied} <span>${bt("of {n}", { n: days.length })}</span>`],
      [bt("Average on a study day"), num(studied ? Math.round(r / studied) : 0)],
      [bt("Answered right"), r - sum(days, "ext") ? `${pct(r - sum(days, "ext") - sum(days, "again"), r - sum(days, "ext"))}%` : "–"],
      [bt("Longest streak"), `${longest} <span>${longest === 1 ? bt("day") : bt("days")}</span>`],
      [bt("Current streak"), `${H.current} <span>${H.current === 1 ? bt("day") : bt("days")}</span>`],
    ];
    q("dl").innerHTML = rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
  }

  function months() {
    const root = q('[data-c="month"]'), by = [];
    D.days.slice(-range).forEach(x => { const k = x.d.getFullYear() * 12 + x.d.getMonth();
      if (!by.length || by.at(-1).k !== k) by.push({ k, d: x.d, r: 0, again: 0 });
      by.at(-1).r += x.r - x.ext; by.at(-1).again += x.again; });  // right is Anki's own reviews
    const got = by.filter(m => m.r);
    if (!got.length) { root.innerHTML = `<p class="note">${bt("No reviews in this range yet.")}</p>`; root.reshow = null; return; }
    const svg = frame(root, 150, bt("Share of reviews answered right each month. Use the arrow keys to read each month."));
    const TOP = 10, BASE = 128, x0 = 44, x1 = W - 16, lo = 70;
    const Y = v => BASE - (BASE - TOP) * (Math.max(v, lo) - lo) / (100 - lo);
    const xs = got.map((_, i) => got.length === 1 ? (x0 + x1) / 2 : x0 + (x1 - x0) * i / (got.length - 1));
    const right = got.map(m => 100 * (1 - m.again / m.r));
    [70, 85, 100].forEach(v => { el(svg, "line", { x1: x0 - 8, x2: x1 + 8, y1: Y(v), y2: Y(v), class: v === lo ? "base" : "grid" });
      el(svg, "text", { x: x0 - 16, y: Y(v) + 3, "text-anchor": "end" }).textContent = v + "%"; });
    el(svg, "path", { class: "line", d: xs.map((x, i) => `${i ? "L" : "M"}${x} ${Y(right[i])}`).join("") });
    xs.forEach((x, i) => { el(svg, "circle", { cx: x, cy: Y(right[i]), r: 3, class: "dot", "data-i": i });
      el(svg, "text", { x, y: BASE + 18, "text-anchor": "middle" }).textContent = mon(got[i].d); });
    hover(root, svg, xs, i => `<b>${got[i].d.toLocaleDateString(loc(), { month: "long", year: "numeric" })}</b>
      <span>${bt("{n}% right", { n: Math.round(right[i]) })} · ${pl(got[i].r, bt("{n} review"), bt("{n} reviews"))}</span>`, xs.length - 1);
  }

  function hours() {
    const h = X.hours, peak = h.indexOf(Math.max(...h)), all = h.reduce((a, b) => a + b, 0);
    bars(q('[data-c="hours"]'), h, bt("Share of reviews by hour of the day. Use the arrow keys to read each hour."),
      [[0, hr(0)], [6, hr(6)], [12, hr(12)], [18, hr(18)]],
      i => `<b>${bt("{a} to {b}", { a: hr(i), b: hr((i + 1) % 24) })}</b><span>${bt("{n}% of your reviews", { n: pct(h[i], all) })}</span>`, peak);
    q('[data-n="hours"]').innerHTML = all ? bt("Most of your reviews happen around {h}", { h: `<b>${hr(peak)}</b>` }) : bt("No reviews in the last year.");
  }

  function coming() {
    const due = D.due, label = k => dm(due[k].d);
    bars(q('[data-c="due"]'), due.map(x => x.r), bt("Cards due each day for the next 30 days. Use the arrow keys to read each day."),
      [[0, bt("Tomorrow")], [7, label(7)], [14, label(14)], [21, label(21)], [28, label(28)]], i => dayText(due[i]), 0);
    const next = n => num(due.slice(0, n).reduce((s, x) => s + x.r, 0));
    q('[data-n="due"]').innerHTML = `${bt("Tomorrow")}<b>${num(due[0].r)}</b> · ${bt("Next 7 days")}<b>${next(7)}</b> · ${bt("Next 30 days")}<b>${next(30)}</b>`;
  }

  function cards() {
    const all = X.cards.reduce((s, c) => s + c[1], 0), shade = [.8, .5, .3, .14];
    // ridge.py names the kinds in English (Mature, Young, Learning, New): the names shown are the picked language's
    const kind = k => ({ Mature: bt("Mature"), Young: bt("Young"), Learning: bt("Learning"), New: bt("New") })[k] || k;
    q(".mix").innerHTML = X.cards.map(([k, v], i) => `<span title="${kind(k)}" style="flex:${v};opacity:${shade[i]}"></span>`).join("");
    q(".legend").innerHTML = X.cards.map(([k, v], i) =>
      `<span><i style="opacity:${shade[i]}"></i><b>${num(v)}</b>${kind(k).toLowerCase()} · ${pct(v, all)}%</span>`).join("");
  }

  function deckRows() {
    q("tbody").innerHTML = data.decks.map(([name, win, tomorrow]) => {
      const [r, again, secs] = win[range];
      return `<tr><td lang="${/[^\x00-\x7f]/.test(name) ? "ja" : "en"}">${esc(name)}</td><td>${num(r)}</td>
        <td>${r ? pct(r - again, r) + "%" : "–"}</td><td>${num(tomorrow)}</td><td>${time(secs)}</td></tr>`;
    }).join("") || `<tr><td colspan="5">${bt("No reviews in the last year.")}</td></tr>`;
  }

  const byRange = () => { root.querySelectorAll("[data-r]").forEach(b => b.setAttribute("aria-pressed", +b.dataset.r === range));
    totals(); months(); deckRows(); };
  const byDeck = () => { byRange(); hours(); coming(); cards(); };
  q("select").onchange = e => pycmd(`sumi:stats:${e.target.value}`, d => { if (d) { load(d); byDeck(); } });
  q(".range").onclick = e => { const b = e.target.closest("[data-r]"); if (b) { range = +b.dataset.r; store.set("range", range); byRange(); } };
  load(data);
  byDeck();
};

// ---------------- the stats view: swaps in over the deck list, same window ----------------
const html = document.documentElement;
const wait = ms => new Promise(r => setTimeout(r, moving() ? ms : 0));
let opening = false;
function openStats() {
  if (opening || html.dataset.view === "stats") return;
  opening = true;
  pycmd("sumi:stats:full", async d => {
    if (!d) { opening = false; return; }
    html.dataset.leaving = ""; await wait(160);  // the deck list fades out first
    const page = Object.assign(document.createElement("main"), { className: "sumi-stats", id: "sumi-stats" });
    document.body.appendChild(page);
    sumiStats(page, d);
    page.insertAdjacentHTML("afterbegin", `<nav class="back"><button class="btn" data-back>${BACK}${bt("Back")}</button></nav>`);
    const back = page.querySelector("[data-back]");
    back.onclick = closeStats;
    html.dataset.view = "stats"; delete html.dataset.leaving;
    scrollTo(0, 0); page.classList.add("enter"); back.focus({ preventScroll: true });
    opening = false;
  });
}
window.sumiOpenStats = openStats;  // the toolbar's Stats tab (theme/__init__.py _stats)
async function closeStats() {
  const page = document.getElementById("sumi-stats");
  if (!page) return;
  html.dataset.leaving = ""; await wait(160);
  page.remove();
  boxes.forEach(b => b.isConnected || boxes.delete(b));
  delete html.dataset.view; delete html.dataset.leaving;
  window.sumiZoom && sumiZoom({ type: "resize" });  // a window resize while stats were open was skipped: measure the deck list again
  html.dataset.enter = ""; setTimeout(() => delete html.dataset.enter, 500);
  const b = document.querySelector("#sumi-ridge [data-stats]");
  if (b) b.focus({ preventScroll: true });
}
addEventListener("keydown", e => { if (e.key === "Escape" && html.dataset.view === "stats") closeStats(); });
// 等高線 Tōkōsen: contour lines of a hill seen from above, peak just off the bottom-right corner.
// Fills the empty right side of the deck page only (never the card screen). Each ring breathes once, then rests:
// an endless `d` morph relays out every frame and grew the renderer by ~1 GB an hour.
window.sumiContours = () => {
  const ring = (k, t) => {
    const pts = [];
    for (let j = 0; j < 49; j++) {
      const a = j / 48 * 2 * Math.PI, r = k * 40 * (1 + .12 * Math.sin(3 * a + k * .35 + t) + .06 * Math.sin(5 * a + 1 + k * .2 - t * .7));
      pts.push([Math.round(575 + r * Math.cos(a)), Math.round(860 + r * .9 * Math.sin(a))]);
    }
    return curve(pts) + "Z";
  };
  let paths = "";
  for (let k = 1; k <= 22; k++) {
    const [A, B, C] = [0, 1.1, 2].map(t => ring(k, t));
    paths += `<path d="${A}">${moving() ? `<animate attributeName="d" dur="36s" calcMode="spline" keyTimes="0;.33;.66;1"
      keySplines=".45 0 .55 1;.45 0 .55 1;.45 0 .55 1" begin="-${(k * 1.3).toFixed(1)}s" values="${A};${B};${C};${A}"/>` : ""}</path>`;
  }
  const box = document.createElement("div");
  box.id = "sumi-contours";
  box.setAttribute("aria-hidden", "true");
  box.innerHTML = `<svg viewBox="0 0 600 900" preserveAspectRatio="xMaxYMax slice"><g>${paths}</g></svg>`;
  document.documentElement.appendChild(box);  // outside the zoomed body, so it measures the real window
};

// the deck page is drawn hidden (data-hold, set in its <head>) until its two late stats blocks are in, then fades up
// in one go instead of jumping. The head script lets go after 600ms regardless.
// ponytail: a slower collection still jumps after 600ms; remembering each block's height per deck would cover that
// deck list: more than 4 top-level decks fold down to the 3 with the most cards waiting (kept in Anki's order), so the
// list stays short and the stats stay on screen. The button names the rest and what's waiting in them. Open or folded
// is remembered. Subdecks ride with their parent: Anki indents them with &nbsp;, the top level has none
window.sumiFold = () => {
  const table = document.querySelector("center > table"); if (!table) return;
  const groups = [];
  table.querySelectorAll("tr.deck").forEach(r => {
    if (!/^ /.test(r.querySelector(".decktd")?.textContent || "")) groups.push({ rows: [], n: 0 });
    const g = groups[groups.length - 1]; if (!g) return;
    if (!g.rows.length) g.n = [...r.cells].slice(1, 4).reduce((a, c) => a + (parseInt(c.textContent) || 0), 0);
    g.rows.push(r);
  });
  if (groups.length <= 4) return;  // folding away one deck saves nothing: the button takes its row
  const keep = new Set([...groups].sort((a, b) => b.n - a.n).slice(0, 3)), hid = groups.filter(g => !keep.has(g));
  const due = hid.reduce((a, g) => a + g.n, 0), tr = document.createElement("tr"), btn = document.createElement("button");
  tr.className = "sumi-fold"; tr.innerHTML = `<td colspan="9"></td>`; btn.id = "sumi-fold"; tr.firstChild.appendChild(btn);
  (groups[groups.length - 1].rows.at(-1)).after(tr);
  const box = table.parentElement;
  const set = (open, glide) => {
    const h0 = box.offsetHeight;
    hid.forEach(g => g.rows.forEach(r => r.classList.toggle("sumi-hid", !open)));
    btn.textContent = open ? bt("Show fewer") : pl(hid.length, bt("Show {n} more deck"), bt("Show {n} more decks"))
      + (due ? " · " + pl(due, bt("{n} card to do"), bt("{n} cards to do")) : "");
    // the page glides to its new height instead of jumping (the rows themselves still switch at once)
    if (glide && !document.documentElement.hasAttribute("data-still")) {
      const h1 = box.offsetHeight; box.style.overflow = "hidden";
      box.animate([{ height: h0 + "px" }, { height: h1 + "px" }], { duration: 280, easing: "cubic-bezier(.22, 1, .36, 1)" }).onfinish = () => box.style.overflow = "";
    }
    btn.setAttribute("aria-expanded", open);
    store.set("fold", open);
  };
  let open = store.get("fold", false) === true;
  set(open);
  btn.onclick = () => set(open = !open, true);
};

window.sumiHold = () => {
  const h = document.documentElement;
  const tick = () => {
    if (!("hold" in h.dataset)) return;
    const ah = document.getElementById("ah-stats");
    if (!document.getElementById("sts-slot") && (!ah || ah.childElementCount)) delete h.dataset.hold;
    else setTimeout(tick, 25);
  };
  setTimeout(tick, 0);
};

// opening a deck: the deck list fades out while Anki builds the deck page, so the two pages hand over softly
document.addEventListener("click", e => {
  if (e.target.closest && e.target.closest("a.deck")) document.documentElement.dataset.leaving = "";
}, true);

// the finished-deck page: the deck name crossed off, today's numbers, and the week ahead as a hill line with today
// as a gold sun on the horizon. Dates and words follow Anki's language (D.lang); English keeps its own wording, and
// Bento writes its own lines (own) in Anki's language when it has a word table for it, else Anki's own words
window.sumiCongrats = (D, tries = 0) => {
  const col = document.querySelector(".col");
  if (!D || document.getElementById("sumi-done")) return;
  if (!col) { if (tries < 100) setTimeout(() => window.sumiCongrats(D, tries + 1), 50); return; }  // Svelte draws the page after load
  let L = "en";
  try { L = EN() ? Intl.getCanonicalLocales(D.lang)[0] : loc(); } catch (e) { }
  const T = {}, en = /^en/.test(L), own = en || !EN(), n = v => v.toLocaleString(L), strip = s => new DOMParser().parseFromString(s, "text/html").body.textContent;
  for (const k in D.tr) T[k] = D.tr[k].replace(/[⁨⁩]/g, "").replace(/\s+/g, " ");  // Anki's words come with bidi marks and line breaks
  const day = k => { const d = new Date((D.t0 + 43200) * 1000); d.setDate(d.getDate() + k); return d; };
  const ORD = { one: "st", two: "nd", few: "rd", other: "th" };
  const label = k => {  // Today · Mon 30th · Tue 1st, or 30日(月), Di., 1., etc.
    if (!k) { const t = new Intl.RelativeTimeFormat(L, { numeric: "auto" }).format(0, "day"); return esc(t[0].toLocaleUpperCase(L) + t.slice(1)); }
    const d = day(k), dn = d.getDate();
    if (en) return `${new Intl.DateTimeFormat(L, { weekday: "short" }).format(d)} <em>${dn}${ORD[new Intl.PluralRules(L, { type: "ordinal" }).select(dn)]}</em>`;
    // 30日(水): 日 (일, 号) stays with its number, or a narrow week broke it as 30 over 日(水)
    const p = new Intl.DateTimeFormat(L, { weekday: "short", day: "numeric" }).formatToParts(d), cjk = /^[日일号]/;
    return p.map((x, i) => x.type === "day" ? `<em>${x.value}${cjk.test(p[i + 1]?.value || "") ? p[i + 1].value[0] : ""}${/^fr/.test(L) && dn === 1 ? "er" : ""}</em>`
      : esc(i && p[i - 1].type === "day" && cjk.test(x.value) ? x.value.slice(1) : x.value)).join("");
  };
  const A = D.ahead, total = A.reduce((s, c) => s + c, 0), busiest = A.indexOf(Math.max(...A)) + 1;
  const mins = D.secs < 60 ? bt("under a minute") : pl(Math.round(D.secs / 60), bt("{n} minute"), bt("{n} minutes"));
  const lede = D.empty && own ? bt("No cards in here yet.") : !own ? esc(T.lede) : D.n ? bt("Done for today. {cards} in {mins}, {n}% right.",
    { cards: `<b>${pl(D.n, bt("{n} card"), bt("{n} cards"))}</b>`, mins, n: D.pct }) : bt("Nothing left for today.");
  const head = own ? [bt("The week ahead"), `<b>${pl(total, bt("{n} card"), bt("{n} cards"))}</b>${total ? " · " + bt("busiest {day}", { day: strip(label(busiest)) }) : ""}`]
    : [esc(T.week), `<b>${esc(T.total)}</b>`];
  const max = Math.max(...A, 12), W = 760, H = 140, x = i => (i + .5) * W / 7, h = c => Math.round(c / max * 112);
  const hill = curve([[-60, H], [x(0), H], ...A.map((c, i) => [x(i + 1), H - h(c)]), [W + 60, H]]);
  const days = A.map((c, i) => `<div class="d" style="--i:${i + 1}">${c ? `<b>${n(c)}</b><i style="height:${h(c)}px"></i>` : ""}<span class="lab">${label(i + 1)}</span></div>`).join("");
  const box = document.createElement("div");
  box.id = "sumi-done";
  box.innerHTML = `<h1 class="name${D.empty ? " empty" : ""}" style="--fs:${Math.round(Math.min(96, Math.max(40, W / (.56 * D.name.length))))}px">${esc(D.name)}</h1>
    <p class="lede">${lede}</p>
    <div class="acts">${D.next ? `<button type="button" class="go" data-cmd="bento:nextdeck:${+D.next[0]}">${own ? bt("Next deck · {name}", { name: esc(D.next[1]) }) : `${esc(D.next[1])} ›`}</button>` : ""}${D.kanji ? `<button type="button" data-kanji>${grid(D.kanji)}</button>` : ""}<button type="button" data-cmd="bento:deckpage">${bt("Deck page")}</button></div>
    <section class="week"${D.empty ? " hidden" : ""}><div class="hd"><span>${head[0]}</span><span>${head[1]}</span></div>
      <div class="plot"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">
        <defs><linearGradient id="sumi-hill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="currentColor" stop-opacity=".11"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient>
        <clipPath id="sumi-hz"><rect x="-100" y="-200" width="${W + 200}" height="${H + 200}"/></clipPath></defs>
        <g clip-path="url(#sumi-hz)"><path d="${hill}Z" fill="url(#sumi-hill)"/><path d="${hill}" fill="none" stroke="currentColor" stroke-opacity=".38" stroke-width="1.25" vector-effect="non-scaling-stroke"/></g></svg>
        <div class="sun"></div><div class="d today" style="--i:0">${D.n ? `<b>${n(D.n)}</b>` : ""}<span class="lab">${label(0)}</span></div>${days}<div class="line"></div></div></section>`;
  box.addEventListener("click", e => {
    if (e.target.closest("[data-kanji]")) return window.bentoKanji && window.bentoKanji();
    const b = e.target.closest("[data-cmd]"); if (b) bridgeCommand(b.dataset.cmd);
  });
  col.appendChild(box);
};
})();
