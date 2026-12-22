"""Validate whole source vintages before replacing any observations.

Each source is independent. Dates are source observation labels, distinct from
the Tokyo date on which a response passed these checks.
"""
import calendar
import csv
import datetime as dt
import io
import math
import re
import statistics as stats

# Conservative monitoring thresholds in days after the observation period ends.
# These are not release dates or guarantees of agency publication frequency.
MAX_AGE = {"D": 14, "M": 100, "Q": 180, "A": 450, "X": 210}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def qindex(s):
    return 4 * int(s[:4]) + int(s[-1]) - 1


def qlabel(i):
    return f"{i // 4}Q{i % 4 + 1}"


def label(freq, start, i):
    if freq == "Q":
        return qlabel(qindex(start) + i)
    if freq == "M":
        y, m = map(int, start.split("-"))
        year, month = divmod(y * 12 + m - 1 + i, 12)
        return f"{year}-{month + 1:02d}"
    if freq == "A":
        return str(int(start) + i)
    raise ValueError("unsupported frequency")


def period_end(freq, period):
    if freq == "D":
        return dt.date.fromisoformat(period)
    if freq == "X":
        date = dt.date.fromisoformat(period)
        return dt.date(date.year, date.month + 2, calendar.monthrange(date.year, date.month + 2)[1])
    year = int(period[:4])
    m = 12 if freq == "A" else int(period[-1]) * 3 if freq == "Q" else int(period[-2:])
    return dt.date(year, m, calendar.monthrange(year, m)[1])


def csv_rows(raw, fid):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(rows, [])
    require(header in (["observation_date", fid], ["DATE", fid]), "unexpected FRED CSV series or header")
    return [(date, value) for date, value in rows]


def api_rows(payload, fid):
    rows = payload["observations"]
    require(payload.get("series_id", fid) == fid, "unexpected FRED API series")
    require(payload["count"] == len(rows) and payload["offset"] == 0, "incomplete FRED API response")
    return [(row["date"], row["value"]) for row in rows]


def series_points(series):
    if series["freq"] == "X":
        dates = series["dates"]
    else:
        dates = [label(series["freq"], series["start"], i) for i in range(len(series["values"]))]
    return dict(zip(dates, series["values"], strict=True))


def number(key, freq, raw):
    value = float(raw)
    require(math.isfinite(value), "non-finite observation")
    if freq == "X" or key.startswith(("unemp", "jolts_")) or key == "unrate":
        require(0 <= value <= 100, "percentage outside 0–100")
    elif key == "usrec":
        require(value in (0, 1), "invalid recession indicator")
    elif key in ("fii10", "tipsLatestDaily", "contrib_ipe", "contrib_software", "gdp_growth"):
        require(-100 <= value <= 100, "rate outside expected range")
    else:
        require(value > 0, "non-positive level")
    return value


