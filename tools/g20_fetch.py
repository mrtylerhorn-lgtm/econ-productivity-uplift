"""G20 vitals: download the official series for every G20 member and the EU into data/g20.json.

Sources (all official, no keys):
  OECD  Quarterly real GDP growth, G20 countries   OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20
  OECD  G20 consumer price indices, all items      OECD.SDD.TPS,DSD_G20_PRICES@DF_G20_PRICES
  OECD  Monthly unemployment rates (OECD members)  OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M
  OECD  Financial market indicators: 10-year govt bond yields, share prices   OECD.SDD.STES,DSD_STES@DF_FINMARK
  BIS   Central bank policy rates                   WS_CBPOL
  BIS   US dollar exchange rates (daily)            WS_XRU

Fail-soft: if a source can't be read, last run's series for that source are kept and the problem is listed
under "problems". Never fails the workflow.
"""
import csv, io, json, os, time, urllib.request, urllib.error
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "g20.json")
UA = {"User-Agent": "theimbalance.net G20 vitals (tyler@theimbalance.net)", "Accept": "text/csv,*/*"}
today = date.today()

# code: (name, OECD area, OECD CPI area, OECD 10y area, BIS area, currency, BIS policy area)
C = {
    "ARG": ("Argentina", "ARG", "ARG", "ARG", "AR", "ARS", "AR"),
    "AUS": ("Australia", "AUS", "AUS", "AUS", "AU", "AUD", "AU"),
    "BRA": ("Brazil", "BRA", "BRA", "BRA", "BR", "BRL", "BR"),
    "CAN": ("Canada", "CAN", "CAN", "CAN", "CA", "CAD", "CA"),
    "CHN": ("China", "CHN", "CHN", "CHN", "CN", "CNY", "CN"),
    "FRA": ("France", "FRA", "FRA", "FRA", "XM", "EUR", "XM"),
    "DEU": ("Germany", "DEU", "DEU", "DEU", "XM", "EUR", "XM"),
    "IND": ("India", "IND", "IND", "IND", "IN", "INR", "IN"),
    "IDN": ("Indonesia", "IDN", "IDN", "IDN", "ID", "IDR", "ID"),
    "ITA": ("Italy", "ITA", "ITA", "ITA", "XM", "EUR", "XM"),
    "JPN": ("Japan", "JPN", "JPN", "JPN", "JP", "JPY", "JP"),
    "KOR": ("South Korea", "KOR", "KOR", "KOR", "KR", "KRW", "KR"),
    "MEX": ("Mexico", "MEX", "MEX", "MEX", "MX", "MXN", "MX"),
    "RUS": ("Russia", "RUS", "RUS", "RUS", "RU", "RUB", "RU"),
    "SAU": ("Saudi Arabia", "SAU", "SAU", "SAU", "SA", "SAR", "SA"),
    "ZAF": ("South Africa", "ZAF", "ZAF", "ZAF", "ZA", "ZAR", "ZA"),
    "TUR": ("Türkiye", "TUR", "TUR", "TUR", "TR", "TRY", "TR"),
    "GBR": ("United Kingdom", "GBR", "GBR", "GBR", "GB", "GBP", "GB"),
    "USA": ("United States", "USA", "USA", "USA", "US", "USD", "US"),
    "EU":  ("European Union", "EU", "EU27_2020", "EA20", "XM", "EUR", "XM"),
}

def get_csv(url, tries=4):
    for k in range(tries):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read().decode("utf-8", "replace")
            return list(csv.DictReader(io.StringIO(raw)))
        except (urllib.error.URLError, TimeoutError) as e:
            if k == tries - 1: raise
            time.sleep((10, 30, 60)[min(k, 2)])

def num(v):
    try:
        x = float(v)
        return round(x, 4) if x == x and abs(x) != float("inf") else None   # drop NaN and infinities
    except (TypeError, ValueError): return None

def collect(rows, area_key, want, keep_areas):
    """rows -> {area: {period: value}} for rows matching every (column, value) in want."""
    out = {}
    for r in rows:
        if any(r.get(k) != v for k, v in want.items()): continue
        a = r.get(area_key)
        if a not in keep_areas: continue
        v = num(r.get("OBS_VALUE"))
        if v is None: continue
        out.setdefault(a, {})[r["TIME_PERIOD"]] = v
    return {a: dict(sorted(s.items())) for a, s in out.items()}

