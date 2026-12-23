# The Imbalance · AI and U.S. productivity

[Dashboard](https://theimbalance.net/productivity/) · [Input data](data/data.json) · [Daily readings](data/productivity-readings.csv)

The tracker answers two questions. Is U.S. productivity growth up, and can any of it be attributed to AI? The first answer follows a fixed rule in tools/productivity.py. The second is a dated judgment in site/attribution.json, updated by hand and set beside live growth accounting and industry data. The source series alone do not identify a causal effect. Earlier [scores](data/history.csv) and [fixed-start growth readings](data/productivity-history.csv) remain frozen. The new daily file records four-quarter changes and the matching dates for each series. Prior scores and the old editorial notes are never displayed. The site health check asks for a new review of site/attribution.json after 100 days.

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
* tools/productivity.py aligns dates before comparing series. It requires three months for industry hours. The six industries map to RPS industry codes 3, 4, 5, 6, 7 and 9. It compares the latest common survey wave with the same quarter a year earlier. The industry activity estimates use their own latest common reporting quarter.
* tools/build.py generates the small summary shared by the homepage and dashboard. Repeated runs for a snapshot date update that date’s row. Individual retrieval dates and observation periods appear in the source register. data/fetch-log.md records problems for the existing site health check.

## Method

The main series is the seasonally adjusted BLS nonfarm business output per hour index (OPHNFB). The headline and site previews always use its four-quarter change. The chart opens at the Q4 2007 peak. Alternative ranges and rates must have explicit labels. Compare periods only from one NBER peak to another, or from Q4 2022, when ChatGPT was released. The first answer compares growth since Q4 2019 and since Q4 2022 with the Q4 2007 – Q4 2019 cycle. It needs a gap above 0.25 points in both to read Yes. The page repeats the comparison with averages from 2001, 1990 and 1948. Do not add rolling windows such as the last three years. Avoid projected trends and AI launch dates. Keep controls, CSV, page summary, accessible fallback and site previews consistent.

The growth accounting panel averages annualized quarterly log changes in John Fernald’s separate business-sector estimates. For six industries we show growth in real value added per paid payroll hour as a proxy. Industries are ordered by self-reported AI use of employed adults aged 18–64 surveyed by Bick, Blandin and Deming, [The Rapid Adoption of Generative AI](https://doi.org/10.1287/mnsc.2025.02523), via FRED. The attribution section compares each industry with its own 2007–2019 pace. Six industries are too few for a test, so never present that co-movement as proof. National AI use and time-saved surveys are still collected for the daily readings file but no longer shown.

## The Big Economies

[Overview](https://theimbalance.net/g20/) · [Japan](https://theimbalance.net/g20/jpn/) · [Compare inflation](https://theimbalance.net/g20/?compare=cpi&countries=USA,JPN,DEU)

The monitor covers ten fixed countries plus an overlapping EU benchmark. The roster lives in tools/vitals.py. The URLs under /g20/ are stable. The original Japan deep dive and Global Inflation pages are available separately. The country dashboards take inspiration from Jason Furman’s [Econvitals](https://econvitals.org/).

### Refresh and test

The daily job runs tools/g20_fetch.py for OECD, Eurostat and BIS data, including the tools/vitals_extra.py national release supplements. It also runs tools/national.py for Brazil, China and India, and tools/world_fetch.py for demographic data and additional price series. The site build reads the Japan repository checkout in jp/data. Rebuild the UI from the checked-in data without network calls by running the site assembly with these checkouts in place. From the repository root, test with

    python -m unittest discover -s tools
    python -m unittest discover -s tests

The intake in tools/vitals_ingest.py checks dimensions, frequencies, periods, finite values, history length and coverage before replacing a series. A failed download keeps its prior history and verification date. Check data/g20.json, data/national.json and data/vitals_extra.json for per-series status. The deploy runs tools/health.py. The site uses the checked snapshot, never makes upstream data requests in the reader's browser and keeps the primary table readable without JavaScript.

### Reading the results

* Quarterly GDP growth over one year compares the same quarter a year earlier. The annualized pace compounds the latest quarterly change four times. Annual changes require the exact previous-year month or quarter. The charts leave missing periods open.
* Latest uses the newest accepted reading for each series. Same period takes the latest available intersection within one year for each column across reporting countries, excluding the EU. Daily policy quotes are excluded from month-end comparisons. Mixed frequencies remain blank.
* Core inflation definitions vary, as do employment survey populations and long-term yield conventions. Brazil’s TJLP is a separate domestic financing rate. The EU uses euro-area benchmarks for rates, exchange rates, stocks, house prices and debt. Expand a row on any profile for definitions and sources. An older observation and a failed source check have separate labels.
* The overview CSV reflects the table. Country and comparison CSVs include the full history through the selected cutoff. Shareable chart links retain the country selection, time range, cutoff and chart anchor. Published history starts in 2015 where available.

### Global inflation

The inflation overview and individual dashboards share the same release series. Annual inflation compares exact calendar months. U.S. food and energy use unadjusted BLS indexes via FRED. Statistics Canada's CPI-trim and CPI-median use vectors 108785715 and 108785714 in table 18-10-0256-01. The collector checks both identifiers and preserves verified history during outages.

The ten-country median and weighted headline rate require a complete month. The headline versus core chart uses the same nine reporting economies with weights renormalized. The EU is a separate benchmark. The policy spread uses a month-end policy rate and annual headline inflation from that same month. A dated quote never fills in for a monthly release.

Three-month annualized changes use official seasonally adjusted data for the United States and Japan. Elsewhere the estimate in tools/price_pace.py removes the typical seasonal gap for the same three calendar months, with at least five valid matches in the previous six years. Where compatible history is missing, the cell stays empty.