def validate_series(key, old, rows, today):
    """A partial, reordered or truncated history cannot displace a good series."""
    freq = old["freq"]
    observed = {}
    prior_date = None
    for day, raw in rows:
        date = dt.date.fromisoformat(day)
        require(day == date.isoformat() and date <= today, "invalid or future date")
        require(not prior_date or date > prior_date, "duplicate or unordered observation")
        prior_date = date
        if freq == "X":
            require(date.day == 1 and date.month in (1, 4, 7, 10), "unexpected survey period")
        if freq in ("Q", "A", "M"):
            step = {"Q": 3, "M": 1, "A": 12}[freq]
            require(date.day == 1 and (date.month - 1) % step == 0, "unexpected period alignment")
            if freq == "Q":
                day = f"{date.year}Q{(date.month - 1) // 3 + 1}"
            else:
                day = day[:7] if freq == "M" else day[:4]
            if day < old["start"]:
                continue
        if raw.strip() in (".", ""):
            continue
        # A survey wave is complete once published, even if its quarter is still open.
        # The date check above still rejects waves labelled with a future quarter.
        require(freq == "X" or period_end(freq, day) <= today, "observation in an unfinished period")
        observed[day] = number(key, freq, raw)

    require(observed, "empty response")
    previous = series_points(old)
    missing = [p for p, v in previous.items() if v is not None and p not in observed]
    require(not missing, f"lost historical observations beginning {missing[:1]}")
    new = {**old, "fetched": today.isoformat()}
    if freq == "X":
        # A fraction accidentally substituted for a percentage still falls in
        # 0..100. Check the overlapping vintage even when the API omits units.
        ratios = [observed[p] / v for p,v in previous.items() if v and observed[p] > 0]
        if len(ratios) >= 3:
            require(.1 < stats.median(ratios) < 10, "survey scale changed")
        new.update(dates=list(observed), values=list(observed.values()))
    else:
        latest = next(reversed(observed))
        values = []
        while (day := label(freq, new["start"], len(values))) <= latest:
            require(day in observed or day in old.get("allowGaps", []), f"unexpected gap at {day}")
            values.append(observed.get(day))
        # Extreme scale errors should not silently rebase levels or growth rates.
        if key in {"oph", "ophnfc", "tfp_bls_annual", "gdp_nom", "gdpc1", "gdi_real", "output_nfb", "hours_nfb", "pay_nfb"} or key.startswith(("va_", "hrs_")):
            for p, val in observed.items():
                if previous.get(p):
                    require(0.5 <= val / previous[p] <= 2, f"unexpected change of scale at {p}")
            for a, b in zip(values, values[1:]):
                if a and b:
                    require(0.25 <= b / a <= 4, "unexpected discontinuity")
        new["values"] = values
    if new["values"] != old["values"]:
        new.pop("updated", None)  # original source timestamp no longer applies
    return new


def daily_point(rows, old, today):
    prior = None
    result = None
    for day, raw in rows:
        d = dt.date.fromisoformat(day)
        require(day == d.isoformat() and d <= today and (prior is None or d > prior), "invalid daily dates")
        prior = d
        if raw.strip() not in (".", ""):
            result = {"date": day, "value": number("tipsLatestDaily", "D", raw)}
    require(result and result["date"] >= old["date"], "missing or older daily rate")
    return result


def status(fid, freq, before, after, checked, last_fetch, prior, error=None):
    """Record successful checks separately from new observations and revisions."""
    previous_period = next(reversed(before), None)
    period = next(reversed(after), None)
    added = [p for p, v in after.items() if v is not None and before.get(p) is None]
    revised = [p for p, v in after.items() if before.get(p) is not None and v != before[p]]

    def latest_value(points, p):
        # For the SF Fed count changes to any component but quote adjusted TFP.
        value = points.get(p)
        return value[4] if isinstance(value, list) else value

    change = dict(period=period, value=latest_value(after, period),
                  previousPeriod=previous_period, previousValue=latest_value(before, previous_period),
                  added=len(added), revised=len(revised))
    if revised:
        p = revised[-1]
        change["latestRevision"] = dict(period=p, old=latest_value(before, p), new=latest_value(after, p))
    stale = not period or (checked - period_end(freq, period)).days > MAX_AGE[freq]
    result = dict(id=fid, status="retained" if error else "ok", checked=str(checked),
                  fetched=last_fetch if error else str(checked), stale=stale, **change)
    if error:
        result["error"] = error
    if added or revised:
        result["lastChange"] = dict(date=str(checked), **change)
    elif prior.get("lastChange"):
        result["lastChange"] = prior["lastChange"]
    return result


