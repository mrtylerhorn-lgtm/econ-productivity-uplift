"""China customs gold trade in US dollars. Standard-library only.

fetch(previous) preserves historical windows and updates the last annual
release and both monthly feeds. Pass the saved gold object, if available.
Use --full on the CLI to rebuild annual history from UN Comtrade.
"""
from datetime import date
from decimal import Decimal
from pathlib import Path
from html import unescape
import concurrent.futures
import re
import json
import sys
import time
from urllib.request import Request, urlopen

CODES = ("710812", "710813")
COMTRADE = ("https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
            "reporterCode=156&period={}&cmdCode=7108%2C710811%2C710812%2C710813%2C710820&partnerCode=0")
HS = "https://hsguilei.com/hs/{}0000"
GT = "https://www.gtradedata.com/report/{}00.html"


def _check(condition, message):
    if not condition:
        raise ValueError("China gold: " + message)


def _read(url):
    req = Request(url, headers={"User-Agent": "TheImbalance/1.0 (+https://theimbalance.net/)"})
    for attempt in range(2):
        try:
            with urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8")
        except OSError as exc:
            if attempt or getattr(exc, "code", 500) < 500:
                raise
            time.sleep(1)


def _annual(raw, year):
    obj = json.loads(raw)
    _check(not obj.get("error") and len(obj["data"]) == obj["count"], "unexpected Comtrade response")
    if not obj["data"]:
        return None
    obs = {}
    for r in obj["data"]:
        if r["flowCode"] not in ("M","X"):
            continue  # RM is already included in M
        key = (r["flowCode"], r["cmdCode"])
        _check(key not in obs and r["reporterCode"] == 156 and r["period"] == str(year)
               and r["freqCode"] == "A" and r["typeCode"] == "C" and r["partnerCode"] == 0
               and r["partner2Code"] == 0 and r["motCode"] == 0 and r["customsCode"] == "C00"
               and r["classificationSearchCode"] == "HS", "unmatched Comtrade series")
        val = r["primaryValue"]
        _check(isinstance(val, (int,float)) and 0 <= val < 1e12, "invalid annual value")
        obs[key] = val
    out = {}
    for flow, name in (("M","imports"), ("X","exports")):
        _check(all((flow, k) in obs for k in (*CODES, "7108")), "incomplete year")
        total = sum(obs[flow,k] for k in CODES)
        _check(0 < total <= obs[flow,"7108"]+2, "HS components exceed heading")
        out[name] = round(total)
    return out


def _clean(raw):
    return " ".join(unescape(re.sub("<[^>]+>", " ", raw)).split())


def _usd(amount, scale):
    return round(Decimal(amount.replace(",","")) * {"亿":100000000, "万":10000, "":1}[scale])


def _period(year, month):
    key = date(int(year), int(month), 1)
    _check(key <= date.today() and key.year >= 2015, "invalid month")
    return key.isoformat()[:7]


def _hs(raw, code):
    """Read explicitly scaled month cells. 亿 means 100 million US dollars."""
    page = _clean(raw)
    _check(code+"0000" in page and "非货币用" in page, "wrong HS page")
    cells = {}
    for flow, name in (("进口","imports"),("出口","exports")):
        marker = flow+" 月份 金额(万美元) 环比"
        section = page.split(marker,1)[1].split("TOP 10",1)[0].split("月份 金额",1)[0]
        obs = re.findall(r"(\d{4})年(\d{1,2})月 ([\d,.]+)(亿|万)(?= )", section)
        _check(len(obs) == 12, "incomplete 12-month values for "+code)
        values = {_period(y,m): _usd(a,s) for y,m,a,s in obs}
        _check(len(values)==12, "duplicate month")
        headline = re.search(flow+r"总额 ([\d,.]+)(亿|万) 美元", page)
        _check(headline and abs(sum(values.values()) - _usd(*headline.groups())) <= 7_000_000,
               "monthly values fail rounded annual check")
        for month, value in values.items():
            cells.setdefault(month,{})[name] = value
    return cells


def _gt(raw, code):
    page = _clean(raw)
    _check("HS Code "+code+"00" in page and "非货币" in page, "wrong GTradeData product")
    cells = {}
    for flow,name in (("进口","imports"),("出口","exports")):
        m = re.search(r"中国"+flow+r" · (\d{4})年(\d{1,2})月 [^·]{0,140}?"+flow+r"金额 ([\d,.]+) 美元",page)
        _check(m, "missing GTradeData trade direction")
        cells.setdefault(_period(m[1],m[2]),{})[name] = _usd(m[3], "")
    return cells


def _monthly(a,b):
    result = {}
    for month in sorted(a.keys() & b.keys()):
        if set(a[month]) == set(b[month]) == {"imports","exports"}:
            row = {f:a[month][f]+b[month][f] for f in ("imports","exports")}
            _check(all(0 < v < 150_000_000_000 for v in row.values()), "unexpected monthly scale")
            result[month] = row
    _check(result,"no matching periods")
    return result


CD = "https://chinadata.live/china-trade/hs/{}/"
CD_URLS = [CD.format(code) + suffix for code in CODES for suffix in ("", "?flow=import")]


