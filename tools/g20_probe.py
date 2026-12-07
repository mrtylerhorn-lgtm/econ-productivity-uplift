import urllib.request, csv, io, collections, sys, time
UA={"User-Agent":"theimbalance.net G20 ledger (tyler@theimbalance.net)","Accept":"text/csv,*/*"}
O="https://sdmx.oecd.org/public/rest/data/"; B="https://stats.bis.org/api/v1/data/"
P=[
 ("kei", O+"OECD.SDD.STES,DSD_KEI@DF_KEI,/all?startPeriod=2026-06&format=csvfile"),
 ("cli", O+"OECD.SDD.STES,DSD_STES@DF_CLI,/all?startPeriod=2026-06&format=csvfile"),
 ("prices_all", O+"OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,/ARG+AUS+BRA+CAN+CHN+FRA+DEU+IND+IDN+ITA+JPN+KOR+MEX+SAU+ZAF+TUR+GBR+USA+EA20.M.N.CPI...N.?startPeriod=2026-06&format=csvfile"),
 ("bop", O+"OECD.SDD.TPS,DSD_BOP@DF_BOP,/all?startPeriod=2026-Q1&format=csvfile"),
 ("bis_eer", B+"WS_EER/M.R.B.AR+AU+BR+CA+CN+FR+DE+IN+ID+IT+JP+KR+MX+RU+SA+ZA+TR+GB+US+XM/all?startPeriod=2026-01&format=csv"),
 ("bis_spp", B+"WS_SPP/Q.AR+AU+BR+CA+CN+FR+DE+IN+ID+IT+JP+KR+MX+RU+SA+ZA+TR+GB+US+XM../all?startPeriod=2025-Q1&format=csv"),
 ("bis_tc", B+"WS_TC/Q.AR+AU+BR+CA+CN+FR+DE+IN+ID+IT+JP+KR+MX+RU+SA+ZA+TR+GB+US+XM.P.A.M.770.A/all?startPeriod=2025-Q1&format=csv"),
 ("bis_dsr", B+"WS_DSR/Q.AR+AU+BR+CA+CN+FR+DE+IN+ID+IT+JP+KR+MX+RU+SA+ZA+TR+GB+US+XM.P/all?startPeriod=2025-Q1&format=csv"),
]
for name,url in P:
    t=time.time()
    try:
        raw=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=180).read().decode("utf-8","replace")
        rows=list(csv.DictReader(io.StringIO(raw)))
        print(f"== {name} OK {len(raw)} bytes {len(rows)} rows {time.time()-t:.1f}s")
        if rows:
            print("COLUMNS", list(rows[0].keys()))
            for k in rows[0]:
                if k in ("OBS_VALUE","TITLE","COMPILATION","SUPP_INFO_BREAKS","SOURCE_REF","DATAFLOW","STRUCTURE","STRUCTURE_ID","TIME_FORMAT"): continue
                vals=collections.Counter(r[k] for r in rows)
                if 1<len(vals)<=80: print(" ", k, dict(vals.most_common(80)))
            if 'TITLE' in rows[0]:
                print("  TITLES", list(dict.fromkeys(r['TITLE'] for r in rows))[:6])
    except Exception as e:
        print(f"== {name} FAIL {str(e)[:300]} {time.time()-t:.1f}s")
    sys.stdout.flush(); time.sleep(1)
