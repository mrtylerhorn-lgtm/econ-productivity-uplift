"""Big Economies: download the official series for every G20 member and the EU into data/g20.json.

Sources (all official, no keys):
  OECD  Quarterly real GDP growth, G20 countries   OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20
  OECD  G20 consumer price indices, all items      OECD.SDD.TPS,DSD_G20_PRICES@DF_G20_PRICES
  OECD  Monthly unemployment rates (OECD members)  OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M
  OECD  Financial market indicators: 10-year govt bond yields, share prices   OECD.SDD.STES,DSD_STES@DF_FINMARK
  BIS   Central bank policy rates                   WS_CBPOL
  BIS   US dollar exchange rates (daily)            WS_XRU

Fail-soft: if a source can't be read, last run's series for that source are kept and the problem is listed
under "problems". A completely unusable run leaves the published file untouched.
"""
import json, os, time, urllib.request, urllib.error
from pathlib import Path
from vitals_ingest import Snapshot, atomic_write, collect, finite as num, read_rows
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


def download(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=65) as r:
                body = r.read(60_000_001)
            if not 0 < len(body) <= 60_000_000:
                raise ValueError("empty or oversized response")
            return body
        except (urllib.error.URLError, TimeoutError) as error:
            if k + 1 == tries or (isinstance(error, urllib.error.HTTPError)
                                  and error.code < 500 and error.code != 429):
                raise
            time.sleep((5, 15)[k])


def get_csv(url):
    return read_rows(download(url), url)


OECD = "https://sdmx.oecd.org/public/rest/data/"
areas_o = {v[1] for v in C.values()}; areas_cpi = {v[2] for v in C.values()}; areas_10 = {v[3] for v in C.values()}
areas_b = sorted({v[4] for v in C.values()} | {v[6] for v in C.values()})

def gdp():
    rows = get_csv(OECD + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20,/all?startPeriod=2015-Q1&format=csvfile")
    base = {"FREQ": "Q", "TRANSACTION": "B1GQ", "ADJUSTMENT": "Y", "PRICE_BASE": "L", "UNIT_MEASURE": "PC", "TABLE_IDENTIFIER": "T0102"}
    out = {"qq": collect(rows, "REF_AREA", {**base, "TRANSFORMATION": "G1"}, areas_o),
           "yy": collect(rows, "REF_AREA", {**base, "TRANSFORMATION": "GY"}, areas_o)}
    comp = {"hh": {"TRANSACTION": "P3", "SECTOR": "S1M"}, "gov": {"TRANSACTION": "P3", "SECTOR": "S13"},
            "inv": {"TRANSACTION": "P51G"}, "exp": {"TRANSACTION": "P6"}, "imp": {"TRANSACTION": "P7"}}
    for k, w in comp.items():
        for t, tr in (("qq", "G1"), ("yy", "GY")):
            out[f"{k}_{t}"] = collect(rows, "REF_AREA", {**base, "TRANSFORMATION": tr, **w}, areas_o)
    return out

def cpi():
    rows = get_csv(OECD + "OECD.SDD.TPS,DSD_G20_PRICES@DF_G20_PRICES,/all?startPeriod=2015-01&format=csvfile")
    out = {}
    for meth in ("N", "HICP"):            # national CPI first; the EU only publishes the harmonised index
        for freq in ("M", "Q"):
            got = collect(rows, "REF_AREA", {"FREQ": freq, "MEASURE": "CPI", "EXPENDITURE": "_T", "TRANSFORMATION": "GY", "METHODOLOGY": meth}, areas_cpi)
            for a, s in got.items():
                if a not in out: out[a] = {"freq": freq, "method": meth, "data": s}
    return out

def unemployment():
    rows = get_csv(OECD + "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,/all?startPeriod=2015-01&format=csvfile")
    return {"unemp": une(rows, "Y_GE15"), "youth": une(rows, "Y15T24")}


def une(rows, age):
    out = {}
    for freq in ("M", "Q"):
        for a, s in collect(rows, "REF_AREA", {"FREQ": freq, "MEASURE": "UNE_LF_M", "ADJUSTMENT": "Y", "SEX": "_T", "AGE": age}, areas_o).items():
            if a not in out: out[a] = {"freq": freq, "data": s}
    return out

def fin():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_STES@DF_FINMARK,/all?startPeriod=2015-01&format=csvfile")
    return {"y10": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "IRLT"}, areas_10),
            "r3m": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "IR3TIB"}, areas_10),
            "stocks": collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "SHARE"}, areas_10)}
