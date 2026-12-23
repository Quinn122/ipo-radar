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
        e(i["name"]), e(i["sector"]), e(i["expected"]), '<span class="tag">' + e(i["status"]) + '</span>', link(i["source"], "source"))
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
CAL_TEMPLATE = r"""<div class="cal-tools">
<label>Search events<input id="cal-q" type="search" placeholder="CPI, Fed, March"></label>
<label>Go to date<input id="cal-date" type="date"></label>
<div class="cal-view" role="group" aria-label="Calendar view"><button class="btn" type="button" id="v-month" aria-pressed="true">Month</button> <button class="btn" type="button" id="v-list" aria-pressed="false">All events list</button></div></div>
<div class="legend"><span><i class="sw k-fed"></i>Fed rate decisions</span><span><i class="sw k-bls"></i>Jobs and inflation (BLS)</span><span><i class="sw k-bea"></i>GDP and spending (BEA)</span></div>
<p id="cal-status" class="sub" aria-live="polite"></p>
<div id="cal-month"><div class="cal-bar"><button class="btn" type="button" id="cal-prev">Previous</button><h3 id="cal-title"></h3><button class="btn" type="button" id="cal-next">Next</button><button class="btn" type="button" id="cal-today">Today</button></div>
<div id="cal-grid"></div><div id="cal-detail" class="cal-detail" aria-live="polite"></div></div>
<div id="cal-list" class="wrap" hidden></div>
<noscript><div class="wrap"><table><thead><tr><th>Date</th><th>Time</th><th>Event</th><th>Source</th></tr></thead><tbody>%%CALROWS%%</tbody></table></div></noscript>
<p class="sub">Times are US Eastern. Always confirm on the official calendars: %%CALLINKS%%</p>
<script type="application/json" id="cal-data">%%CALJSON%%</script>
<script>
(function(){
var D=JSON.parse(document.getElementById("cal-data").textContent);
D.sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:(a.title<b.title?-1:1)});
var $=function(i){return document.getElementById(i)};
function el(t,c,x){var n=document.createElement(t);if(c)n.className=c;if(x!=null)n.textContent=x;return n}
function pad(n){return (n<10?"0":"")+n}
var MN=["January","February","March","April","May","June","July","August","September","October","November","December"];
var now=new Date(),today=now.getFullYear()+"-"+pad(now.getMonth()+1)+"-"+pad(now.getDate());
if(!D.length){$("cal-grid").textContent="No events yet.";return}
var first=D.filter(function(e){return e.date>=today})[0]||D[D.length-1];
function ym(ds){return {y:+ds.slice(0,4),m:+ds.slice(5,7)-1}}
var cur=ym(first.date),view="month",q="",sel=first.date;
function kind(e){return /Fed|FOMC/.test(e.title)?"fed":e.source==="BLS"?"bls":"bea"}
function short(e){var t=e.title;
if(/FOMC strategy/.test(t))return "Fed strategy";if(/Fed interest/.test(t))return "Fed decision";
if(/CPI/.test(t))return "CPI";if(/PPI/.test(t))return "PPI";if(/jobs report/.test(t))return "Jobs report";
if(/GDP/.test(t))return "GDP "+(t.match(/Q\d/)||[""])[0];if(/personal income/.test(t))return "PCE and income";return t}
function match(e){return !q||(e.title+" "+e.date+" "+e.source+" "+MN[+e.date.slice(5,7)-1]).toLowerCase().indexOf(q)>-1}
function lnk(e){var a=el("a",null,e.source||"source");if(/^https:\/\//.test(e.url))a.href=e.url;a.rel="noopener";return a}
function render(){
var all=D.filter(match),by={};all.forEach(function(e){(by[e.date]=by[e.date]||[]).push(e)});
var st=$("cal-status");st.textContent="";
if(q){st.appendChild(document.createTextNode(all.length+(all.length===1?" event matches.":" events match.")));
var inCur=all.some(function(e){var p=ym(e.date);return p.y===cur.y&&p.m===cur.m});
if(view==="month"&&all.length&&!inCur){var gb=el("button","btn","Go to first match");gb.type="button";
gb.addEventListener("click",function(){cur=ym(all[0].date);sel=all[0].date;render()});
st.appendChild(document.createTextNode(" Nothing this month. "));st.appendChild(gb)}}
$("cal-month").hidden=view!=="month";$("cal-list").hidden=view!=="list";
$("v-month").setAttribute("aria-pressed",view==="month");$("v-list").setAttribute("aria-pressed",view==="list");
if(view==="list"){var L=$("cal-list");L.textContent="";
if(!all.length){L.appendChild(el("p","empty","No events match your search."));return}
var tb=el("table"),th=el("thead"),hr=el("tr");["Date","Time","Event","Source"].forEach(function(h){hr.appendChild(el("th",null,h))});th.appendChild(hr);tb.appendChild(th);
var body=el("tbody"),last="";
all.forEach(function(e){var mk=e.date.slice(0,7);
if(mk!==last){last=mk;var r=el("tr","mh"),h=el("th",null,MN[+e.date.slice(5,7)-1]+" "+e.date.slice(0,4));h.colSpan=4;r.appendChild(h);body.appendChild(r)}
var tr=el("tr",e.date<today?"past":"");tr.appendChild(el("td",null,e.date));tr.appendChild(el("td",null,e.time));
tr.appendChild(el("td",null,e.title));var c=el("td");c.appendChild(lnk(e));tr.appendChild(c);body.appendChild(tr)});
tb.appendChild(body);L.appendChild(tb);return}
$("cal-title").textContent=MN[cur.m]+" "+cur.y;
var g=$("cal-grid");g.textContent="";
["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].forEach(function(d){g.appendChild(el("div","dow",d))});
var lead=(new Date(Date.UTC(cur.y,cur.m,1)).getUTCDay()+6)%7,dim=new Date(Date.UTC(cur.y,cur.m+1,0)).getUTCDate();
for(var i=0;i<lead;i++)g.appendChild(el("div","cell blank"));
for(var d=1;d<=dim;d++){(function(d){
var ds=cur.y+"-"+pad(cur.m+1)+"-"+pad(d),evs=by[ds]||[];
var c=el("button","cell"+(ds===today?" today":"")+(ds===sel?" sel":""));c.type="button";
c.setAttribute("aria-label",ds+", "+evs.length+(evs.length===1?" event":" events"));
c.appendChild(el("span","dn",d));
evs.slice(0,3).forEach(function(e){c.appendChild(el("span","ev k-"+kind(e),short(e)))});
if(evs.length>3)c.appendChild(el("span","more","+"+(evs.length-3)+" more"));
c.addEventListener("click",function(){sel=ds;render()});g.appendChild(c)})(d)}
var dt=$("cal-detail");dt.textContent="";
if(!sel){dt.appendChild(el("p","empty","Select a day to see its events."));return}
var sd=new Date(Date.UTC(+sel.slice(0,4),+sel.slice(5,7)-1,+sel.slice(8,10)));
dt.appendChild(el("h3",null,sd.toLocaleDateString("en-GB",{weekday:"long",day:"numeric",month:"long",year:"numeric",timeZone:"UTC"})));
var de=by[sel]||[];
if(!de.length)dt.appendChild(el("p","empty","No events on this day."));
de.forEach(function(e){var row=el("p","dev");var sw=el("i","sw k-"+kind(e));row.appendChild(sw);
row.appendChild(el("b",null,e.title));row.appendChild(document.createTextNode(e.time?" at "+e.time+". ":". "));row.appendChild(lnk(e));dt.appendChild(row)})}
function go(n){cur.m+=n;if(cur.m<0){cur.m=11;cur.y--}if(cur.m>11){cur.m=0;cur.y++}render()}
$("cal-prev").addEventListener("click",function(){go(-1)});$("cal-next").addEventListener("click",function(){go(1)});
$("cal-today").addEventListener("click",function(){cur=ym(today);sel=today;render()});
$("v-month").addEventListener("click",function(){view="month";render()});$("v-list").addEventListener("click",function(){view="list";render()});
$("cal-q").addEventListener("input",function(){q=this.value.trim().toLowerCase();render()});
$("cal-date").addEventListener("change",function(){if(this.value){cur=ym(this.value);sel=this.value;view="month";render()}});
render()})();
</script>"""

