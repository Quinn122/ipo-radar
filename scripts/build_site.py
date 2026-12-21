"""Turn the JSON files in data/ into one static page: docs/index.html. No AI used."""
import html, json, os, pathlib
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get("DATA_DIR", ROOT / "data"))
OUT = pathlib.Path(os.environ.get("OUT_DIR", ROOT / "docs"))
SITE_NAME = "IPO Radar"  # change me

def load(name, default):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default

e = html.escape
def link(url, text):
    return '<a href="%s" rel="noopener">%s</a>' % (e(url, True), e(text)) if str(url).startswith("https://") else e(text)

ipos, events = load("ipos.json", []), load("events.json", [])
earn = load("earnings.json", [])
notes, cal = load("notes.json", {}), load("calendar.json", {"sources": [], "events": []})

ipo_rows = "".join(
    "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        e(i["name"]), e(i["sector"]), e(i["expected"]), e(i["status"]), link(i["source"], "source"))
    for i in ipos) or '<tr><td colspan="5">No IPOs tracked yet. Add them to data/ipos.json.</td></tr>'

def chip(stance):
    s = stance if stance in ("bullish", "bearish") else "neutral"
    return '<span class="chip %s">%s</span>' % (s, s)

note_cards = ""
for tk, n in sorted(notes.items(), key=lambda kv: kv[1].get("date", ""), reverse=True)[:20]:
    risks = "".join("<li>%s</li>" % e(r) for r in n.get("risks", []))
    note_cards += ('<article class="note"><h3>%s %s <small>%s</small></h3><p>%s</p>'
                   '<p><b>Bull case:</b> %s</p><p><b>Bear case:</b> %s</p><ul>%s</ul><p>%s</p></article>') % (
        e(tk), chip(n.get("stance")), e(n.get("date", "")), e(n.get("summary", "")),
        e(n.get("bull", "")), e(n.get("bear", "")), risks, link(n.get("source", ""), "Read the filing"))
note_cards = note_cards or "<p class='empty'>No AI notes yet. They appear after the daily Claude run.</p>"

ev_rows = "".join(
    "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        e(v["filed"]), e(v["ticker"]), e(", ".join(v["labels"]) or "Routine filing"), link(v["url"], "filing"))
    for v in [x for x in events if x.get('importance') == 'high'][:50]) or '<tr><td colspan="4">No major filings yet. Routine filings are hidden.</td></tr>'

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
upcoming = sorted((c for c in cal.get("events", []) if c["date"] >= today), key=lambda c: (c["date"], c["title"]))[:80]
cal_rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
    e(c["date"]), e(c.get("time", "")), e(c["title"]), link(c.get("url", ""), c.get("source", "source"))) for c in upcoming)
cal_links = " ".join(link(s["url"], s["label"]) for s in cal.get("sources", []))
cal_block = ('<div class="wrap"><table><thead><tr><th>Date</th><th>Time</th><th>Event</th><th>Source</th></tr></thead><tbody>%s</tbody></table></div>' % cal_rows
             if cal_rows else "") + "<p>Always confirm on the official calendars: %s</p>" % cal_links

def money(v):
    if v is None:
        return "n/a"
    a = abs(v)
    s = "%.2fB" % (a / 1e9) if a >= 1e9 else "%.0fM" % (a / 1e6) if a >= 1e6 else "%.0f" % a
    return ("-$" if v < 0 else "$") + s

def pct(v):
    return "n/a" if v is None else "%+.1f%%" % v