BIS = "https://stats.bis.org/api/v1/data/"
def fx():
    rows = get_csv(BIS + f"WS_XRU/D.{'+'.join(areas_b)}..A/all?startPeriod={date(today.year - 1, 1, 1).isoformat()}&format=csv")
    areas = {v[4]: v[5] for v in C.values()}
    if any(areas.get(r["REF_AREA"]) != r["CURRENCY"] for r in rows):
        raise ValueError("mismatched currency")
    series = collect(rows, "CURRENCY", {"FREQ": "D", "COLLECTION": "A", "UNIT_MULT": "0"}, set(areas.values()))
    return series


# ---------- deeper series (each optional) ----------
areas_k = areas_o | areas_10 | {"EU27_2020"}
def best(rows, want, prefer):
    """first matching variant per area, trying each dict in `prefer` (e.g. seasonally adjusted, then not)"""
    out = {}
    for extra in prefer:
        for a, s in collect(rows, "REF_AREA", {**want, **extra}, areas_k).items():
            out.setdefault(a, s)
    return out
def industrial_growth(index):
    """Year-over-year growth from one coherent vintage of seasonally adjusted levels.

    The German growth series in the source stopped in 2023 and the historical
    rates diverge from the revised index. Use the exact prior calendar month.
    """
    changes = {}
    for area, series in index.items():
        rates = {}
        for month, value in series.items():
            base = series.get(str(int(month[:4]) - 1) + month[4:])
            if base and base > 0 and value > 0:
                rates[month] = round((value / base - 1) * 100, 4)
        if rates:
            changes[area] = rates
    return changes


def kei():
    rows = get_csv(OECD + "OECD.SDD.STES,DSD_KEI@DF_KEI,/all?startPeriod=2018-01&format=csvfile")
    sa = [{"ADJUSTMENT": "Y"}, {"ADJUSTMENT": "N"}, {"ADJUSTMENT": "_Z"}]
    ip = collect(rows, "REF_AREA", {"FREQ": "M", "MEASURE": "PRVM", "ACTIVITY": "BTE",
                                   "UNIT_MEASURE": "IX", "TRANSFORMATION": "_Z",
                                   "ADJUSTMENT": "Y"}, areas_k)
    return {"ip_yy": industrial_growth(ip),
            "mfg_yy": best(rows, {"FREQ": "M", "MEASURE": "PRVM", "ACTIVITY": "C", "UNIT_MEASURE": "GR", "TRANSFORMATION": "GY"}, sa),
            "retail_yy": best(rows, {"FREQ": "M", "MEASURE": "TOVM", "TRANSFORMATION": "GY"}, sa),
            "earn_yy": best(rows, {"MEASURE": "H_EARN", "ACTIVITY": "C", "TRANSFORMATION": "GY"}, [{**x, "FREQ": f} for f in ("M", "Q") for x in sa]),
            "ip_ix": ip,
            "retail_ix": best(rows, {"FREQ": "M", "MEASURE": "TOVM", "TRANSFORMATION": "_Z"}, sa),
            "cars_yy": best(rows, {"FREQ": "M", "MEASURE": "TOCAPA", "TRANSFORMATION": "GY"}, sa),
            "permits_yy": best(rows, {"MEASURE": "NODW", "TRANSFORMATION": "GY"}, [{**x, "FREQ": f} for f in ("M", "Q") for x in sa]),
            "ulc_yy": best(rows, {"FREQ": "Q", "MEASURE": "ULC", "TRANSFORMATION": "GY"}, sa),
            "emp_q": best(rows, {"FREQ": "Q", "MEASURE": "EMP", "TRANSFORMATION": "_Z"}, sa),
            "call": best(rows, {"FREQ": "M", "MEASURE": "IRSTCI"}, [{}]),
            "exports": best(rows, {"FREQ": "M", "MEASURE": "EX", "UNIT_MEASURE": "USD", "UNIT_MULT": "9", "TRANSFORMATION": "_Z"}, sa),
            "imports": best(rows, {"FREQ": "M", "MEASURE": "IM", "UNIT_MEASURE": "USD", "UNIT_MULT": "9", "TRANSFORMATION": "_Z"}, sa)}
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
    keep = areas_k | {"EA"}
    def pick(want):
        out = {}
        for extra in pref:
            for a, s in collect(rows, "REF_AREA", {**want, **extra}, keep).items(): out.setdefault(a, s)
        return out
    out = {"ca_gdp": pick({"FREQ": "Q", "MEASURE": "CA", "ACCOUNTING_ENTRY": "B", "UNIT_MEASURE": "PT_B1GQ"}),
           "goods_bal": pick({"FREQ": "Q", "MEASURE": "G", "ACCOUNTING_ENTRY": "B", "UNIT_MEASURE": "USD_EXC", "UNIT_MULT": "6"})}
    for k, m in (("bop_ca", "CA"), ("bop_g", "G"), ("bop_s", "S"), ("bop_in1", "IN1"), ("bop_in2", "IN2")):
        out[k] = pick({"FREQ": "Q", "MEASURE": m, "ACCOUNTING_ENTRY": "B", "UNIT_MEASURE": "USD_EXC", "UNIT_MULT": "6"})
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
    return {"emp_rate": collect(rows, "REF_AREA", {"FREQ":"Q", "MEASURE":"EMP_WAP", "AGE":"Y15T64", "SEX":"_T", "ADJUSTMENT":"Y"}, areas_k | {"EA20"}),
            "part_rate": collect(rows, "REF_AREA", {"FREQ":"Q", "MEASURE":"LF_WAP", "AGE":"Y15T64", "SEX":"_T", "ADJUSTMENT":"Y"}, areas_k | {"EA20"})}
