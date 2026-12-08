"""Big Economies: download the official series for every G20 member and the EU into data/g20.json.

Sources (all official, no keys):
  OECD  Quarterly real GDP growth, G20 countries   OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20
  OECD  G20 consumer price indices, all items      OECD.SDD.TPS,DSD_G20_PRICES@DF_G20_PRICES
  OECD  Monthly unemployment rates (OECD members)  OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M
  OECD  Financial market indicators: 10-year govt bond yields, share prices   OECD.SDD.STES,DSD_STES@DF_FINMARK
  BIS   Central bank policy rates                   WS_CBPOL
  BIS   US dollar exchange rates (daily)            WS_XRU
  FRED  U.S. CPI (BLS), PCE price index (BEA), average hourly earnings and payrolls (BLS), in place of the OECD's copies

Fail-soft: if a source can't be read, last run's series for that source are kept and the problem is listed
under "problems". Never fails the workflow.
"""
import csv, io, json, os, time, urllib.request, urllib.error
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "g20.json")
UA = {"User-Agent": "theimbalance.net Big Economies (tyler@theimbalance.net)", "Accept": "text/csv,*/*"}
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
problems = []; gaps = []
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
    out = {"qq": collect(rows, "REF_AREA", {**base, "TRANSFORMATION": "G1"}, areas_o),
           "yy": collect(rows, "REF_AREA", {**base, "TRANSFORMATION": "GY"}, areas_o)}
    comp = {"hh": {"TRANSACTION": "P3", "SECTOR": "S1M"}, "gov": {"TRANSACTION": "P3", "SECTOR": "S13"},
            "inv": {"TRANSACTION": "P51G"}, "exp": {"TRANSACTION": "P6"}, "imp": {"TRANSACTION": "P7"}}
    for k, w in comp.items():
        for t, tr in (("qq", "G1"), ("yy", "GY")):
            out[f"{k}_{t}"] = collect(rows, "REF_AREA", {"FREQ": "Q", "ADJUSTMENT": "Y", "TRANSFORMATION": tr, **w}, areas_o)
    return out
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
UNE_ROWS = []
def une(age="Y_GE15"):
    if not UNE_ROWS: UNE_ROWS.extend(get_csv(OECD + "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,/all?startPeriod=2015-01&format=csvfile"))
    out = {}
    for freq in ("M", "Q"):
        for a, s in collect(UNE_ROWS, "REF_AREA", {"FREQ": freq, "MEASURE": "UNE_LF_M", "ADJUSTMENT": "Y", "SEX": "_T", "AGE": age}, areas_o).items():
            if a not in out: out[a] = {"freq": freq, "data": s}
    return out
source("unemp", une)
def fin():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_STES@DF_FINMARK,/all?startPeriod=2015-01&format=csvfile")
    return {"y10": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "IRLT"}, areas_10),
            "r3m": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "IR3TIB"}, areas_10),
            "stocks": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "SHARE"}, areas_10)}
try:
    f = fin()
    if f["y10"]: S["y10"] = f["y10"]
    if f["stocks"]: S["stocks"] = f["stocks"]
    if f["r3m"]: S["r3m"] = f["r3m"]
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

# ---------- deeper series (each optional) ----------
areas_k = areas_o | areas_10 | {"EU27_2020"}
def best(rows, want, prefer):
    """first matching variant per area, trying each dict in `prefer` (e.g. seasonally adjusted, then not)"""
    out = {}
    for extra in prefer:
        for a, s in collect(rows, "REF_AREA", {**want, **extra}, areas_k).items():
            out.setdefault(a, s)
    return out
