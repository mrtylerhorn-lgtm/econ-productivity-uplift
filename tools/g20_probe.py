"""Temporary: list which series each OECD dataset offers for G20 areas (written to data/probe.txt)."""
import csv, io, time, urllib.request, collections
UA = {"User-Agent": "theimbalance.net G20 Ledger (tyler@theimbalance.net)"}
A = set("ARG AUS BRA CAN CHN FRA DEU IND IDN ITA JPN KOR MEX RUS SAU ZAF TUR GBR USA EU EU27_2020 EA20 EA".split())
O = "https://sdmx.oecd.org/public/rest/data/"
G = "ARG+AUS+BRA+CAN+CHN+FRA+DEU+IND+IDN+ITA+JPN+KOR+MEX+RUS+SAU+ZAF+TUR+GBR+USA+EU27_2020+EA20"
Q = [
 ("KEI", O + "OECD.SDD.STES,DSD_KEI@DF_KEI,/all?startPeriod=2024-01&format=csvfile", ["MEASURE", "FREQ", "ADJUSTMENT", "TRANSFORMATION", "UNIT_MEASURE"]),
 ("PRICES_IX", O + f"OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/{G}.M..CPI.IX.._T+_TXCP01_NRG+CP01+SERV..?startPeriod=2025-01&format=csvfile", ["METHODOLOGY", "EXPENDITURE", "ADJUSTMENT", "TRANSFORMATION"]),
 ("LFS_INDIC", O + "OECD.SDD.TPS,DSD_LFS@DF_IALFS_INDIC,/all?startPeriod=2025-01&format=csvfile", ["MEASURE", "FREQ", "ADJUSTMENT", "SEX", "AGE", "UNIT_MEASURE"]),
 ("BOP", O + "OECD.SDD.TPS,DSD_BOP@DF_BOP,/all?startPeriod=2025-Q1&format=csvfile", ["MEASURE", "FREQ", "ACCOUNTING_ENTRY", "UNIT_MEASURE", "ADJUSTMENT"]),
 ("QNA_G20", O + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20,/all?startPeriod=2025-Q1&format=csvfile", ["TRANSACTION", "SECTOR", "TRANSFORMATION", "PRICE_BASE", "UNIT_MEASURE"]),
 ("QNA_DEFL", O + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA,/all?startPeriod=2025-Q1&format=csvfile", ["TRANSACTION", "SECTOR", "TRANSFORMATION", "PRICE_BASE", "UNIT_MEASURE", "ADJUSTMENT"]),
 ("PPI", O + "OECD.SDD.TPS,DSD_PRICES_PPI@DF_PRICES_PPI,/all?startPeriod=2025-01&format=csvfile", ["MEASURE", "ACTIVITY", "FREQ", "TRANSFORMATION", "UNIT_MEASURE", "ADJUSTMENT"]),
 ("EMP_ALL", O + "OECD.SDD.TPS,DSD_LFS@DF_IALFS_EMP_WAP_Q,/all?startPeriod=2025-Q1&format=csvfile", ["MEASURE", "FREQ", "ADJUSTMENT", "SEX", "AGE"]),
 ("BTS", O + "OECD.SDD.STES,DSD_STES@DF_BTS,/all?startPeriod=2025-01&format=csvfile", ["MEASURE", "ACTIVITY", "FREQ", "ADJUSTMENT", "TRANSFORMATION"]),
]
out = []
for name, url, dims in Q:
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read().decode("utf-8", "replace")
        rows = list(csv.DictReader(io.StringIO(raw)))
        combos = collections.defaultdict(dict)
        for r in rows:
            a = r.get("REF_AREA")
            if a not in A or not r.get("OBS_VALUE"): continue
            k = " ".join(f"{d}={r.get(d)}" for d in dims)
            if r["TIME_PERIOD"] > combos[k].get(a, ""): combos[k][a] = r["TIME_PERIOD"]
        out.append(f"## {name}: {len(rows)} rows; columns {list(rows[0].keys()) if rows else []}")
        for k in sorted(combos):
            out.append(f"{k}  ->  " + " ".join(f"{a}:{p}" for a, p in sorted(combos[k].items())))
    except Exception as e:
        out.append(f"## {name}: FAILED {e}")
    time.sleep(3)
open("data/probe.txt", "w").write("\n".join(out))
