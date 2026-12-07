import urllib.request, csv, io, collections, sys, time
UA={"User-Agent":"theimbalance.net G20 vitals (tyler@theimbalance.net)","Accept":"text/csv,application/vnd.sdmx.data+csv,*/*"}
P=[
 ("gdp","https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20,/all?startPeriod=2024-Q1&format=csvfile"),
 ("cpi","https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_G20_PRICES@DF_G20_PRICES,/all?startPeriod=2025-01&format=csvfile"),
 ("une","https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,/all?startPeriod=2026-01&format=csvfile"),
 ("fin","https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_FINMARK,/all?startPeriod=2026-06&format=csvfile"),
 ("core","https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/.M.N.CPI.PA._TXCP01_NRG.N.GY?startPeriod=2026-06&format=csvfile"),
 ("pol1","https://stats.bis.org/api/v1/data/WS_CBPOL/M./all?startPeriod=2026-01&format=csv"),
 ("pol2","https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/M.?startPeriod=2026-01&format=csv"),
 ("xru1","https://stats.bis.org/api/v1/data/WS_XRU/D./all?startPeriod=2026-11-01&format=csv"),
]
for name,url in P:
    t=time.time()
    try:
        raw=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=120).read().decode("utf-8","replace")
        rows=list(csv.DictReader(io.StringIO(raw)))
        print(f"== {name} OK {len(raw)} bytes {len(rows)} rows {time.time()-t:.1f}s")
        if rows:
            print("COLUMNS", list(rows[0].keys()))
            print("ROW0", rows[0]); print("ROWN", rows[-1])
            for k in rows[0]:
                vals=collections.Counter(r[k] for r in rows)
                if 1<len(vals)<=60 and k not in ("OBS_VALUE",): print(" ", k, dict(vals.most_common(60)))
    except Exception as e:
        print(f"== {name} FAIL {e} {time.time()-t:.1f}s")
    sys.stdout.flush()
