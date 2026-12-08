import urllib.request, json
out=open('data/probe_fert.txt','w')
def get(u, n=1500, data=None, hdr=None):
    out.write(f'\n===== {u}\n')
    try:
        h={'User-Agent':'Mozilla/5.0 theimbalance.net'}; h.update(hdr or {})
        r=urllib.request.urlopen(urllib.request.Request(u,data=data,headers=h),timeout=60)
        b=r.read(); out.write(f'status {r.status} bytes {len(b)}\n'); t=b.decode('utf-8','replace'); out.write(t[:n]+'\n'); return t
    except Exception as e: out.write('ERR '+repr(e)[:300]+'\n')
t=get('https://data.cdc.gov/resource/76vv-a7x8.json?$select=topic,topic_subgroup,indicator,count(*)&$group=topic,topic_subgroup,indicator&$limit=200',6000)
get("https://data.cdc.gov/resource/76vv-a7x8.json?$limit=12&$order=year_and_quarter%20DESC&race_ethnicity=All%20races%20and%20origins&topic_subgroup=General%20Fertility%20Rates",3000)
get("https://data.cdc.gov/resource/76vv-a7x8.json?$limit=12&$order=year_and_quarter%20DESC&race_ethnicity=All%20races%20and%20origins&indicator=Total%20Fertility%20Rate",3000)
# IMF weights
get('https://www.imf.org/external/datamapper/api/v1/NGDPD/USA/CHN/DEU/JPN/IND/GBR/FRA/ITA/CAN/BRA?periods=2025,2026',3000)
# StatCan core CPI vectors: CPI-trim, CPI-median, all-items excl food and energy
body=json.dumps([{"vectorId":v,"latestN":3} for v in (108785713,108785714,41690926,41690914)]).encode()
get('https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods',3000,data=body,hdr={'Content-Type':'application/json'})
# Eurostat demo_fmonth recent months
t=get('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_fmonth?format=JSON&lang=EN&geo=DE&geo=FR&geo=IT&sinceTimePeriod=2025',200)
if t:
    j=json.loads(t); d=j['dimension']; out.write(json.dumps({k:d[k]['category']['index'] for k in d})+'\n'+json.dumps(j['value'])+'\n')
t=get('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_gind?format=JSON&lang=EN&indic_de=LBIRTH&geo=DE&geo=FR&geo=IT&sinceTimePeriod=2023',200)
if t:
    j=json.loads(t); d=j['dimension']; out.write(json.dumps({k:d[k]['category']['index'] for k in d})+'\n'+json.dumps(j['value'])+'\n')
# INSEE monthly births France metro+DOM (idbank 000436391)
get('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/000436391?lastNObservations=4',1500)
out.close()