def kei():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_KEI@DF_KEI,/all?startPeriod=2018-01&format=csvfile")
    sa = [{"ADJUSTMENT": "Y"}, {"ADJUSTMENT": "N"}, {"ADJUSTMENT": "_Z"}]
    return {"ip_yy": best(rows, {"FREQ": "M", "MEASURE": "PRVM", "TRANSFORMATION": "GY"}, sa),
            "retail_yy": best(rows, {"FREQ": "M", "MEASURE": "TOVM", "TRANSFORMATION": "GY"}, sa),
            "earn_yy": best(rows, {"MEASURE": "H_EARN", "TRANSFORMATION": "GY"}, [{**x, "FREQ": f} for f in ("M", "Q") for x in sa]),
            "ip_ix": best(rows, {"FREQ": "M", "MEASURE": "PRVM", "TRANSFORMATION": "_Z"}, sa),
            "retail_ix": best(rows, {"FREQ": "M", "MEASURE": "TOVM", "TRANSFORMATION": "_Z"}, sa),
            "cars_yy": best(rows, {"FREQ": "M", "MEASURE": "TOCAPA", "TRANSFORMATION": "GY"}, sa),
            "permits_yy": best(rows, {"MEASURE": "NODW", "TRANSFORMATION": "GY"}, [{**x, "FREQ": f} for f in ("M", "Q") for x in sa]),
            "ulc_yy": best(rows, {"FREQ": "Q", "MEASURE": "ULC", "TRANSFORMATION": "GY"}, sa),
            "emp_q": best(rows, {"FREQ": "Q", "MEASURE": "EMP", "TRANSFORMATION": "_Z"}, sa),
            "call": best(rows, {"FREQ": "M", "MEASURE": "IRSTCI"}, [{}]),
            "exports": best(rows, {"FREQ": "M", "MEASURE": "EX", "TRANSFORMATION": "_Z"}, sa),
            "imports": best(rows, {"FREQ": "M", "MEASURE": "IM", "TRANSFORMATION": "_Z"}, sa)}
def cli():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_STES@DF_CLI,/all?startPeriod=2018-01&format=csvfile")
    w = {"FREQ": "M", "ADJUSTMENT": "AA", "TRANSFORMATION": "IX", "METHODOLOGY": "H"}
    return {k: best(rows, {**w, "MEASURE": m}, [{}]) for k, m in (("cli", "LI"), ("bconf", "BCICP"), ("cconf", "CCICP"))}
def prices_detail():
    ex = {"core": "_TXCP01_NRG", "food": "CP01", "serv": "SERV", "energy": "CP045_0722"}
    nat = "+".join(sorted(areas_cpi - {"EU27_2020"}))
    out = {k: {} for k in ex}
    for meth, key in (("N", nat), ("HICP", "FRA+DEU+ITA+GBR+EU27_2020")):
        rows = get_csv(OECD + f"OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/{key}.M.{meth}.CPI.PA..N.GY?startPeriod=2018-01&format=csvfile")
        for k, e in ex.items():
            for a, s in collect(rows, "REF_AREA", {"EXPENDITURE": e, "METHODOLOGY": meth}, areas_k).items():
                out[k].setdefault(a, s)
        time.sleep(2)
    return out
def bop():
    rows = get_csv(OECD + "OECD.SDD.TPS,DSD_BOP@DF_BOP,/all?startPeriod=2017-Q1&format=csvfile")
    pref = [{"ADJUSTMENT": "Y"}, {"ADJUSTMENT": "N"}]
    ca = {}; goods = {}
    for a in list(areas_k) + ["EA"]:
        pass
    keep = areas_k | {"EA"}
    def pick(want):
        out = {}
        for extra in pref:
            for a, s in collect(rows, "REF_AREA", {**want, **extra}, keep).items(): out.setdefault(a, s)
        return out
    out = {"ca_gdp": pick({"FREQ": "Q", "MEASURE": "CA", "ACCOUNTING_ENTRY": "B", "UNIT_MEASURE": "PT_B1GQ"}),
           "goods_bal": pick({"FREQ": "Q", "MEASURE": "G", "ACCOUNTING_ENTRY": "B", "UNIT_MEASURE": "USD_EXC"})}
    for k, m in (("bop_ca", "CA"), ("bop_g", "G"), ("bop_s", "S"), ("bop_in1", "IN1"), ("bop_in2", "IN2")):
        out[k] = pick({"FREQ": "Q", "MEASURE": m, "ACCOUNTING_ENTRY": "B", "UNIT_MEASURE": "USD_EXC"})
    return out
def prices_ix():
    """consumer price indexes (not seasonally adjusted; the page adjusts them) for short-run rates"""
    nat = "+".join(sorted(areas_cpi - {"EU27_2020"}))
    out = {"cpi_ix": {}, "core_ix": {}}
    for meth, key in (("N", nat), ("HICP", "GBR+EU27_2020")):
        rows = get_csv(OECD + f"OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/{key}.M.{meth}.CPI.IX._T+_TXCP01_NRG.N._Z?startPeriod=2015-01&format=csvfile")
        for k, e in (("cpi_ix", "_T"), ("core_ix", "_TXCP01_NRG")):
            for a, s_ in collect(rows, "REF_AREA", {"EXPENDITURE": e, "METHODOLOGY": meth}, areas_k).items():
                out[k].setdefault(a, s_)
        time.sleep(2)
    return out