def _history(raw, code, flow):
    """Public chart data, all partners. Never infer a zero from a missing cell."""
    payload = raw.split('id="hs-runtime-bootstrap">',1)[1].split('</script>',1)[0]
    b = json.loads(payload)
    _check(b["success"] and b["hs_code"] == code and b["flow"] == flow
           and b["period"] == "all" and b["value_scope"] == "all_partners"
           and b["coverage"]["source_scope_complete"] and not b["suppressed_values"],
           "wrong or incomplete ChinaData series")
    values = {}
    for row in b["monthly"]:
        k = row["month"]
        _check(k not in values and k == _period(*k.split("-")), "invalid ChinaData month")
        _check(row["observation_status"] == "observed" and type(row["value_usd"]) is int
               and row["value_usd"] >= 0, "unobserved ChinaData value")
        values[k] = row["value_usd"]
    _check(sum(values.values()) == b["coverage"]["total_value_usd"], "ChinaData sum")
    return values


def backfill(snapshot, read=_read):
    """Fill only pre-window months. Annual Comtrade vintages may differ."""
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        pages = list(pool.map(read, CD_URLS))
    parts = []
    for i, code in enumerate(CODES):
        x = _history(pages[2*i], code, "export")
        m = _history(pages[2*i+1], code, "import")
        parts.append({k: {"imports":m[k], "exports":x[k]} for k in x.keys() & m.keys()})
    monthly = _monthly(*parts)
    keys = [f"{2015+i//12}-{1+i%12:02}" for i in range(129)]  # Jan 2015 through Sep 2025
    _check(set(keys) <= monthly.keys(), "missing ChinaData history")
    for key in keys:
        if key not in snapshot["monthly"] or snapshot["via"].get(key) == "CD":
            snapshot["monthly"][key] = monthly[key]
            snapshot["via"][key] = "CD"
    for field in ("monthly","via"):
        snapshot[field] = dict(sorted(snapshot[field].items()))
    return snapshot


def fetch(previous=None, *, full=False, read=_read):
    """Return observed years and months at their original frequencies."""
    if previous is None:
        cache = Path(__file__).with_name("gold.json")
        if cache.exists():
            previous = json.loads(cache.read_text(encoding="utf-8"))
    previous = previous or {}
    if previous:
        _check(previous.get("codes") == list(CODES) and previous["unit"] == "USD","incompatible snapshot")
    annual = dict(previous.get("annual",{}))
    monthly = dict(previous.get("monthly",{}))
    via = dict(previous.get("via",{}))
    now = date.today()
    issues = []
    latest = int(max(annual)) if annual else 2015
    for year in range(2015 if full else latest, now.year):
        try:
            row = _annual(read(COMTRADE.format(year)),year)
            if row:
                annual[str(year)] = row
            elif str(year) in annual:
                issues.append(f"Comtrade {year} missing")
        except (OSError,ValueError,KeyError,TypeError) as exc:
            issues.append(f"Comtrade {year} {type(exc).__name__}")
            break
    _check(annual, "no annual observations")
    if not previous.get("annual"):
        _check(all(str(year) in annual for year in range(2015, now.year-1)),
               "incomplete annual bootstrap")
    fresh = {}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        pages = {(tag,c):pool.submit(read,url.format(c))
                 for tag,url in (("HS", HS), ("GT", GT)) for c in CODES}
        for tag, parser in (("HS",_hs),("GT",_gt)):
            try:
                parts = [parser(pages[tag,c].result(), c) for c in CODES]
                fresh[tag] = _monthly(*parts)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                issues.append(tag+" "+type(exc).__name__)
    _check(fresh,"neither monthly release was usable")
    # A full-dollar GTradeData observation takes precedence over rounded HS cells.
    for tag, block in fresh.items():
        for key, vals in block.items():
            if key in monthly:
                _check(all(abs(monthly[key][k]-v) <= max(3e6,0.08*v) for k,v in vals.items()),
                       "large monthly discrepancy "+key)
            if tag=="HS" and via.get(key)=="GT":
                continue
            monthly[key] = vals
            via[key] = tag
    result = {"unit":"USD","codes":list(CODES),
            "vintages":"Monthly sources change in October 2025. Monthly sums can differ from annual UN Comtrade. No reconciliation or interpolation.",
            "scope":"China trade with the world in unwrought and semi-manufactured non-monetary gold. Excludes powder, monetary gold, ores and jewellery.",
            "sources":{"annual":"UN Comtrade","CD":"ChinaData (monthly all partners, before Oct 2025)","HS":"HS GuiLei (rounded)","GT":"GTradeData"},
            "urls":{"annual": COMTRADE.format(max(annual)), "CD":CD_URLS, "HS":[HS.format(c) for c in CODES],
                    "GT":[GT.format(c) for c in CODES]},
            "checked":now.isoformat(),"warnings":issues,
            "annual":dict(sorted(annual.items())),"monthly":dict(sorted(monthly.items())),
            "via":dict(sorted(via.items()))}
    if full or "2015-01" not in monthly:
        try:
            result = backfill(result, read)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            issues.append("ChinaData " + type(exc).__name__)
    return result


if __name__ == "__main__":
    path = Path(__file__).with_name("gold.json")
    result = fetch(full="--full" in sys.argv)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    tmp.replace(path)
    print("Gold through", max(result["annual"]),max(result["monthly"]),result["warnings"])