def quarter_table(sheet, columns):
    """Strictly match quarterly observations, excluding the blank initial growth row."""
    rows = sheet.iter_rows(values_only=True)
    for i, row in enumerate(rows):
        names = [str(x).strip().lower() for x in row]
        if i >= 40:
            raise ValueError("missing workbook header")
        if names and names[0] == "date":
            break
    else:
        raise ValueError("missing workbook header")
    index = {}
    for name in columns:
        matches = [j for j, n in enumerate(names) if n == name or
                   (name.endswith("_info_processing") and n.startswith(name + "_"))]
        require(len(matches) == 1, f"expected one {name} column")
        index[name] = matches[0]
    result = {}
    for row in rows:
        match = re.fullmatch(r"(\d{4}):Q([1-4])", str(row[0]).strip())
        if not match:
            continue
        q = qindex(match[0])
        if q == qindex("1947Q1"):
            continue
        require(q not in result, f"duplicate quarter {qlabel(q)}")
        values = {name: row[j] for name, j in index.items()}
        require(all(type(v) in (float, int) and math.isfinite(v) for v in values.values()),
                f"missing or invalid value in {qlabel(q)}")
        result[q] = values
    return result


def sf_vintage(workbook, old, today):
    """Compute every SF Fed field from one complete, validated workbook."""
    sheets = {ws.title.strip().lower(): ws for ws in workbook.worksheets}
    quarterly = quarter_table(sheets["quarterly"], ("dlp", "dk", "dhours", "dlq", "alpha", "dtfp", "dutil", "dtfp_util"))
    capital = quarter_table(sheets["capital-input-details"],
                            ("dk_info_processing", "dk_software", "wgt_info_processing", "wgt_software"))
    last = max(quarterly)
    require(last >= qindex(old["quarters"][-1][0]), "older SF Fed quarter")
    require(period_end("Q", qlabel(last)) <= today, "unexpected SF Fed quarter")
    require(set(quarterly) == set(range(qindex("1947Q2"), last + 1)) == set(capital), "incomplete SF Fed history")
    readme = " ".join(str(c) for row in sheets["readme"].iter_rows(max_row=30, values_only=True) for c in row)
    vintage = re.search(r"Produced on\s+([A-Za-z]+ \d{1,2},? \d{4})", readme)
    require(vintage, "missing SF Fed production date")

    def parse_date(text):
        return dt.datetime.strptime(text.replace(",", ""), "%B %d %Y").date()

    produced = parse_date(vintage[1])
    prev = re.search(r"updated ([A-Za-z]+ \d{1,2},? \d{4})", old.get("vintage", ""))
    require(period_end("Q", qlabel(last)) <= produced <= today and (not prev or produced >= parse_date(prev[1])),
            "inconsistent SF Fed vintage date")
    components = []
    for i in sorted(quarterly):
        row, k = quarterly[i], capital[i]
        a, hours = row["alpha"], row["dhours"]
        require(0 < a < 1 and all(0 <= k[w] <= 1 for w in ("wgt_info_processing", "wgt_software")),
                "invalid SF Fed capital shares")
        cap = a * (row["dk"] - hours)
        labor = (1 - a) * row["dlq"]
        it = a * sum(k["wgt_" + col] * (k["dk_" + col] - hours) for col in ("info_processing", "software"))
        require(abs(row["dtfp"] - row["dutil"] - row["dtfp_util"]) < 0.02 and
                abs(row["dlp"] - cap - labor - row["dtfp"]) < 0.02, f"growth accounting failed at {qlabel(i)}")
        values = [row["dlp"], cap, labor, row["dutil"], row["dtfp_util"], it]
        require(all(abs(v) <= 100 for v in values), f"extreme component at {qlabel(i)}")
        components.append([qlabel(i)] + [round(v, 3) for v in values])

    def interval(start, end=last, field="dtfp_util"):
        return [quarterly[i][field] for i in range(start + 1, end + 1)]

    base = interval(qindex("2003Q4"), qindex("2019Q4"))
    current = interval(qindex("2023Q4"))
    eras = [("1984–95", "1983Q4", "1995Q4"), ("1996–2003", "1995Q4", "2003Q4"),
            ("2004–19", "2003Q4", "2019Q4"), ("Since end-2023", "2023Q4", "latest")]
    return {
        "source": "file", "fetched": str(today),
        "vintage": f"SF Fed quarterly TFP file, updated {vintage[1]} (data through {qlabel(last)})",
        "quarters": [[qlabel(i)] + [round(quarterly[i][k], 2) for k in ("dlp", "dtfp", "dutil", "dtfp_util")]
                     for i in range(last - 5, last + 1)],
        "fourQ": {"tfp": round(stats.mean(interval(last - 4, field="dtfp")), 2),
                  "utilAdj": round(stats.mean(interval(last - 4)), 2)},
        "fourQNote": None,
        "periods": [[name, a, b, round(stats.mean(interval(qindex(a), last if b == "latest" else qindex(b))), 1), None]
                    for name, a, b in eras],
        "periodsNote": f"Average quarterly utilization-adjusted TFP growth through {qlabel(last)}, annualized.",
        "sinceEnd2023": {"utilAdj": round(stats.mean(current), 1),
                         "method": f"average of SF Fed quarterly utilization-adjusted TFP growth, 2024Q1–{qlabel(last)}"},
        "noise": {"avg0419": round(stats.mean(base), 3), "sdQ0419": round(stats.pstdev(base), 3),
                  "nSince2023": len(current), "since2023Exact": round(stats.mean(current), 3)},
        "components": components,
        "componentsCols": ["quarter", "labor productivity (business output)", "capital deepening", "labor quality",
                           "utilization", "underlying efficiency",
                           "of which IT capital deepening (info-processing equipment + software)"],
    }


