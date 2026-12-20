You maintain the daily notes for my market-tracker site. Work only inside this repo.

1. Read data/events.json. Select events where "importance" is "high" and "filed" is within the last 2 days and that ticker has no note dated today in data/notes.json.
2. For each (max 15, biggest companies first), open the linked SEC filing and read it.
3. Write ONE entry per ticker into data/notes.json (merge, never delete other tickers), exactly:
   {"TICKER": {"date": "YYYY-MM-DD", "summary": "2-3 plain sentences", "bull": "one sentence", "bear": "one sentence",
    "risks": ["short", "short"], "stance": "bullish" | "bearish" | "neutral", "source": "<filing url>"}}
Rules:
- Use only facts in the filing. If a number is not in it, do not state it.
- Write in your own words. Never copy long passages.
- "stance" is the likely tone of the news for the stock, not advice. No price targets, no buy/sell wording.
- If unsure, use "neutral" and say what is unclear in "risks".
4. Commit data/notes.json with message "daily notes" and push.