def lfs():
    key = ".".join(["+".join(sorted(areas_k | {"EA20"})), "EMP_WAP+LF_WAP", "", "", "Y", "_T", "Y15T64", "", "Q"])
    rows = get_csv(OECD + f"OECD.SDD.TPS,DSD_LFS@DF_IALFS_INDIC,/{key}?startPeriod=2017-Q1&format=csvfile")
    return {"emp_rate": collect(rows, "REF_AREA", {"MEASURE": "EMP_WAP"}, areas_k | {"EA20"}),
            "part_rate": collect(rows, "REF_AREA", {"MEASURE": "LF_WAP"}, areas_k | {"EA20"})}
def qna():
    rows = get_csv(OECD + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA,/Q.Y..S1..B1GQ._Z._Z._Z..V+DR.N.?startPeriod=2016-Q1&format=csvfile")
    mult = {}
    for r in rows:
        if r.get("PRICE_BASE") == "V" and r.get("UNIT_MEASURE") == "XDC" and r.get("UNIT_MULT"): mult[r["REF_AREA"]] = int(r["UNIT_MULT"])
    return {"gdp_nom": collect(rows, "REF_AREA", {"PRICE_BASE": "V", "UNIT_MEASURE": "XDC"}, areas_k | {"EA"}),
            "gdp_defl": collect(rows, "REF_AREA", {"PRICE_BASE": "DR"}, areas_k | {"EA"}), "gdp_nom_mult": mult}
def bts():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_STES@DF_BTS,/all?startPeriod=2018-01&format=csvfile")
    keep = areas_k | {"EA20"}
    def one(m, h):
        out = {}
        for f in ("M", "Q"):
            for a, s_ in collect(rows, "REF_AREA", {"MEASURE": m, "ACTIVITY": "C", "TIME_HORIZ": h, "ADJUSTMENT": "Y", "FREQ": f}, keep).items():
                out.setdefault(a, s_)
        return out
    return {"bts_ob": one("OB", "C"), "bts_pr": one("PR", "T"), "bts_sp": one("SP", "FT"), "bts_em": one("EM", "FT"), "bts_curt": one("CURT", "C"),
            "bts_xr": one("XR", "C")}
def eurostat():
    """HICP for the EU, France, Germany and Italy straight from Eurostat (the OECD copy stopped at Dec 2025 when the HICP moved to ECOICOP 2)"""
    geo = {"EU27_2020": "EU27_2020", "FR": "FRA", "DE": "DEU", "IT": "ITA"}
    ind = {"TOTAL": "all", "CP-HI00XEF": "core", "CP-HIF": "food", "CP-HIE": "energy", "CP-HIS": "serv"}
    url = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ei_cphi_m?format=JSON&lang=EN&sinceTimePeriod=2015-01"
           + "".join(f"&geo={g}" for g in geo) + "".join(f"&indic={i}" for i in ind) + "&unit=RT12&unit=HICP2025")
    j = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read())
    ids, size = j["id"], j["size"]
    pos = {d: {k: i for k, i in j["dimension"][d]["category"]["index"].items()} for d in ids}
    rev = {d: {i: k for k, i in pos[d].items()} for d in ids}
    out = {}
    for flat, v in j["value"].items():
        flat = int(flat); coord = {}
        for d, n in zip(reversed(ids), reversed(size)):
            coord[d] = rev[d][flat % n]; flat //= n
        key = ("eu_yy_" if coord["unit"] == "RT12" else "eu_ix_") + ind[coord["indic"]]
        x = num(v)
        if x is not None: out.setdefault(key, {}).setdefault(geo[coord["geo"]], {})[coord["time"]] = x
    return {k: {a: dict(sorted(s_.items())) for a, s_ in v.items()} for k, v in out.items()}
def fx_m():
    rows = get_csv(BIS + f"WS_XRU/M.{'+'.join(areas_b)}..A/all?startPeriod=2017-01&format=csv")
    out = {}
    for r in rows:
        if r.get("FREQ") != "M": continue
        v = num(r.get("OBS_VALUE"))
        if v is not None: out.setdefault(r["CURRENCY"], {})[r["TIME_PERIOD"]] = v
    return {"fx_m": {k: dict(sorted(s_.items())) for k, s_ in out.items()}}
