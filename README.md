# IPO Radar: starter project

A free, mostly automatic website: upcoming IPOs, company filings (from the SEC), a calculator, and daily AI notes written by Claude.

## What each part does (plain English)
| File | Job | Uses Claude? |
|---|---|---|
| `config/watchlist.json` | The companies to follow. Add more here. | No |
| `scripts/fetch_edgar.py` | Every weekday, downloads new company filings from the SEC and labels them ("Earnings results", "Executive change"...). | No |
| `scripts/build_site.py` | Turns the data files into the web page `docs/index.html`. | No |
| `data/ipos.json` | The IPO list. Edit by hand or ask Claude to update it. | Optional |
| `scripts/daily_prompt.md` | The instructions Claude follows each day to write notes. | Yes |
| `.github/workflows/daily.yml` | The free timer that runs the scripts on GitHub. | No |

Only the notes step uses your Claude Pro limits. Everything else is free.

## Setup (about 30 minutes, do it after exams)
1. Make a free GitHub account and a new **public** repository. Upload all these files.
2. Repo **Settings > Secrets and variables > Actions > New secret**. Name: `SEC_USER_AGENT`. Value: your name and email, like `Ali Tan ali@example.com` (the SEC requires this).
3. **Settings > Pages**: set Source to "Deploy from a branch", branch `main`, folder `/docs`.
4. **Actions** tab > "daily-update" > **Run workflow**. After a minute your site is live at `https://YOUR-NAME.github.io/REPO-NAME/`.
5. Add the daily Claude step later: in Claude Code, connect the repo and create a scheduled task that runs the text in `scripts/daily_prompt.md` once a day, an hour after the workflow. Check Settings > Usage on claude.ai to see how much it uses.

## Limits you should know
- Only companies in `watchlist.json` are covered. Find a company's CIK at sec.gov (search the company, copy the number).
- Companies that have not yet filed an S-1 (like OpenAI today) have no filings to read, so they only appear in the IPO list.
- The economic calendar shows links to the official Fed and BLS calendars. Add dated rows to `data/calendar.json` under `"events"` as `{"date": "...", "title": "..."}`.
- IPO dates are unconfirmed and change often. Check each source before updating.
- I could not reach sec.gov from my build environment, so the SEC download step is tested only on sample data. Expect a small fix or two on first run. Paste any error to Claude.
- Notes are AI summaries, not advice. Keep the disclaimer in the page footer.

## Next steps
Domain (about $10/year), newsletter signup, earnings numbers from SEC data, more watchlist companies, then paid alerts.
