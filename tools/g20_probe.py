"""Temporary: probe Eurostat HICP (ECOICOP 2) datasets and the BTS time horizons."""
import json, csv, io, time, urllib.request, collections
UA = {"User-Agent": "theimbalance.net G20 Ledger (tyler@theimbalance.net)"}
E = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
out = []
for ds in ["prc_hicp_minr", "prc_hicp_manr", "prc_hicp_minx", "prc_hicp_midx", "prc_hicp_mmor", "prc_hicp_mv12r", "ei_cphi_m"]:
    try:
        j = json.load(urllib.request.urlopen(urllib.request.Request(E + ds + "?format=JSON&lang=EN&geo=DE&sinceTimePeriod=2026-08", headers=UA), timeout=120))
        dims = j["id"]; out.append(f"## {ds}: dims {dims} size {j['size']} updated {j.get('updated')}")
        for d in dims:
            cat = j["dimension"][d]["category"]; lab = cat.get("label", {})
            keys = list(cat["index"].keys()) if isinstance(cat["index"], dict) else cat["index"]
            if d in ("coicop", "coicop18", "unit", "time", "s_adj", "indic"):
                out.append(f"  {d}: " + " | ".join(f"{k}={lab.get(k, '')}" for k in keys[:400]))
            else:
                out.append(f"  {d}: {keys[:20]}")
    except Exception as e:
        out.append(f"## {ds}: FAILED {e}")
    time.sleep(2)
try:
    raw = urllib.request.urlopen(urllib.request.Request("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_BTS,/USA+JPN+DEU+FRA+KOR+GBR+ITA+ZAF+BRA+MEX+CHN+IND+IDN+TUR+AUS+EA20.M.........?startPeriod=2026-06&format=csvfilewithlabels", headers=UA), timeout=200).read().decode()
    rows = list(csv.DictReader(io.StringIO(raw))); seen = collections.defaultdict(set)
    for r in rows: seen[(r["MEASURE"], r["ACTIVITY"], r["TIME_HORIZ"], r.get("Time horizon"), r["ADJUSTMENT"], r["METHODOLOGY"], r.get("Calculation methodology"))].add(r["REF_AREA"])
    out.append("## BTS horizons")
    for k in sorted(seen): out.append(f"  {k}: {sorted(seen[k])}")
except Exception as e:
    out.append(f"## BTS FAILED {e}")
open("data/probe.txt", "w").write("\n".join(out))
