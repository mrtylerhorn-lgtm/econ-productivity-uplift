"""Direct releases supplement the OECD/BIS histories for The Big Economies.

Each calculation uses a single vintage and matching calendar endpoints. Output
contains only public observations and computed indicators, starting in 2015.
"""
from __future__ import annotations

import calendar
import json
import math
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from intake import table_rows

OUT = Path(__file__).resolve().parents[1] / "data" / "vitals_extra.json"
ONS = "https://www.ons.gov.uk/employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms"
CANADA = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401"
CAN_DATA = ("https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorByReferencePeriodRange"
            "?vectorIds={vector}&startRefPeriod=2014-01-01&endReferencePeriod=")
CAN_VECTORS = {
    "core": (41691233, "Core CPI", "All items excluding food and energy."),
    "food": (41690974, "Food prices", "Food purchased from stores and restaurants."),
    "energy": (41691239, "Energy prices", "Energy products, including gasoline, electricity, fuel oil and natural gas."),
    "serv": (41691230, "Services prices", "Consumer services component of the Canadian CPI."),
}
ONS_CPI = "https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7bt/mm23"
RBI = "https://www.rbi.org.in/"
FRED = "https://fred.stlouisfed.org/"
SHUTDOWN_GAPS = ("CPIAUCNS", "CPILFENS", "CPIUFDNS", "CPIENGNS", "CUUR0000SAS", "CPIAUCSL", "CPILFESL", "UNRATE")
BLS, BEA, FED = "U.S. BLS via FRED", "U.S. BEA via FRED", "Federal Reserve via FRED"