def metadata(fid):
    """Frequency, unit family and seasonal treatment used by the AI tracker."""
    if fid.startswith('RPSGENAI'):
        return ('Quarterly', 'Percent', 'Not Seasonally Adjusted')
    if fid.startswith('RVA') or fid in ('Y034RX1Q020SBEA', 'B985RX1Q020SBEA'):
        return ('Quarterly', r'Billions of Chained [0-9]{4} Dollars', 'Seasonally Adjusted Annual Rate')
    if fid.startswith('CES') and fid.endswith('16'):
        return ('Monthly', r'Index [0-9]{4}=100', 'Seasonally Adjusted')
    if fid in ('OPHNFB', 'PRS88003093', 'OUTNFB', 'HOANBS', 'COMPRNFB'):
        return ('Quarterly', r'Index [0-9]{4}=100', 'Seasonally Adjusted')


def table_rows(raw, fid, *, verify_metadata=False):
    """Read the published FRED Table Data document, including long series."""
    page = raw.decode("utf-8-sig")
    field = r'<th\b[^>]*>\s*%s\s*</th>\s*<td\b[^>]*>\s*([^<]*?)\s*</td>'
    ident = re.search(field % "Series ID", page)
    require(ident and ident[1] == fid, "wrong FRED table series")
    expected = metadata(fid) if verify_metadata else None
    if expected:
        for title, pattern in zip(("Frequency","Units","Seasonal Adjustment"), expected):
            hit = re.search(field % title, page)
            require(hit and re.fullmatch(pattern,hit[1]), f"changed or missing {title} for {fid}")
    dates = re.search(field % "Date Range", page)
    table = re.search(r'<table\b[^>]*id="data-table-observations"[^>]*>(.*?)</table>', page, re.S)
    require(table and dates, "missing FRED observation table")
    rows = re.findall(field % r'(\d{4}-\d{2}-\d{2})', table[1])
    more = re.search(r'<div id="extra-rows">([^<]*)</div>', page)
    if more and more[1].strip():
        for record in more[1].strip().split("#"):
            if record.strip():
                day, value = record.strip().split("|")
                rows.append((day, value))
    require(rows and dates[1] == rows[0][0] + " to " + rows[-1][0], "incomplete FRED table range")
    return rows