def qna():
    rows = get_csv(OECD + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA,/Q.Y..S1..B1GQ._Z._Z._Z..V+DR.N.?startPeriod=2016-Q1&format=csvfile")
    rows = [r for r in rows if r.get("TABLE_IDENTIFIER") == "T0102" and r["FREQ"] == "Q" and r["ADJUSTMENT"] == "Y"]
    mult = {}
    for r in rows:
        if r.get("PRICE_BASE") == "V" and r.get("UNIT_MEASURE") == "XDC" and r.get("UNIT_MULT"): mult[r["REF_AREA"]] = int(r["UNIT_MULT"])
    return {"gdp_nom": collect(rows, "REF_AREA", {"PRICE_BASE": "V", "UNIT_MEASURE": "XDC", "UNIT_MULT": "6"}, areas_k | {"EA"}),
            "gdp_defl": collect(rows, "REF_AREA", {"PRICE_BASE": "DR", "UNIT_MEASURE": "IX"}, areas_k | {"EA"}), "gdp_nom_mult": mult}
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
    j = json.loads(download(url))
    if j.get("source") != "ESTAT" or set(j["id"]) != {"freq", "unit", "indic", "geo", "time"}:
        raise ValueError("unexpected Eurostat dimensions")
    ids, size = j["id"], j["size"]
    pos = {d: {k: i for k, i in j["dimension"][d]["category"]["index"].items()} for d in ids}
    rev = {d: {i: k for k, i in pos[d].items()} for d in ids}
    out = {}
    for flat, v in j["value"].items():
        flat = int(flat); coord = {}
        for d, n in zip(reversed(ids), reversed(size)):
            coord[d] = rev[d][flat % n]; flat //= n
        if coord["freq"] != "M" or coord["unit"] not in ("RT12", "HICP2025"):
            raise ValueError("unexpected HICP frequency or unit")
        key = ("eu_yy_" if coord["unit"] == "RT12" else "eu_ix_") + ind[coord["indic"]]
        x = num(v)
        if x is not None: out.setdefault(key, {}).setdefault(geo[coord["geo"]], {})[coord["time"]] = x
    return {k: {a: dict(sorted(s_.items())) for a, s_ in v.items()} for k, v in out.items()}
def fx_m():
    rows = get_csv(BIS + f"WS_XRU/M.{'+'.join(areas_b)}..A/all?startPeriod=2017-01&format=csv")
    areas = {v[4]: v[5] for v in C.values()}
    if any(areas.get(r["REF_AREA"]) != r["CURRENCY"] for r in rows):
        raise ValueError("mismatched currency")
    series = collect(rows, "CURRENCY", {"FREQ": "M", "COLLECTION": "A", "UNIT_MULT": "0"}, set(areas.values()))
    return {"fx_m": series}
bis2 = "+".join(sorted({v[4] for v in C.values()} | {"FR", "DE", "IT"}))
def bis_eer():
    rows = get_csv(BIS + f"WS_EER/M.R.B.{bis2}/all?startPeriod=2017-01&format=csv")
    return collect(rows, "REF_AREA", {"FREQ": "M", "EER_TYPE": "R", "EER_BASKET": "B",
                                      "UNIT_MEASURE": "882"}, set(bis2.split("+")))


def bis_spp():
    rows = get_csv(BIS + f"WS_SPP/Q.{bis2}.R.771/all?startPeriod=2017-Q1&format=csv")
    return collect(rows, "REF_AREA", {"FREQ": "Q", "VALUE": "R", "UNIT_MEASURE": "771"},
                   set(bis2.split("+")))


def bis_tc(borrower, valuation):
    """All lenders, end-quarter % GDP, adjusted for breaks. G = general government."""
    rows = get_csv(BIS + f"WS_TC/Q.{bis2}.{borrower}.A.{valuation}.770.A/all?startPeriod=2015-Q1&format=csv")
    return collect(rows, "BORROWERS_CTY",
                   {"FREQ": "Q", "TC_BORROWERS": borrower, "TC_LENDERS": "A",
                    "VALUATION": valuation, "UNIT_TYPE": "770", "TC_ADJUST": "A",
                    "UNIT_MULT": "0", "UNIT_MEASURE": "367", "COLLECTION": "E"},
                   set(bis2.split("+")))


def bis_dsr():
    rows = get_csv(BIS + f"WS_DSR/Q.{bis2}.P/all?startPeriod=2015-Q1&format=csv")
    return collect(rows, "BORROWERS_CTY", {"FREQ": "Q", "DSR_BORROWERS": "P",
                                           "UNIT_MEASURE": "367"}, set(bis2.split("+")))


def bis_cpi():
    rows = get_csv(BIS + f"WS_LONG_CPI/M.{bis2}.771+628/all?startPeriod=2015-01&format=csv")
    return {"bis_cpi_yy": collect(rows, "REF_AREA", {"FREQ": "M", "UNIT_MEASURE": "771"}, set(bis2.split("+"))),
            "bis_cpi_ix": collect(rows, "REF_AREA", {"FREQ": "M", "UNIT_MEASURE": "628"}, set(bis2.split("+")))}


def policy(freq):
    start = "2015-01" if freq == "M" else (today - timedelta(days=400)).isoformat()
    url = BIS + f"WS_CBPOL/{freq}.{'+'.join(areas_b)}/all?startPeriod={start}&format=csv"
    return collect(get_csv(url), "REF_AREA", {"FREQ": freq, "UNIT_MEASURE": "368"}, set(areas_b))


def main():
    old = json.loads(Path(OUT).read_text()) if Path(OUT).exists() else {}
    snapshot = Snapshot(old, today)
    # Independent dataflows. Validate at area level, preserving history on partial errors.
    for name, loader in (
        ("gdp", lambda: {"gdp": gdp()}), ("cpi", lambda: {"cpi_yy": cpi()}),
        ("unemployment", unemployment),
        ("financial markets", fin),
        ("policy_m", lambda: {"policy_m": policy("M")}),
        ("policy_d", lambda: {"policy_d": policy("D")}),
        ("fx", lambda: {"fx": fx()}), ("kei", kei), ("cli", cli),
        ("prices", prices_detail), ("bop", bop), ("prices_ix", prices_ix),
        ("lfs", lfs), ("qna", qna), ("bts", bts), ("eurostat", eurostat),
        ("fx_m", fx_m), ("BIS prices", bis_cpi), ("reer", lambda: {"reer": bis_eer()}),
        ("house prices", lambda: {"house_real_yy": bis_spp()}),
        ("credit", lambda: {"credit_gdp": bis_tc("P", "M")}),
        ("government debt", lambda: {"gov_debt": bis_tc("G", "N")}),
        ("debt service", lambda: {"dsr": bis_dsr()}),
    ):
        try:
            data = loader()
            if not data:
                raise ValueError("no matching series")
            for key, mapping in data.items():
                snapshot.accept(key, mapping)
        except Exception as error:
            snapshot.failures.append(f"{name}: {type(error).__name__} ({str(error)[:160]})")
        time.sleep(2)
    result = snapshot.finish(C)
    atomic_write(OUT, result)
    print("G20 series verified:", len(snapshot.verified), "problems:", result["problems"],
          "gaps:", result["gaps"][:10])


if __name__ == "__main__":
    try:
        main()
    finally:
        try:
            import vitals_extra
            vitals_extra.refresh()
        except Exception as error:
            print(f"::warning::Supplementary economic series failed ({type(error).__name__})")
