"""Collect recent 8-K filings for the watchlist from SEC EDGAR (free, official). No AI used."""
import json, os, pathlib, time, urllib.request
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get("DATA_DIR", ROOT / "data"))

# 8-K item number -> (plain label, needs Claude write-up?)
ITEMS = {
    "1.01": ("Material agreement", True), "1.03": ("Bankruptcy", True),
    "1.05": ("Cybersecurity incident", True), "2.02": ("Earnings results", True),
    "2.05": ("Restructuring / layoffs", True), "3.01": ("Listing notice", True),
    "4.02": ("Financials may be wrong (restatement)", True),
    "5.02": ("Executive or director change", True),
    "7.01": ("Reg FD disclosure", False), "8.01": ("Other events", False),
    "9.01": ("Exhibits", False),
}

def parse(sub, entry, since):
    """Turn one company's SEC 'submissions' JSON into event dicts."""
    r = sub["filings"]["recent"]
    out = []
    for i, form in enumerate(r["form"]):
        if form != "8-K" or r["filingDate"][i] < since:
            continue
        codes = [c.strip() for c in r["items"][i].split(",") if c.strip()]
        labels = [ITEMS.get(c, ("Other", False))[0] for c in codes if c != "9.01"]
        high = any(ITEMS.get(c, ("", False))[1] for c in codes)
        acc = r["accessionNumber"][i]
        url = "https://www.sec.gov/Archives/edgar/data/%d/%s/%s" % (
            entry["cik"], acc.replace("-", ""), r["primaryDocument"][i])
        out.append({"id": acc, "ticker": entry["ticker"], "name": entry["name"],
                    "filed": r["filingDate"][i], "items": codes, "labels": labels,
                    "importance": "high" if high else "routine", "url": url})
    return out

def resolve(watch, mapping):
    """Accept tickers ('AAPL') or full entries; return entries with cik and name."""
    by_ticker = {v["ticker"].upper(): v for v in mapping.values()}
    out = []
    for w in watch:
        if isinstance(w, dict) and w.get("cik"):
            out.append(w)
            continue
        t = (w if isinstance(w, str) else w.get("ticker", "")).upper()
        hit = by_ticker.get(t)
        if hit:
            out.append({"ticker": t, "name": hit["title"], "cik": int(hit["cik_str"])})
        else:
            print("unknown ticker, skipped:", t)
    return out

def get_json(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)

def main():
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if not ua:
        raise SystemExit("Set SEC_USER_AGENT to 'Your Name your@email.com' (SEC requires it).")
    watch = json.loads((ROOT / "config" / "watchlist.json").read_text())
    mapping = get_json("https://www.sec.gov/files/company_tickers.json", ua)
    watch = resolve(watch, mapping)
    path = DATA / "events.json"
    events = {e["id"]: e for e in json.loads(path.read_text())}
    since = (date.today() - timedelta(days=14)).isoformat()
    for entry in watch:
        try:
            sub = get_json("https://data.sec.gov/submissions/CIK%010d.json" % entry["cik"], ua)
            for ev in parse(sub, entry, since):
                events.setdefault(ev["id"], ev)
        except Exception as exc:  # keep going if one company fails
            print("skip", entry["ticker"], exc)
        time.sleep(0.2)  # stay well under SEC's 10 requests/second limit
    keep = sorted(events.values(), key=lambda e: e["filed"], reverse=True)[:600]
    path.write_text(json.dumps(keep, indent=1))
    print("events saved:", len(keep))

if __name__ == "__main__":
    main()