# key, series, operation, short name, definition, issuer.
US = (
    ("cpi", "CPIAUCNS", "annual", "Consumer prices",
     "All urban consumers, U.S. city average. Change from a year earlier, unadjusted.", BLS),
    ("core", "CPILFENS", "annual", "Core CPI",
     "U.S. CPI excluding food and energy. Change from a year earlier, unadjusted.", BLS),
    ("food", "CPIUFDNS", "annual", "Food prices",
     "Food at home and away from home. U.S. city average, change from a year earlier, unadjusted.", BLS),
    ("energy", "CPIENGNS", "annual", "Energy prices",
     "Energy commodities and services. U.S. city average, change from a year earlier, unadjusted.", BLS),
    ("serv", "CUUR0000SAS", "annual", "Services prices",
     "All services including energy services. U.S. city average, change from a year earlier, unadjusted.", BLS),
    ("cpi3", "CPIAUCSL", "pace", "CPI, 3-month pace",
     "Annualized change over three months in the seasonally adjusted CPI.", BLS),
    ("core3", "CPILFESL", "pace", "Core CPI, 3-month pace",
     "Annualized change over three months in seasonally adjusted CPI excluding food and energy.", BLS),
    ("pce", "PCEPI", "annual", "PCE inflation",
     "Personal consumption expenditures price index. Change from a year earlier.", BEA),
    ("pce_core", "PCEPILFE", "annual", "Core PCE inflation",
     "PCE prices excluding food and energy. Change from a year earlier.", BEA),
    ("pce3", "PCEPI", "pace", "PCE, 3-month pace",
     "Annualized change over three months in seasonally adjusted PCE prices.", BEA),
    ("pce_core3", "PCEPILFE", "pace", "Core PCE, 3-month pace",
     "Annualized change over three months in seasonally adjusted PCE prices excluding food and energy.", BEA),
    ("payrolls", "PAYEMS", "difference", "Payroll change",
     "Monthly change in nonfarm payroll jobs, in thousands, seasonally adjusted.", BLS),
    ("earn_yy", "CES0500000003", "annual", "Hourly earnings",
     "Annual change in average hourly earnings for all private nonfarm employees, seasonally adjusted.", BLS),
    ("unemp", "UNRATE", "level", "Unemployment",
     "Percentage of the civilian labor force aged 16 and older without work and seeking jobs or on temporary layoff, seasonally adjusted.", BLS),
    ("y2", "GS2", "level", "2-year Treasury yield",
     "Monthly average of business-day U.S. Treasury constant-maturity yields.", FED),
    ("y10", "GS10", "level", "10-year Treasury yield",
     "Monthly average of business-day U.S. Treasury constant-maturity yields.", FED),
    ("productivity", "OPHNFB", "annual", "Output per hour",
     "Nonfarm business output per hour worked. Change over four quarters, seasonally adjusted.", BLS),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(url):
    for attempt in range(2):
        # The RBI homepage sometimes returns an upstream error at its site root.
        address = RBI + "home.aspx" if url == RBI and attempt else url
        request = urllib.request.Request(address, headers={
            "User-Agent": "The Imbalance Economic Vitals (+https://theimbalance.net/g20/)"})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                body = response.read(2_000_001)
                require(0 < len(body) <= 2_000_000, "invalid response size")
                return body
        except OSError as exc:
            if attempt or (isinstance(exc, urllib.error.HTTPError) and exc.code < 500):
                raise
            time.sleep(1)


def shift(period, n):
    y, m = divmod(int(period[:4]) * 12 + int(period[5:]) - 1 + n, 12)
    return f"{y:04d}-{m+1:02d}"


def end(period):
    if len(period) == 10:
        return date.fromisoformat(period)
    m = int(period[6]) * 3 if "-Q" in period else int(period[5:])
    y = int(period[:4])
    return date(y, m, calendar.monthrange(y, m)[1])


def validate(raw, sid, today):
    """Demand a continuous calendar, including explicit blanks for the shutdown."""
    step = 3 if sid == "OPHNFB" else 1
    expected = "2014-01"
    values = {}
    for day, value in raw:
        if day < "2014-01-01":
            require(expected == "2014-01", "out-of-order observation")
            continue
        require(day == expected + "-01", f"missing or duplicated {expected}")
        period = expected
        expected = shift(period, step)
        require(end(shift(period, step - 1)) <= today, "partial period")
        if str(value).strip() in (".", ""):
            require(sid in SHUTDOWN_GAPS and period == "2025-10", "unexpected missing observation")
            continue
        x = float(value)
        require(math.isfinite(x), "non-finite observation")
        if sid in ("GS2", "GS10"):
            require(-10 < x < 50, "invalid Treasury yield")
        elif sid in ("UNRATE", "MGSX"):
            require(0 <= x <= 100, "invalid jobless rate")
        else:
            prior = values.get(shift(period, -step))
            require(x > 0 and (not prior or 0.5 < x/prior < 2), "invalid series level")
        values[period] = x
    require(values and max(values) >= "2025-01", "short vintage")
    return values


def fred(raw, sid, today):
    page = raw.decode("utf-8-sig")
    def header(label):
        hit = re.search(r"<th[^>]*>\s*" + label + r"\s*</th>\s*<td[^>]*>\s*([^<]+?)\s*</td>", page)
        require(hit, f"missing {label}")
        return hit[1]
    require(header("Frequency") == ("Quarterly" if sid == "OPHNFB" else "Monthly"), "frequency changed")
    unit = {"PAYEMS": "Thousands of Persons", "CES0500000003": "Dollars per Hour",
            "GS2": "Percent", "GS10": "Percent", "UNRATE": "Percent"}.get(sid)
    require(header("Units") == unit if unit else header("Units").startswith("Index "), "unit changed")
    adjusted = "Not Seasonally Adjusted" if sid in ("CPIAUCNS", "CPILFENS", "CPIUFDNS", "CPIENGNS", "CUUR0000SAS", "GS2", "GS10") else "Seasonally Adjusted"
    require(header("Seasonal Adjustment") == adjusted, "seasonal adjustment changed")
    return validate(table_rows(raw, sid), sid, today)


def ons(raw, today):
    payload = json.loads(raw)
    meta = payload["description"]
    require(meta["cdid"] == "MGSX" and meta["datasetId"] == "LMS" and meta["unit"] == "%"
            and meta["monthLabelStyle"] == "three month average", "unexpected ONS measure")
    require(meta["date"] == payload["months"][-1]["date"], "partial ONS response")
    rows = ((datetime.strptime(r["date"], "%Y %b").date().isoformat(), r["value"]) for r in payload["months"])
    return validate(rows, "MGSX", today)


def uk_cpi(raw, today):
    payload = json.loads(raw)
    meta = payload["description"]
    require(meta["cdid"] == "D7BT" and meta["datasetId"] == "MM23"
            and meta["title"].startswith("CPI INDEX 00: ALL ITEMS ")
            and meta["unit"] == "Index, base year = 100", "unexpected UK inflation index")
    require(meta["date"] == payload["months"][-1]["date"], "partial ONS response")
    rows = ((datetime.strptime(r["date"], "%Y %b").date().isoformat(), r["value"]) for r in payload["months"])
    return validate(rows, "D7BT", today)


def canada(raw, today, vector=41691233):
    item, = json.loads(raw)
    info = item["object"]
    require(item["status"] == "SUCCESS" and info["productId"] == 18100004
            and info["vectorId"] == vector and info.get("responseStatusCode", 0) == 0, "wrong Statistics Canada vector")
    points = info["vectorDataPoint"]
    require(all(r["frequencyCode"] == 6 and r["scalarFactorCode"] == 0 and r.get("statusCode", 0) == 0
                and type(r.get("value")) in (float, int) for r in points), "Canadian units changed")
    return validate(((r["refPer"], r["value"]) for r in points), str(vector), today)


def india(raw, today):
    # This is the current quote, separate from dated policy decisions. A recent
    # date elsewhere on the live page guards against stale cached homepages.
    page = raw.decode("utf-8-sig")
    rates = re.findall(r"<th[^>]*>\s*Policy Repo Rate\s*</th>\s*<td[^>]*>\s*:\s*(\d+(?:\.\d+)?)%\s*</td>", page)
    require(len(rates) == 1 and 0 < float(rates[0]) < 30, "unrecognized RBI policy rate")
    stamps = re.findall(r"As at [\d.]+(?:pm|am) of ([A-Za-z]+ \d{1,2}, \d{4})", page, re.I)
    require(any(0 <= (today - datetime.strptime(x, "%B %d, %Y").date()).days <= 10 for x in stamps),
            "RBI page has no recent date")
    return {today.isoformat(): float(rates[0])}


def ecb(raw, today):
    """Recent daily ECB deposit facility rates, already in force on each date."""
    page = raw.decode("utf-8-sig")
    for label, wanted in (("Frequency", "Daily, 7-Day"), ("Units", "Percent")):
        hit = re.search(r"<th[^>]*>\s*" + label + r"\s*</th>\s*<td[^>]*>\s*([^<]+?)\s*</td>", page)
        require(hit and hit[1] == wanted, f"ECB {label.lower()} changed")
    recent = {}
    for day, value in table_rows(raw, "ECBDFR"):
        age = (today - date.fromisoformat(day)).days
        if 0 <= age <= 45 and str(value).strip() not in (".", ""):
            x = float(value)
            require(math.isfinite(x) and -5 < x < 30, "invalid ECB deposit rate")
            recent[day] = x
    require(recent, "no recent ECB deposit rate")
    return recent


def calculate(values, transform, freq="M"):
    result = {}
    for p, x in values.items():
        if p < "2015":
            continue
        label = f"{p[:4]}-Q{(int(p[5:])-1)//3+1}" if freq == "Q" else p
        if transform == "level":
            value = x
        else:
            lag = {"annual": 12, "pace": 3, "difference": 1}[transform]
            base = values.get(shift(p, -lag))
            if base is None:
                continue
            value = x-base if transform == "difference" else 100*((x/base)**(12//lag)-1)
        result[label] = round(value, 4)
    return result


def collect(previous, today, reader=read):
    raw, failures = {}, {}
    urls = {row[1]: FRED+"data/"+row[1] for row in US}
    urls.update(MGSX=ONS+"/data", D7BT=ONS_CPI+"/data", RBI=RBI, ECBDFR=FRED+"data/ECBDFR")
    # Separate requests avoid silently moving a value to another series if
    # Statistics Canada changes response order or drops an individual vector.
    for vector, *_ in CAN_VECTORS.values():
        urls[str(vector)] = CAN_DATA.format(vector=vector) + today.isoformat()
    def fetch(sid):
        try:
            body = reader(urls[sid])
            if sid.isdecimal():
                return canada(body, today, int(sid))
            parser = {"D7BT": uk_cpi, "RBI": india, "MGSX": ons, "ECBDFR": ecb}.get(sid)
            return parser(body, today) if parser else fred(body, sid, today)
        finally:
            if reader is read:
                time.sleep(.25)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {sid: pool.submit(fetch, sid) for sid in urls}
        for sid, job in jobs.items():
            try:
                raw[sid] = job.result()
            except Exception as e:
                failures[sid] = type(e).__name__

    series, problems = {}, [f"{sid} unavailable ({why})" for sid, why in failures.items()]
    def publish(country, key, label, desc, source, url, transform, values, freq="M", unit="%"):
        old = previous.get("series", {}).get(country, {}).get(key, {})
        history = old.get("data", {})
        if freq == "D" and values:
            # The bank only quotes a current rate. Accumulate true observations
            # without interpolating periods when no successful check took place.
            if history and max(values) < max(history):
                problems.append(f"{country}.{key} previous check is newer")
                values = {}
            else:
                values = {**history, **values}
        if not values or not history.keys() <= values.keys() or max(values) < max(history, default=""):
            if values:
                problems.append(f"{country}.{key} lost observations")
            if not history:
                return
            record = {**old, "status": "cached"}
        else:
            record = dict(label=label, description=desc, source=source, url=url, transform=transform,
                          unit=unit, freq=freq, data=values, latest=max(values), status="ok", verified=str(today))
        # ONS dates are centered in a three-month window. Publication follows the last month.
        stale_days = 110 if country == "GBR" else {"M": 85, "Q": 170, "D": 7}[freq]
        record["stale"] = (today - end(record["latest"])).days > stale_days
        series.setdefault(country, {})[key] = record

    for key, sid, how, label, desc, source in US:
        freq = "Q" if sid == "OPHNFB" else "M"
        values = calculate(raw.get(sid, {}), how, freq)
        publish("USA", key, label, desc, source, FRED+"series/"+sid, how, values, freq,
                "k" if key == "payrolls" else "%")
    short = raw.get("GS2", {})
    spread = {p: round(x-short[p], 4) for p, x in raw.get("GS10", {}).items() if p >= "2015" and p in short}
    publish("USA", "spread", "10-year less 2-year yield", "Monthly average yield on 10-year Treasuries minus the 2-year average, in percentage points.",
            FED, FRED+"graph/?id=GS10,GS2", "spread", spread, unit="pp")
    publish("GBR", "unemp", "Unemployment",
            "UK Labour Force Survey, ages 16 and over. Seasonally adjusted three-month estimates dated by the middle month.",
            "UK Office for National Statistics", ONS, "level", calculate(raw.get("MGSX", {}), "level"))
    for key, (vector, label, note) in CAN_VECTORS.items():
        values = calculate(raw.get(str(vector), {}), "annual")
        publish("CAN", key, label, note+" Change from a year earlier, unadjusted.",
                "Statistics Canada", CANADA, "annual", values)
    from price_pace import _pace
    for country, sid, key, label, provider, url in (
        ("CAN", str(CAN_VECTORS["core"][0]), "core3", "CPI ex food and energy", "Statistics Canada", CANADA),
        ("GBR", "D7BT", "cpi3", "CPI", "UK Office for National Statistics", ONS_CPI)):
        index = raw.get(sid, {})
        rates = _pace(index, calculate(index, "annual"), today)
        publish(country, key, label+", 3-month pace",
                "Annualized price change over three months. We estimate seasonality by removing "
                "the median gap between that pace and annual inflation in the same calendar months "
                "over the previous six years, in log terms. At least five matches are required.",
                provider, url, "estimated_pace", rates)
    publish("IND", "policy", "Policy repo rate", "Reserve Bank of India policy repo rate, dated when observed on the bank’s website.",
            "Reserve Bank of India", RBI, "level", raw.get("RBI", {}), freq="D")
    publish("EU", "policy", "ECB deposit facility rate", "European Central Bank deposit facility rate in force on each date.",
            "European Central Bank via FRED", FRED+"series/ECBDFR", "level", raw.get("ECBDFR", {}), freq="D")
    return dict(checked=str(today), series=series, problems=problems)


def refresh():
    today = datetime.now(timezone.utc).date()
    previous = json.loads(OUT.read_text()) if OUT.exists() else {}
    result = collect(previous, today)
    if not result["series"]:
        raise ValueError("No usable supplemental series")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temp = OUT.with_suffix(".tmp")
    temp.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False, ensure_ascii=False)+"\n")
    temp.replace(OUT)
    print("Economic supplements", {c: len(items) for c, items in result["series"].items()}, result["problems"])
    return result


if __name__ == "__main__":
    refresh()
