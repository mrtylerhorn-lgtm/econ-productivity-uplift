# Econ Productivity Uplift

A tracker for one question: **is AI lifting U.S. productivity?** The page opens with the answer and a one-line thesis written by the page from the tests, a five-stage pipeline, then three numbered reasons (pace, working smarter, AI users vs hands-on industries), each with one chart, and what would change the answer. The weekly note and the fine print (case each way, claims check, every test, rules) sit below. Layout redesigned 2026-12-07; verdict rules unchanged.

## How it updates
Everything runs on GitHub; there is no hand-written weekly commentary.
1. **Data update, every day 06:17 Tokyo** (`.github/workflows/weekly-data.yml`):
   - `tools/fetch.py` downloads every series from FRED and the SF Fed's quarterly TFP file into `data/data.json`, logs what changed in `data/fetch-log.md`, and lists the releases that came out in the past week in `data/news.json`.
   - `tools/g20_fetch.py` reads every G20 economy's GDP, inflation, unemployment, 10-year yield and share prices (OECD) and policy rate and exchange rate (BIS) into `data/g20.json`; a source that fails keeps the previous run's series.
   - `tools/release_calendar.py` reads the BLS and BEA calendar files into `data/calendar.json` (keeps last week's rows for an agency whose file can't be read).
   - `tools/build.py --data-only --log-history` computes every number, test and the verdict, writes `data/facts.txt` and `data/facts.json`, and appends a row to `data/history.csv`.
2. **Site deploy** (`.github/workflows/site-deploy.yml`) runs after it and every day at 13:17 Tokyo (after the Japan fetch at 10:07): `tools/build.py` writes the page, including the weekly note (what came out, whether any test or the answer moved since a week earlier, and the next release), and `tools/site.py` assembles theimbalance.net, Japan vitals included.

The case each way and the claims check in `data/editorial.json` are dated, number-free text, refreshed by hand when the argument changes.

## Files
| Path | What | Written by |
|---|---|---|
| `data/data.json` | All data series, SF Fed figures, industry groups | fetch.py |
| `data/editorial.json` | The case each way and the claims check (number-free, dated) | by hand |
| `data/news.json`, `calendar.json` | Releases out this week; upcoming releases | fetch.py, release_calendar.py |
| `data/facts.txt`, `facts.json` | Every computed number and the verdict | build.py |
| `data/history.csv` | One row per week: verdict, tests, key readings | build.py |
| `data/fetch-log.md` | What the last fetch changed or failed on | fetch.py |
| `site/template.html` | The page | by hand |
| `site/index.html` | The built page | build.py |
| `tools/update.py` | Safe edits to the JSON files | — |

The verdict rules and industry groups were frozen on 2026-10-30. Change them only by hand, and say so on the page.