try: prev = json.load(open(OUT))
except Exception: prev = {}
S = prev.get("series", {})
problems = []
OECD = "https://sdmx.oecd.org/public/rest/data/"
areas_o = {v[1] for v in C.values()}; areas_cpi = {v[2] for v in C.values()}; areas_10 = {v[3] for v in C.values()}
areas_b = sorted({v[4] for v in C.values()} | {v[6] for v in C.values()})

def source(name, fn):
    try:
        got = fn()
        if not got: raise ValueError("no matching series")
        S[name] = got
    except Exception as e:
        problems.append(f"{name}: not updated ({e})")
    time.sleep(2)

def gdp():
    rows = get_csv(OECD + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20,/all?startPeriod=2015-Q1&format=csvfile")
    base = {"FREQ": "Q", "TRANSACTION": "B1GQ", "ADJUSTMENT": "Y"}
    return {"qq": collect(rows, "REF_AREA", {**base, "TRANSFORMATION": "G1"}, areas_o),
            "yy": collect(rows, "REF_AREA", {**base, "TRANSFORMATION": "GY"}, areas_o)}
source("gdp", gdp)
def cpi():
    rows = get_csv(OECD + "OECD.SDD.TPS,DSD_G20_PRICES@DF_G20_PRICES,/all?startPeriod=2015-01&format=csvfile")
    out = {}
    for meth in ("N", "HICP"):            # national CPI first; the EU only publishes the harmonised index
        for freq in ("M", "Q"):
            got = collect(rows, "REF_AREA", {"FREQ": freq, "MEASURE": "CPI", "EXPENDITURE": "_T", "TRANSFORMATION": "GY", "METHODOLOGY": meth}, areas_cpi)
            for a, s in got.items():
                if a not in out: out[a] = {"freq": freq, "method": meth, "data": s}
    return out
source("cpi_yy", cpi)
def une():
    rows = get_csv(OECD + "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,/all?startPeriod=2015-01&format=csvfile")
    out = {}
    for freq in ("M", "Q"):
        for a, s in collect(rows, "REF_AREA", {"FREQ": freq, "MEASURE": "UNE_LF_M", "ADJUSTMENT": "Y", "SEX": "_T", "AGE": "Y_GE15"}, areas_o).items():
            if a not in out: out[a] = {"freq": freq, "data": s}
    return out
source("unemp", une)
def fin():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_STES@DF_FINMARK,/all?startPeriod=2015-01&format=csvfile")
    return {"y10": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "IRLT"}, areas_10),
            "stocks": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "SHARE"}, areas_10)}
try:
    f = fin()
    if f["y10"]: S["y10"] = f["y10"]
    if f["stocks"]: S["stocks"] = f["stocks"]
except Exception as e:
    problems.append(f"10-year yields and share prices: not updated ({e})")
time.sleep(2)
BIS = "https://stats.bis.org/api/v1/data/"
source("policy_m", lambda: collect(get_csv(BIS + f"WS_CBPOL/M.{'+'.join(areas_b)}/all?startPeriod=2015-01&format=csv"), "REF_AREA", {"FREQ": "M"}, set(areas_b)))
source("policy_d", lambda: collect(get_csv(BIS + f"WS_CBPOL/D.{'+'.join(areas_b)}/all?startPeriod={(today - timedelta(days=400)).isoformat()}&format=csv"), "REF_AREA", {"FREQ": "D"}, set(areas_b)))
def fx():
    rows = get_csv(BIS + f"WS_XRU/D.{'+'.join(areas_b)}..A/all?startPeriod={date(today.year - 1, 1, 1).isoformat()}&format=csv")
    out = {}
    for r in rows:
        if r.get("FREQ") != "D": continue
        v = num(r.get("OBS_VALUE"))
        if v is not None: out.setdefault(r["CURRENCY"], {})[r["TIME_PERIOD"]] = v
    return {k: dict(sorted(s.items())) for k, s in out.items()}
source("fx", fx)

# trim daily series to what the page uses
for k in ("policy_d", "fx"):
    for a, s in S.get(k, {}).items():
        S[k][a] = {d: v for d, v in s.items() if d >= f"{today.year - 1}-01-01"}

json.dump({"asOf": today.isoformat(), "countries": {k: list(v) for k, v in C.items()}, "series": S, "problems": problems},
          open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("G20:", {k: len(v) for k, v in S.items()}, "problems:", problems or "none")