earn_rows = "".join(
    "<tr><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        e(x["ticker"]), e(x["period"]), e(x.get("period_end") or ""), money(x["revenue"]), pct(x["revenue_yoy"]),
        money(x["net_income"]), pct(x["net_income_yoy"]),
        "n/a" if x["eps"] is None else "%.2f" % x["eps"], link(x["url"], "filing"))
    for x in earn[:40]) or '<tr><td colspan="8">No earnings data yet. It appears after the next daily run.</td></tr>'

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%%NAME%%: upcoming IPOs, filings and daily AI notes</title>
<meta name="description" content="Tracker for upcoming IPOs, company filings and an economic calendar, with plain-English AI notes.">
<style>
:root{color-scheme:light dark;--bg:#f7f8fa;--ink:#14213d;--mute:#5b6577;--rule:#d5dae3;--bull:#0f766e;--bear:#b42318;--neu:#5b6577;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#10151f;--ink:#e8ecf4;--mute:#9aa5b8;--rule:#2a3345;--bull:#4fd1c0;--bear:#ff8a7a;--neu:#9aa5b8;--card:#161d2b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:860px;margin:0 auto;padding:2.5rem 1.25rem 4rem}
h1,h2,h3{font-family:"Iowan Old Style",Georgia,serif;line-height:1.2;margin:0}
h1{font-size:2.4rem}h2{font-size:1.5rem;margin:3rem 0 .75rem;padding-top:1rem;border-top:2px solid var(--ink)}
h3{font-size:1.15rem}small{color:var(--mute);font:.85rem system-ui}
.lede{color:var(--mute);max-width:60ch;margin:.5rem 0 0}
table{width:100%;border-collapse:collapse;font-size:.95rem}th,td{text-align:left;padding:.55rem .6rem;border-bottom:1px solid var(--rule);vertical-align:top}
th{color:var(--mute);font-weight:600}.wrap{overflow-x:auto}
a{color:inherit;text-underline-offset:3px}a:focus-visible,input:focus-visible{outline:3px solid var(--bull);outline-offset:2px}
.note{background:var(--card);border:1px solid var(--rule);padding:1rem 1.1rem;margin:.9rem 0}.note p{margin:.5rem 0}.note ul{margin:.4rem 0;padding-left:1.2rem;color:var(--mute)}
.chip{font:600 .8rem system-ui;padding:.1rem .55rem;border:1.5px solid currentColor;border-radius:99px;vertical-align:middle;margin-left:.4rem}
.bullish{color:var(--bull)}.bearish{color:var(--bear)}.neutral{color:var(--neu)}
.calc{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.75rem;align-items:end}
label{display:grid;gap:.2rem;font-size:.9rem;color:var(--mute)}input{font:inherit;padding:.5rem;border:1px solid var(--rule);background:var(--card);color:var(--ink)}
#out{font-weight:600;margin-top:.8rem}.empty,.foot{color:var(--mute)}.foot{margin-top:3rem;font-size:.85rem;border-top:1px solid var(--rule);padding-top:1rem}
</style></head><body><main>
<h1>%%NAME%%</h1>
<p class="lede">Upcoming IPOs, company filings and plain-English notes, updated every weekday. Dates move often, so each row links to its source.</p>
<h2>Upcoming IPOs</h2><div class="wrap"><table><thead><tr><th>Company</th><th>Sector</th><th>Expected</th><th>Status</th><th></th></tr></thead><tbody>%%IPOS%%</tbody></table></div>
<h2>Daily AI notes</h2>%%NOTES%%
<h2>Latest reported earnings</h2><p class="empty">From each company latest 10-Q or 10-K. Change is versus the same period last year. n/a means the figure was not found.</p><div class="wrap"><table><thead><tr><th>Ticker</th><th>Period</th><th>Revenue</th><th>Change</th><th>Net income</th><th>Change</th><th>EPS</th><th></th></tr></thead><tbody>%%EARN%%</tbody></table></div>
<h2>Latest company filings</h2><div class="wrap"><table><thead><tr><th>Filed</th><th>Ticker</th><th>What happened</th><th></th></tr></thead><tbody>%%EVENTS%%</tbody></table></div>
<h2>Economic calendar</h2>%%CAL%%
<h2>Position size calculator</h2>
<div class="calc"><label>Account size<input id="a" type="number" min="0" value="10000"></label><label>Risk per trade (%)<input id="r" type="number" min="0" step="0.1" value="1"></label>
<label>Entry price<input id="en" type="number" min="0" step="0.01" value="50"></label><label>Stop price<input id="st" type="number" min="0" step="0.01" value="48"></label></div>
<p id="out" aria-live="polite"></p>
<p class="foot">Updated %%UPDATED%% UTC. Notes are AI-generated summaries of public filings and can contain mistakes. They are not financial advice, and no note is a recommendation to buy or sell.</p>
</main><script>
(function(){var ids=["a","r","en","st"].map(function(i){return document.getElementById(i)}),o=document.getElementById("out");
function go(){var v=ids.map(function(x){return parseFloat(x.value)}),d=Math.abs(v[2]-v[3]);
if(!(v[0]>0&&v[1]>0&&d>0)){o.textContent="Enter an account size, risk, and different entry and stop prices.";return}
var s=Math.floor(v[0]*v[1]/100/d);o.textContent=s+" shares, risking about $"+(s*d).toFixed(2)+" if the stop is hit."}
ids.forEach(function(x){x.addEventListener("input",go)});go()})();
</script></body></html>"""

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(
    PAGE.replace("%%NAME%%", e(SITE_NAME)).replace("%%IPOS%%", ipo_rows).replace("%%NOTES%%", note_cards)
        .replace("%%EVENTS%%", ev_rows).replace("%%EARN%%", earn_rows).replace("%%CAL%%", cal_block)
        .replace("%%UPDATED%%", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
print("built", OUT / "index.html")
