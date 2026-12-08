import urllib.request, json, io, csv, ssl, traceback
out=open('data/probe_fert.txt','w')
def get(u, n=1500, hdr=None):
    out.write(f'\n===== {u}\n')
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=hdr or {'User-Agent':'Mozilla/5.0 theimbalance.net'}),timeout=60)
        b=r.read(); out.write(f'status {r.status} bytes {len(b)}\n'); t=b.decode('utf-8','replace'); out.write(t[:n]+'\n'); return t
    except Exception as e: out.write('ERR '+repr(e)[:300]+'\n')
C='USA;CHN;DEU;JPN;IND;GBR;FRA;ITA;CAN;BRA;EUU'
t=get(f'https://api.worldbank.org/v2/country/{C}/indicator/SP.DYN.TFRT.IN?format=json&per_page=20000&date=2015:2025',800)
if t:
    j=json.loads(t); last={}
    for r in j[1]:
        if r['value'] is not None: last.setdefault(r['countryiso3code'],(r['date'],r['value']))
    out.write('WB latest '+json.dumps(last)+'\n')
for g in ['fertility-rate-with-projections','children-born-per-woman','number-of-births-per-year','period-average-age-of-mothers','births-and-deaths-projected-to-2100']:
    t=get(f'https://ourworldindata.org/grapher/{g}.csv?v=1&csvType=full&useColumnShortNames=true',400)
    if t:
        rows=list(csv.reader(io.StringIO(t))); out.write(f'cols {rows[0]} n={len(rows)}\n')
        jp=[r for r in rows if r[0]=='Japan']; out.write(f'JP first {jp[:1]} last {jp[-3:]}\n')
        jp=[r for r in rows if r[0]=='Japan' and r[2] in ('2023','2024','2025','2050')]; out.write(f'JP sel {jp}\n')
# Eurostat
for ds,q in [('demo_find','indic_de=TOTFERRT&geo=DE&geo=FR&geo=IT&geo=EU27_2020&sinceTimePeriod=2018'),('demo_fmonth','geo=DE&geo=FR&geo=IT&sinceTimePeriod=2024-01'),('demo_gind','indic_de=LBIRTH&geo=DE&geo=FR&geo=IT&sinceTimePeriod=2020')]:
    t=get(f'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{ds}?format=JSON&lang=EN&{q}',300)
    if t:
        j=json.loads(t); 
        out.write('dims '+json.dumps({k:list(v['category']['index'])[:30] for k,v in j['dimension'].items()})+'\n')
        out.write('updated '+str(j.get('updated'))+' nvals '+str(len(j['value']))+'\n')
# CDC provisional natality
for u in ['https://data.cdc.gov/resource/76vv-a7x8.json?$limit=5&$order=year_and_quarter%20DESC&topic=Fertility%20Rate',
          'https://data.cdc.gov/resource/76vv-a7x8.json?$limit=3&$order=year_and_quarter%20DESC',
          'https://data.cdc.gov/api/views/76vv-a7x8.json']:
    get(u,1500)
# ONS
get('https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/birthsinenglandandwalesbirthregistrations',600)
# Japan e-Stat-free: MHLW vital stats
get('https://www.mhlw.go.jp/toukei/saikin/hw/jinkou/geppo/s_m/index.html',300)
# Statistics Canada births / TFR table 13-10-0418-01
get('https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods',200)
get('https://www150.statcan.gc.ca/t1/tbl1/en/dtl!downloadDbLoadingData-nonTraduit.action?pid=1310041801&latestN=5&startDate=&endDate=&csvLocale=en&selectedMembers=%5B%5B1%5D%2C%5B1%5D%2C%5B1%5D%5D&checkedLevels=',600)
# INSEE monthly births series (idbank 000436391)
get('https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/000436391?lastNObservations=6',900)
# Destatis GENESIS births monthly 12612-0002 (needs login?) 
get('https://www-genesis.destatis.de/genesisWS/rest/2020/data/tablefile?username=GAST&password=GAST&name=12612-0002&format=ffcsv&startyear=2025',600)
# UN WPP API
get('https://population.un.org/dataportalapi/api/v1/data/indicators/19/locations/392/start/2023/end/2026',600)
out.close()