bis2 = "+".join(sorted({v[4] for v in C.values()} | {"FR", "DE", "IT"}))
def bis_eer(): return collect(get_csv(BIS + f"WS_EER/M.R.B.{bis2}/all?startPeriod=2017-01&format=csv"), "REF_AREA", {"FREQ": "M"}, set(bis2.split("+")))
def bis_spp(): return collect(get_csv(BIS + f"WS_SPP/Q.{bis2}.R.771/all?startPeriod=2017-Q1&format=csv"), "REF_AREA", {"FREQ": "Q"}, set(bis2.split("+")))
def bis_tc(): return collect(get_csv(BIS + f"WS_TC/Q.{bis2}.P.A.M.770.A/all?startPeriod=2015-Q1&format=csv"), "BORROWERS_CTY", {"FREQ": "Q"}, set(bis2.split("+")))
def bis_dsr(): return collect(get_csv(BIS + f"WS_DSR/Q.{bis2}.P/all?startPeriod=2015-Q1&format=csv"), "BORROWERS_CTY", {"FREQ": "Q"}, set(bis2.split("+")))
for name, fn in (("kei", kei), ("cli", cli), ("prices", prices_detail), ("bop", bop), ("prices_ix", prices_ix), ("lfs", lfs),
                 ("qna", qna), ("bts", bts), ("eurostat", eurostat), ("fx_m", fx_m)):
    try:
        got = fn()
        for k, v in got.items():
            if v: S[k] = v
            else: gaps.append(f"{name}/{k}: no matching series")
    except Exception as e:
        problems.append(f"{name}: not updated ({e})")
    time.sleep(2)
source("youth", lambda: une("Y15T24"))
def bis_cpi():
    rows = get_csv(BIS + f"WS_LONG_CPI/M.{bis2}.771+628/all?startPeriod=2015-01&format=csv")
    return {"bis_cpi_yy": collect(rows, "REF_AREA", {"FREQ": "M", "UNIT_MEASURE": "771"}, set(bis2.split("+"))),
            "bis_cpi_ix": collect(rows, "REF_AREA", {"FREQ": "M", "UNIT_MEASURE": "628"}, set(bis2.split("+")))}
try:
    for k, v in bis_cpi().items():
        if v: S[k] = v
        else: gaps.append(f"bis_cpi/{k}: no matching series")
except Exception as e:
    problems.append(f"BIS consumer prices: not updated ({e})")
for name, fn in (("reer", bis_eer), ("house_real_yy", bis_spp), ("credit_gdp", bis_tc), ("dsr", bis_dsr)):
    source(name, fn)

# ---------- United States straight from BLS and BEA (via FRED) ----------
# The OECD's copy of U.S. prices lags a month and its "less food and energy" is the OECD's own cut (it keeps restaurant
# meals in), so it does not match the BLS core CPI. The Fed's target, the PCE price index, is not in the OECD files at all.
US_FRED = {"cpi_nsa": "CPIAUCNS", "core_nsa": "CPILFENS", "food_nsa": "CPIUFDNS", "energy_nsa": "CPIENGNS", "serv_nsa": "CUUR0000SASLE",
           "cpi_sa": "CPIAUCSL", "core_sa": "CPILFESL", "pce": "PCEPI", "core_pce": "PCEPILFE", "ahe": "CES0500000003", "payems": "PAYEMS"}
def us_fred():
    out = {}
    for k, fid in US_FRED.items():
        for attempt in range(3):
            try:
                raw = urllib.request.urlopen(urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={fid}&cosd=2014-01-01",
                                                                    headers=UA), timeout=60).read().decode()
                break
            except Exception:
                if attempt == 2: raise
                time.sleep(5 * (attempt + 1))
        rows = list(csv.reader(io.StringIO(raw)))
        s = {d[:7]: num(v) for d, v in rows[1:] if d and num(v) is not None}   # "." marks a month BLS did not publish
        if len(s) < 60: raise ValueError(f"{fid}: only {len(s)} observations")
        out[k] = dict(sorted(s.items()))
        time.sleep(0.5)
    return out
try:
    S["us"] = us_fred()
except Exception as e:
    problems.append(f"U.S. prices, wages and payrolls from FRED: not updated ({e})")

# trim daily series to what the page uses
for k in ("policy_d", "fx"):
    for a, s in S.get(k, {}).items():
        S[k][a] = {d: v for d, v in s.items() if d >= f"{today.year - 1}-01-01"}

json.dump({"asOf": today.isoformat(), "countries": {k: list(v) for k, v in C.items()}, "series": S, "problems": problems, "gaps": gaps},
          open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("G20:", {k: len(v) for k, v in S.items()}, "problems:", problems or "none")