all_ev = sorted(cal.get("events", []), key=lambda c: (c["date"], c["title"]))
cal_json = json.dumps([{k: c.get(k, "") for k in ("date", "time", "title", "url", "source")} for c in all_ev]).replace("<", "\\u003c")
cal_static = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
    e(c["date"]), e(c.get("time", "")), e(c["title"]), link(c.get("url", ""), c.get("source", "source"))) for c in all_ev)
cal_block = CAL_TEMPLATE.replace("%%CALJSON%%", cal_json).replace("%%CALROWS%%", cal_static).replace("%%CALLINKS%%", cal_links)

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

import math
major = len([x for x in events if x.get("importance") == "high"])
nxt = upcoming[0] if upcoming else None
glance = [("IPOs tracked", str(len(ipos))), ("AI notes", str(len(notes))), ("Major filings", str(major)),
          ("Next data release", (nxt["date"] + ": " + nxt["title"]) if nxt else "none scheduled")]
stats_html = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (e(k), e(v)) for k, v in glance)

blip_items = [(tk, n.get("stance")) for tk, n in sorted(notes.items(), key=lambda kv: kv[1].get("date", ""), reverse=True)[:10]] \
    or [(i["name"].split()[0][:9], "pending") for i in ipos[:6]]
blips_html = ""
for k, (label, st) in enumerate(blip_items):
    ang = math.radians(k * 137.5)
    r = 55 + (k * 47) % 125
    x, y = 200 + r * math.cos(ang), 200 + r * math.sin(ang)
    cls = st if st in ("bullish", "bearish", "pending") else "neutral"
    side = "end" if x > 260 else "start"
    blips_html += '<g class="blip %s"><circle cx="%.1f" cy="%.1f" r="5.5"/><text x="%.1f" y="%.1f" text-anchor="%s">%s</text></g>' % (
        cls, x, y, x + (-10 if side == "end" else 10), y + 4, side, e(label))

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%%NAME%%: upcoming IPOs, filings and daily AI notes</title>
<meta name="description" content="Tracker for upcoming IPOs, company filings and an economic calendar, with plain-English AI notes.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Instrument+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:#f1f4f8;--panel:#fff;--ink:#0a1628;--mute:#55657d;--line:#d3dbe7;--amber:#a85f00;--bull:#0b7a5a;--bear:#b4233a;--neu:#55657d;--beam:rgba(214,140,10,.28);--hover:#e8edf4}
@media (prefers-color-scheme:dark){:root{--bg:#0a1628;--panel:#101f36;--ink:#e6eef8;--mute:#8fa3bf;--line:#223858;--amber:#f5b83d;--bull:#4ade9e;--bear:#ff7a8c;--neu:#8fa3bf;--beam:rgba(245,184,61,.32);--hover:#15294a}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Instrument Sans",system-ui,sans-serif;font-variant-numeric:tabular-nums}
h1,h2,h3{font-family:Fraunces,Georgia,serif;margin:0;letter-spacing:-.015em}
.bar{position:sticky;top:0;z-index:5;display:flex;gap:1.5rem;align-items:center;padding:.7rem max(1.25rem,calc((100% - 1040px)/2));background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.brand{font:800 1.15rem Fraunces,Georgia,serif;text-decoration:none;color:var(--ink);white-space:nowrap}
.bar nav{display:flex;gap:1.1rem;overflow-x:auto;scrollbar-width:none}.bar nav a{color:var(--mute);text-decoration:none;white-space:nowrap}.bar nav a:hover{color:var(--ink)}
main{max-width:1040px;margin:0 auto;padding:0 1.25rem 4rem}
.hero{display:grid;grid-template-columns:1.15fr .85fr;gap:2rem;align-items:center;padding:3.5rem 0 2rem}
h1{font-size:clamp(2.3rem,5.6vw,4.1rem);line-height:1.04;font-weight:800}
.lede{color:var(--mute);font-size:1.1rem;max-width:44ch;margin:1.1rem 0 0}
.radar{position:relative;width:min(100%,400px);aspect-ratio:1;justify-self:center}
.radar svg{position:absolute;inset:0;width:100%;height:100%}
.beam{position:absolute;inset:3%;border-radius:50%;background:conic-gradient(from 0deg,transparent 0 285deg,var(--beam) 360deg);animation:spin 12s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.beam{animation:none}html{scroll-behavior:auto}}
.ring{fill:none;stroke:var(--line);stroke-width:1.2}
.blip circle{fill:var(--neu);stroke:var(--bg);stroke-width:2}.blip.bullish circle{fill:var(--bull)}.blip.bearish circle{fill:var(--bear)}.blip.pending circle{fill:var(--amber)}
.blip text{font:600 12px "Instrument Sans",system-ui,sans-serif;fill:var(--ink);paint-order:stroke;stroke:var(--bg);stroke-width:3px}
.glance{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin:0 0 1rem;border-block:1px solid var(--line)}
.glance div{padding:1rem 1rem 1rem 0;margin-right:1rem}.glance div+div{border-left:1px solid var(--line);padding-left:1rem}
.glance dt{color:var(--mute);font-size:.9rem}.glance dd{margin:.15rem 0 0;font-weight:600}
section{padding-top:3.2rem;scroll-margin-top:3.5rem}
h2{font-size:1.9rem;font-weight:600}.sub{color:var(--mute);margin:.3rem 0 1.1rem;max-width:62ch}
.wrap{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:.95rem}th,td{text-align:left;padding:.7rem .9rem;border-bottom:1px solid var(--line);vertical-align:top}
tbody tr:last-child td{border-bottom:0}tbody tr:hover{background:var(--hover)}th{color:var(--mute);font-weight:600;white-space:nowrap}td:first-child{font-weight:600}
a{color:inherit;text-decoration-color:var(--amber);text-underline-offset:3px}a:focus-visible,input:focus-visible{outline:3px solid var(--amber);outline-offset:2px}
.tag{display:inline-block;padding:.05rem .6rem;border:1.5px solid var(--amber);color:var(--amber);border-radius:99px;font-size:.85rem;font-weight:600;white-space:nowrap}
.notes{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:1rem}
.note{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--neu);border-radius:4px 10px 10px 4px;padding:1.1rem 1.2rem}
.note:has(.bullish){border-left-color:var(--bull)}.note:has(.bearish){border-left-color:var(--bear)}
.note h3{font-size:1.25rem;display:flex;gap:.6rem;align-items:center;flex-wrap:wrap}.note small{font:400 .85rem "Instrument Sans",system-ui,sans-serif;color:var(--mute);margin-left:auto}
.note p{margin:.55rem 0}.note ul{margin:.4rem 0;padding-left:1.15rem;color:var(--mute)}
.chip{font:600 .8rem "Instrument Sans",system-ui,sans-serif;padding:.05rem .6rem;border:1.5px solid currentColor;border-radius:99px}
.bullish{color:var(--bull)}.bearish{color:var(--bear)}.neutral{color:var(--neu)}
.calc{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.9rem;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:1.2rem}
label{display:grid;gap:.25rem;font-size:.9rem;color:var(--mute)}input{font:inherit;padding:.55rem .6rem;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);width:100%}
#out{font:600 1.35rem Fraunces,Georgia,serif;margin:1rem 0 0}
.empty{color:var(--mute);grid-column:1/-1}
.foot{margin-top:3.5rem;padding-top:1.2rem;border-top:1px solid var(--line);color:var(--mute);font-size:.88rem;max-width:80ch}
@media (max-width:760px){.hero{grid-template-columns:1fr;padding-top:2rem}.radar{width:min(100%,320px)}.glance div+div{border-left:0;padding-left:0}.glance div{border-bottom:1px solid var(--line);margin-right:0}}
:root{--c-bls:#1a6fb0;--c-bea:#6b4fb3}@media (prefers-color-scheme:dark){:root{--c-bls:#5fb0ee;--c-bea:#b79cf0}}
.k-fed{--k:var(--amber)}.k-bls{--k:var(--c-bls)}.k-bea{--k:var(--c-bea)}
.cal-tools{display:flex;flex-wrap:wrap;gap:.9rem;align-items:end;margin-bottom:.9rem}.cal-view{display:flex;gap:.4rem}
.cal-bar{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin-bottom:.8rem}.cal-bar h3{font-size:1.4rem;min-width:11ch}
.btn{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:.45rem .85rem;cursor:pointer}
.btn:hover{background:var(--hover)}.btn[aria-pressed="true"]{background:var(--ink);color:var(--bg);border-color:var(--ink)}.btn:focus-visible{outline:3px solid var(--amber);outline-offset:2px}
.legend{display:flex;flex-wrap:wrap;gap:1.2rem;color:var(--mute);font-size:.9rem}.sw{display:inline-block;width:.8rem;height:.8rem;border-radius:3px;background:var(--k);margin-right:.4rem;vertical-align:-1px}
#cal-grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--panel)}
.dow{padding:.5rem;text-align:center;color:var(--mute);font-weight:600;font-size:.85rem;border-bottom:1px solid var(--line)}
.cell{min-height:6.4rem;border:0;border-right:1px solid var(--line);border-bottom:1px solid var(--line);padding:.35rem;text-align:left;background:transparent;color:var(--ink);font:inherit;display:flex;flex-direction:column;gap:.2rem;align-items:stretch;min-width:0}
.cell:nth-child(7n+7){border-right:0}button.cell{cursor:pointer}button.cell:hover{background:var(--hover)}.cell.blank{background:color-mix(in srgb,var(--bg) 55%,transparent)}
.dn{font-weight:600;font-size:.9rem}.today .dn{display:inline-grid;place-items:center;min-width:1.7rem;height:1.7rem;border-radius:99px;background:var(--amber);color:var(--bg);padding:0 .35rem;align-self:flex-start}
.cell.sel{outline:2px solid var(--amber);outline-offset:-2px}button.cell:focus-visible{outline:3px solid var(--amber);outline-offset:-3px}
.ev{display:block;font-size:.75rem;line-height:1.3;padding:.1rem .35rem;border-radius:4px;border-left:3px solid var(--k);background:color-mix(in srgb,var(--k) 17%,transparent);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.more{font-size:.75rem;color:var(--mute)}
.cal-detail{margin-top:1rem;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:1rem 1.2rem}.cal-detail h3{font-size:1.2rem;margin-bottom:.4rem}.dev{margin:.5rem 0}
tr.mh th{background:var(--hover);color:var(--ink);font-family:Fraunces,Georgia,serif;font-size:1.05rem}tr.past td{opacity:.55}
@media (max-width:640px){.cell{min-height:3.8rem;flex-direction:row;flex-wrap:wrap;align-content:flex-start;gap:.25rem;padding:.3rem}.dn{width:100%}.ev{font-size:0;padding:0;width:.6rem;height:.6rem;border:0;border-radius:99px;background:var(--k)}.more{display:none}}
</style></head><body>
<header class="bar"><a class="brand" href="#top">%%NAME%%</a><nav aria-label="Sections"><a href="#ipos">IPOs</a><a href="#notes">AI notes</a><a href="#earnings">Earnings</a><a href="#filings">Filings</a><a href="#calendar">Calendar</a><a href="#tools">Calculator</a></nav></header>
<main id="top">
<div class="hero"><div><h1>What is listing, what was filed, what changed.</h1>
<p class="lede">Upcoming IPOs, company filings and data releases, updated every weekday from SEC filings and official calendars, with plain-English notes.</p></div>
<div class="radar" role="img" aria-label="Radar showing the companies in the latest AI notes, colored bullish, bearish or neutral">
<div class="beam"></div>
<svg viewBox="0 0 400 400" aria-hidden="true"><circle class="ring" cx="200" cy="200" r="192"/><circle class="ring" cx="200" cy="200" r="140"/><circle class="ring" cx="200" cy="200" r="88"/><circle class="ring" cx="200" cy="200" r="36"/><line class="ring" x1="200" y1="8" x2="200" y2="392"/><line class="ring" x1="8" y1="200" x2="392" y2="200"/>%%BLIPS%%</svg></div></div>
<dl class="glance">%%STATS%%</dl>
<section id="ipos"><h2>Upcoming IPOs</h2><p class="sub">Dates change often, so every row links to its source.</p>
<div class="wrap"><table><thead><tr><th>Company</th><th>Sector</th><th>Expected</th><th>Status</th><th></th></tr></thead><tbody>%%IPOS%%</tbody></table></div></section>
<section id="notes"><h2>Daily AI notes</h2><p class="sub">Summaries of the most important filings. The label shows the tone of the news, not a trade call.</p>
<div class="notes">%%NOTES%%</div></section>
<section id="earnings"><h2>Latest reported earnings</h2><p class="sub">From each company's latest 10-Q or 10-K. Change is versus the same period last year, and n/a means the figure was not found.</p>
<div class="wrap"><table><thead><tr><th>Ticker</th><th>Period</th><th>Revenue</th><th>Change</th><th>Net income</th><th>Change</th><th>EPS</th><th></th></tr></thead><tbody>%%EARN%%</tbody></table></div></section>
<section id="filings"><h2>Latest company filings</h2><p class="sub">Major events only. Routine filings are hidden.</p>
<div class="wrap"><table><thead><tr><th>Filed</th><th>Ticker</th><th>What happened</th><th></th></tr></thead><tbody>%%EVENTS%%</tbody></table></div></section>
<section id="calendar"><h2>Economic calendar</h2><p class="sub">Upcoming central bank decisions and US data releases, in US Eastern time.</p>%%CAL%%</section>
<section id="tools"><h2>Position size calculator</h2><p class="sub">How many shares fit your risk limit.</p>
<div class="calc"><label>Account size<input id="a" type="number" min="0" value="10000"></label><label>Risk per trade (%)<input id="r" type="number" min="0" step="0.1" value="1"></label>
<label>Entry price<input id="en" type="number" min="0" step="0.01" value="50"></label><label>Stop price<input id="st" type="number" min="0" step="0.01" value="48"></label></div>
<p id="out" aria-live="polite"></p></section>
<p class="foot">Updated %%UPDATED%% UTC. Notes are AI-generated summaries of public filings and can contain mistakes. They are not financial advice, and no note is a recommendation to buy or sell.</p>
</main><script>
(function(){var ids=["a","r","en","st"].map(function(i){return document.getElementById(i)}),o=document.getElementById("out");
function go(){var v=ids.map(function(x){return parseFloat(x.value)}),d=Math.abs(v[2]-v[3]);
if(!(v[0]>0&&v[1]>0&&d>0)){o.textContent="Enter an account size, a risk percentage, and different entry and stop prices.";return}
var s=Math.floor(v[0]*v[1]/100/d);o.textContent=s+" shares, risking about $"+(s*d).toFixed(2)+" if the stop is hit."}
ids.forEach(function(x){x.addEventListener("input",go)});go()})();
</script></body></html>"""

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(
    PAGE.replace("%%NAME%%", e(SITE_NAME)).replace("%%IPOS%%", ipo_rows).replace("%%NOTES%%", note_cards)
        .replace("%%EVENTS%%", ev_rows).replace("%%EARN%%", earn_rows).replace("%%STATS%%", stats_html).replace("%%BLIPS%%", blips_html).replace("%%CAL%%", cal_block)
        .replace("%%UPDATED%%", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")), encoding="utf-8")
print("built", OUT / "index.html")
