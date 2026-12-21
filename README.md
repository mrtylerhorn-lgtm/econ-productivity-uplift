# The Imbalance · AI and U.S. productivity

[Dashboard](https://theimbalance.net/productivity/) · [Input data](data/data.json) · [Daily readings](data/productivity-history.csv)

The tracker compares productivity, reported AI adoption, industry growth, growth accounting, compensation and investment. It does not score a probability of AI causation. The December 21, 2026 rebuild retired the old three-test verdict and fixed industry groups. [Earlier scores](data/history.csv) remain archived. The dated case notes in data/editorial.json are no longer used in the dashboard or homepage.

## Build and test

Run from the repository root with Python 3.12. The page build uses the standard library. The collector and its offline replay tests also need openpyxl.

    python -m pip install openpyxl==3.1.5
    python -m unittest discover -s tests
    python tools/build.py

This builds the fragment site/index.html, data/facts.json and data/facts.txt from the saved snapshot. The deployment workflow assembles the site with tools/site.py after checking out the Japan and cycle clock repositories. The template, CSS and JavaScript live in site/. No runtime API calls or third-party chart libraries are needed. Query parameters preserve the selected view, time window, comparison and table mode. The CSV exports the current selection. A static table works without scripts.

## Daily update

The GitHub workflow named Weekly data update is scheduled every day at 06:17 Tokyo. It runs tools/fetch.py, the other dashboards’ collectors and then tools/build.py --data-only --log-history. Data commits trigger a fresh site build through workflow completion. A separate daily deploy runs at 13:17 Tokyo. When changing the model or intake helpers, include the related entry point in the push to trigger the corresponding workflow immediately. The scheduled jobs always use main.

* tools/fetch.py refreshes the 29 active dashboard inputs. It uses the FRED API when configured and the published Table Data documents otherwise. A direct BLS backup checks recent observations when available. Historical inputs for the retired tracker stay archived. Pass --include-legacy to refresh those separately. It reads the SF Fed workbook as a single vintage.
* tools/intake.py validates periods, previous coverage, numeric bounds, source response shape, and accounting identities. A failed check retains the previous series. The intake.sources records in data/data.json distinguish the date checked, last successful retrieval, observation period, additions, revisions and most recent change. The public status register flags failures and checks more than four days late. It also flags data older than 135 days from quarter end, 180 for industry value added and 210 for survey data.
* tools/productivity.py aligns dates before comparing series. It requires three months for industry hours and four complete shared quarters for the industry survey mean. The six industries map to RPS industry codes 3, 4, 5, 6, 7 and 9. This is a descriptive comparison of aggregate survey use and real value added per paid hour.
* tools/build.py generates the small summary shared by the homepage and dashboard. Repeated runs for a snapshot date update that date’s row. Individual retrieval dates and observation periods appear in the source register. data/fetch-log.md records problems for the existing site health check.

## Method

The default rate is annualized growth in BLS OPHNFB from Q4 2023 to the latest observation. The main chart shows the cumulative change and a constant-growth path using the Q4 2003 to Q4 2019 rate, with alternative dates and benchmarks. Historical counts use overlapping equal-length periods without a significance test. The SF Fed panel averages quarterly annualized log growth from John Fernald’s separate business-sector estimates. Survey use and time saved are self-reports from Bick, Blandin and Deming, [The Rapid Adoption of Generative AI](https://doi.org/10.1287/mnsc.2025.02523), via FRED. See the on-page methods and linked series for detail.

The field studies are manually curated, dated research, separate from the automated quarterly readings.
