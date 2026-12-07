"""Temporary: second probe (labels, corrected keys)."""
import csv, io, time, urllib.request, collections
UA = {"User-Agent": "theimbalance.net G20 Ledger (tyler@theimbalance.net)"}
A = set("ARG AUS BRA CAN CHN FRA DEU IND IDN ITA JPN KOR MEX RUS SAU ZAF TUR GBR USA EU EU27_2020 EA20 EA".split())
O = "https://sdmx.oecd.org/public/rest/data/"
G = "ARG+AUS+BRA+CAN+CHN+FRA+DEU+IND+IDN+ITA+JPN+KOR+MEX+RUS+SAU+ZAF+TUR+GBR+USA+EU27_2020+EA20"
out = []
def grab(name, url, dims, labels=()):
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read().decode("utf-8", "replace")
        rows = list(csv.DictReader(io.StringIO(raw)))
        combos = collections.defaultdict(dict); lab = {}
        for r in rows:
            a = r.get("REF_AREA")
            if a not in A or not r.get("OBS_VALUE"): continue
            k = " ".join(f"{d}={r.get(d)}" for d in dims)
            if r["TIME_PERIOD"] > combos[k].get(a, ""): combos[k][a] = r["TIME_PERIOD"]
            for l in labels:
                if r.get(l): lab[r.get(l.split(':')[0] if ':' in l else l)] = r.get(l)
        out.append(f"## {name}: {len(rows)} rows; columns {list(rows[0].keys()) if rows else []}")
        for k in sorted(combos): out.append(f"{k}  ->  " + " ".join(f"{a}:{p}" for a, p in sorted(combos[k].items())))
    except Exception as e:
        out.append(f"## {name}: FAILED {e}")
    time.sleep(3)
def labels(name, url, cols):
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read().decode("utf-8", "replace")
        rows = list(csv.DictReader(io.StringIO(raw)))
        out.append(f"## LABELS {name}: columns {list(rows[0].keys()) if rows else []}")
        seen = set()
        for r in rows:
            t = tuple(r.get(c) for c in cols)
            if t not in seen: seen.add(t); out.append("  " + " | ".join(str(x) for x in t))
    except Exception as e:
        out.append(f"## LABELS {name}: FAILED {e}")
    time.sleep(3)
labels("KEI", O + "OECD.SDD.STES,DSD_KEI@DF_KEI,/USA+JPN+DEU+GBR.M.......?startPeriod=2026-01&format=csvfilewithlabels", ["MEASURE", "Measure"])
labels("BTS", O + "OECD.SDD.STES,DSD_STES@DF_BTS,/USA+JPN+DEU+FRA+KOR.........?startPeriod=2026-01&format=csvfilewithlabels", ["MEASURE", "Measure", "UNIT_MEASURE"])
labels("LFS", O + "OECD.SDD.TPS,DSD_LFS@DF_IALFS_INDIC,/USA+JPN.........?startPeriod=2026-01&format=csvfilewithlabels", ["MEASURE", "Measure", "UNIT_MEASURE", "AGE"])
grab("PRICES_IX", O + f"OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/{G}.M..CPI.IX._T+_TXCP01_NRG.Y+N._Z?startPeriod=2025-01&format=csvfile", ["METHODOLOGY", "EXPENDITURE", "ADJUSTMENT", "TRANSFORMATION"])
for nm in ["OECD.SDD.TPS,DSD_PPI@DF_PPI", "OECD.SDD.TPS,DSD_PRICES@DF_PPI", "OECD.SDD.TPS,DSD_PRICES_PPI@DF_PRICES_PPI_ALL", "OECD.SDD.TPS,DSD_PPI@DF_PPI_ALL"]:
    grab("PPI " + nm, O + nm + ",/all?startPeriod=2026-01&format=csvfile", ["MEASURE", "ACTIVITY", "FREQ", "ADJUSTMENT", "TRANSFORMATION", "UNIT_MEASURE"])
grab("QNA_GDPV", O + "OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA,/Q.Y..S1..B1GQ._Z._Z._Z.XDC.V+DR.N.?startPeriod=2024-Q1&format=csvfile", ["PRICE_BASE", "UNIT_MEASURE", "UNIT_MULT"])
open("data/probe.txt", "w").write("\n".join(out))
