"""Comparable, dated observations for the ten-country monitor. Standard library only."""
import json
import math
import price_pace
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEN = ["USA", "CHN", "DEU", "JPN", "IND", "GBR", "FRA", "ITA", "CAN", "BRA"]
COUNTRIES = TEN + ["EU"]
EURO = {"DEU", "FRA", "ITA", "EU"}
ZONES = {"DEU": "DE", "FRA": "FR", "ITA": "IT"}
OID = {
    "gdp": ("NAD", "DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_G20"),
    "qna": ("NAD", "DSD_NAMAIN1@DF_QNA"),
    "cpi": ("TPS", "DSD_G20_PRICES@DF_G20_PRICES"),
    "prices": ("TPS", "DSD_PRICES@DF_PRICES_ALL"),
    "labor": ("TPS", "DSD_LFS@DF_IALFS_UNE_M"),
    "lf": ("TPS", "DSD_LFS@DF_IALFS_INDIC"),
    "kei": ("STES", "DSD_KEI@DF_KEI"),
    "cli": ("STES", "DSD_STES@DF_CLI"),
    "bts": ("STES", "DSD_STES@DF_BTS"),
    "fin": ("STES", "DSD_STES@DF_FINMARK"),
    "bop": ("TPS", "DSD_BOP@DF_BOP"),
}
URL = {k: "https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.SDD." + a +
          "&df%5Bds%5D=dsDisseminateFinalDMZ&df%5Bid%5D=" + u.replace("@","%40")
       for k, (a,u) in OID.items()}
URL.update({k: "https://data.bis.org/topics/" + v for k,v in
            {"policy":"CBPOL","house":"SPP","credit":"TOTAL_CREDIT","dsr":"DSR","reer":"EER","fx":"XRU","bis_cpi":"CPI"}.items()})
URL.update(euro="https://ec.europa.eu/eurostat/databrowser/view/ei_cphi_m/default/table?lang=en",
           JPN="https://www.e-stat.go.jp/en/", CHN="https://www.stats.gov.cn/english/PressRelease/",
           IND="https://www.mospi.gov.in/", BRA="https://www.bcb.gov.br/en/statistics",
           CAN="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810025601")
LOCAL = {"CHN":"NBS China","BRA":"BCB / IBGE","IND":"MoSPI","JPN":"e-Stat Japan","CAN":"Statistics Canada"}
POLICY = {"US":"Midpoint of the Federal Reserve target range.", "CN":"One-year loan prime rate from August 2019. Earlier observations use the official one-year lending rate.",
          "JP":"Bank of Japan policy rate, currently the overnight call rate target.", "XM":"Euro area. ECB deposit facility rate since September 2024, previously the main refinancing rate.",
          "GB":"Bank of England Bank Rate.", "IN":"Reserve Bank of India repo rate.", "CA":"Bank of Canada target overnight rate.", "BR":"Central bank Selic target."}
PRICES = {"core":"Core inflation", "food":"Food prices", "energy":"Energy prices", "serv":"Services prices"}
CORE = {"CHN":"Excludes food and energy.", "BRA":"Central bank smoothed trimmed mean, compounded over 12 months.",
        "JPN":"Excludes fresh food. See also the measure excluding fresh food and energy.",
        "CAN":"Excludes food and energy.", "USA":"Excludes food and energy.", "GBR":"Core CPIH includes owner-occupier housing costs and excludes energy, food, alcohol and tobacco. Headline inflation uses CPI."}
LABOR = {"CHN":"Surveyed urban unemployment. Coverage differs from national labor force measures.",
         "IND":"PLFS, ages 15 and over, current weekly status.", "BRA":"PNAD Contínua. Three months ending in the indicated month."}
# Name, compact table header and period. Each entry also appears in the comparator.
COLUMNS = {
    "gdp":("Real GDP","4 quarters"), "ann":("GDP pace","Annualized"), "cpi":("Inflation","12 months"),
    "core":("Core","12 months"), "unemp":("Jobless rate","Labor force"), "policy":("Policy rate","Latest"), "y10":("10-year","Bond yield"),
    "hh":("Households","4 quarters"), "gov":("Government","4 quarters"), "inv":("Investment","4 quarters"),
    "exp":("Exports","4 quarters"), "imp":("Imports","4 quarters"), "deflator":("GDP prices","4 quarters"),
    "ip":("Industry","12 months"),"retail":("Retail","12 months"), "cli":("Leading","Index"),
    "bconf":("Business","Confidence"),"cconf":("Consumers","Confidence"), "mfg":("Factories","12 months"),
    "jobs":("Jobs","4 quarters"),"emp":("Employed","Age 15–64"),"part":("Active","Age 15–64"),
    "youth":("Youth","Jobless rate"),"earn":("Earnings","1 year"),"realw":("Real pay","1 year"),
    "food":("Food","12 months"),"energy":("Energy","12 months"),"serv":("Services","12 months"),"house":("Real housing","4 quarters"),
    "stocks":("Shares","12 months"),"fx":("FX vs USD","12 months"),"reer":("Real FX","12 months"),
    "ca":("Current acct.","% of GDP"), "debt":("Public debt","% of GDP"),"credit":("Private debt","% of GDP"),
    "cpi3":("CPI pace","3-mo ann."),"core3":("Core pace","3-mo ann."),"realrate":("Policy − CPI","Same month"),
    "dsr":("Debt service","% of income"), "exports":("Goods out","12 months"),"imports":("Goods in","12 months"),
}
TABS = {"Key indicators":"gdp cpi unemp policy core y10 ann","Growth":"gdp hh gov inv exp imp deflator",
        "Activity":"ip mfg retail cli bconf cconf","Jobs & pay":"unemp youth jobs emp part earn realw",
        "Prices":"cpi core food energy serv deflator house","Markets":"policy y10 stocks fx reer house",
        "Debt & trade":"debt credit dsr ca exports imports"}
INFLATION_TABS = {"Inflation":"cpi core cpi3 core3 food energy",
                  "By category":"cpi food energy serv core",
                  "Policy rates":"cpi policy realrate"}
SECTIONS = {"growth":"Growth & demand", "labor":"Jobs & pay", "prices":"Prices", "markets":"Rates & markets",
            "activity":"Activity & surveys", "external":"Debt & trade"}


def read(path):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return {}


def shift(p, n):
    q = "-Q" in p
    base = 4 if q else 12
    y,k = divmod(int(p[:4])*base+int(p[5:].lstrip("Q"))-1+n,base)
    return f"{y}-Q{k+1}" if q else f"{y}-{k+1:02d}"


def delta(s, annual=True, inv=False):
    out = {}
    for p,v in s.items():
        prior = shift(p,-(4 if "-Q" in p else 12) if annual else -1)
        if s.get(prior) and v:
            out[p] = 100*((s[prior]/v if inv else v/s[prior])-1)
    return out


def deflate(wages, cpi):
    adj = {}
    for p,w in wages.items():
        periods = [p] if "-Q" not in p else [f"{p[:4]}-{int(p[-1])*3-j:02d}" for j in (2,1,0)]
        if all(t in cpi for t in periods):
            adj[p] = 100*((100+w)/(100+sum(cpi[t] for t in periods)/len(periods))-1)
    return adj


def tidy(s, today):
    out = {}
    for p,x in (s or {}).items():
        if not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2]|Q[1-4])",p) or p<"2015":
            continue
        if not isinstance(x,(float,int)) or isinstance(x,bool) or not math.isfinite(x):
            raise ValueError(f"Invalid observation {p}")
        if int(p[:4])>today.year or (int(p[:4])==today.year and
                (int(p[-1]) if "-Q" in p else int(p[-2:])) > ((today.month+2)//3 if "-Q" in p else today.month)):
            raise ValueError(f"Future observation {p}")
        out[p]=round(x,4)
    if len({("-Q" in p) for p in out})>1:
        raise ValueError("Mixed frequencies")
    return dict(sorted(out.items()))


def boj_rate(jp):
    """Daily BOJ rate, read as on the Japan page: basic loan rate less 0.25 point."""
    from japan import _boj
    try:
        loan = _boj(str(jp), "basic_loan")["MADR1Z@D"]
        status = read(Path(jp).parent / "status.json")
    except (OSError, ValueError, KeyError, AssertionError):
        return None
    data = {day: round(x-.25, 2) for day, x in loan.items() if day >= "2024-08-01"}
    if not data:
        return None
    fresh = status.get("ok") and "bojapi" not in status.get("stale_sources", [])
    return dict(data=data, source="Bank of Japan", url="https://www.stat-search.boj.or.jp/index_en.html",
                status="ok" if fresh else "cached", verified=status.get("run_date_jst") if fresh else None)


def country(G, N, X, W, jp, code, today):
    series = G["series"]
    name,oa,ca,ya,ba,cur,pa = G["countries"][code]
    bis = ZONES.get(code,ba)
    nat = N.get("series",{})
    extra = X.get("series",{}).get(code,{})
    bundle = {}

    def series_at(path):
        d=series
        for key in path.split("."):
            d=d.get(key,{})
        return d.get("data",d)

    def add(key,section,title,desc,s,feed,meta=None,unit="%",digits=1,source=None,url=None,stamp=None):
        vals=tidy(s,today)
        if not vals:
            return
        p=max(vals)
        freq="Q" if "-Q" in p else "M"
        age=(today.year-int(p[:4]))*12+today.month-(int(p[-1])*3 if freq=="Q" else int(p[-2:]))
        if age>(15 if freq=="Q" else 8):
            return
        meta=meta or {}
        link=url or meta.get("url") or URL[feed]
        if not link.startswith("https://"):
            link=URL[feed]
        item=dict(label=title,section=section,note=desc,data=vals,unit=unit,digits=digits,freq=freq,
                  source=source or LOCAL.get(feed) or ("OECD" if feed in OID else "Eurostat" if feed=="euro" else "BIS"),
                  url=link,status=meta.get("status","snapshot"),verified=meta.get("verified"),
                  late=bool(meta.get("stale")) or age>(8 if freq=="Q" else 3))
        if stamp and stamp[:7]==p:
            item["stamp"]=stamp
            item["late"]=(today-date.fromisoformat(stamp)).days>21
        if key not in bundle or p>=max(bundle[key]["data"]):
            bundle[key]=item

    def info(path):
        return G.get("provenance",{}).get(path,{})
    def standard(key,section,title,desc,path,feed,fn=None,**kw):
        s=series_at(path)
        if s:
            add(key,section,title,desc,fn(s) if fn else s,feed,info(path),**kw)
    def national(key,section,title,desc,raw,fn=None):
        v=nat.get(raw,{}).get(code,{})
        s=v.get("data",v)
        if not s:
            return
        s=fn(s) if fn else s
        if key in bundle and (not s or max(s)<max(bundle[key]["data"])):
            return
        if key=="cpi" and key in bundle:
            # Keep prior years of the same annual national CPI rate.
            s={**bundle[key]["data"],**s}
        add(key,section,title,desc,s,code,N.get('provenance',{}).get(code,{}).get(raw,{}))

    def direct(key,section,title=None):
        item=extra.get(key)
        if not item:
            return
        v=item["data"]
        if key in bundle and max(v)<max(bundle[key]["data"]):
            return
        add(key, section, title or item["label"], item["description"],v,"kei",item,
            unit=item.get("unit","%"),digits=2 if key in ("y10","y2","spread") else 1,
            source=item["source"],url=item["url"])

    standard("gdp","growth","Real GDP growth","Change from the same quarter a year earlier. Seasonally adjusted.",
             f"gdp.yy.{oa}","gdp")
    standard("ann","growth","Real GDP at an annual rate","Growth from the previous quarter, compounded for four quarters. This is a pace, not a forecast.",
             f"gdp.qq.{oa}","gdp",lambda s:{p:100*((1+x/100)**4-1) for p,x in s.items()})
    standard("qoq","growth","Real GDP, quarter over quarter","Change from the previous quarter without annualizing.",
             f"gdp.qq.{oa}","gdp")
    for k,label in (("hh","Household consumption"),("gov","Government consumption"),("inv","Fixed investment"),("exp","Exports"),("imp","Imports")):
        standard(k,"growth",label,"Real change over four quarters. This is the component’s own growth rate.",
                 f"gdp.{k}_yy.{oa}","gdp")
    standard("nominal","growth","Nominal GDP growth","Change over four quarters at current prices.",f"gdp_nom.{oa}","qna",delta)
    standard("deflator","prices","GDP price deflator","Change in the price of domestic output over four quarters.",f"gdp_defl.{oa}","qna",delta)
    standard("unemp","labor","Unemployment rate","Unemployed people as a share of the labor force, seasonally adjusted.",f"unemp.{oa}","labor")
    national("unemp","labor","Unemployment rate",LABOR.get(code,""),"unemp")
    standard("youth","labor","Youth unemployment","Unemployment rate among 15–24 year olds in the labor force.",f"youth.{oa}","labor")
    for k,raw,label in (("emp","emp_rate","Employment rate"),("part","part_rate","Labor force participation")):
        standard(k,"labor",label,"Share of the population aged 15–64, seasonally adjusted.",f"{raw}.{oa}","lf")
    standard("jobs","labor","Employment growth","Change in persons employed over four quarters.",f"emp_q.{oa}","kei",delta)
    standard("earn","labor","Hourly earnings","Manufacturing hourly earnings, change from a year earlier.",f"earn_yy.{oa}","kei")
    national("earn","labor","Average usual earnings","PNAD Contínua. Nominal monthly earnings in all jobs, three months ending on the indicated month versus the same period a year earlier.","earn_yy")
    national("realw","labor","Real earnings growth","PNAD Contínua. IBGE’s inflation-adjusted monthly earnings in all jobs, three months ending on the indicated month versus the same period a year earlier.","realw_yy")
    standard("ulc","labor","Unit labor costs","Labor costs per unit of output, change over four quarters.",f"ulc_yy.{oa}","kei")

    if code not in EURO and not (code=="USA" and extra.get("cpi")):
        standard("cpi","prices","Consumer inflation","All-items consumer price index, change over 12 months.",f"cpi_yy.{ca}","cpi")
        standard("cpi","prices","Consumer inflation","National CPI, change over 12 months.",f"bis_cpi_yy.{bis}","bis_cpi")
        national("cpi","prices","Consumer inflation","National all-items CPI, change over 12 months. Prior annual rates include OECD history.","cpi_yy")
    # Never let the apparent freshness of national CPI override harmonised
    # euro-area/EU comparisons. Only Eurostat HICP is in scope for these rows.
    for k,title in PRICES.items():
        if code in EURO:
            continue
        note=CORE.get(code,"Core consumer prices.") if k=="core" else "Consumer price category."
        if code=="BRA" and k=="food":
            note="Brazilian IPCA food and beverages group."
        if code=="IND" and k=="food":
            note="Food and beverages, combined rural and urban CPI."
        if code=="GBR" and k in ("core","serv"):
            title="Core CPIH" if k=="core" else "Services prices (CPIH)"
            if k=="serv":
                note="Services component of CPIH, the index including owner-occupier housing costs."
        direct_basket = ((code in {"USA","CAN"} and k in extra)
                         or (k=="core" and code in {"JPN","BRA","USA","CAN"})
                         or (k=="food" and code in {"IND","BRA"} and code in nat.get("food",{})))
        if not direct_basket:
            standard(k,"prices",title,note+" Change over 12 months.",f"{k}.{ca}","prices")
        national(k,"prices",title,note+" Change over 12 months.",k)
    if code in EURO:
        for k,title in dict(cpi="Consumer inflation",**PRICES).items():
            desc="Harmonized consumer price index (HICP), change over 12 months."
            if k=="core":
                desc+=" Excludes energy, food, alcohol and tobacco."
            standard(k,"prices",title,desc,f"eu_yy_{'all' if k=='cpi' else k}.{ca}","euro")
    if code=="CAN":
        cc=W.get("can_core",{})
        for k in ("trim","median"):
            if W.get("can_core_meta",{}).get(k,{}).get("status") in ("ok","cached"):
                add(k,"prices","CPI-"+k,"Bank of Canada core measure, change over 12 months.",cc.get(k),"CAN",W["can_core_meta"][k])
    if code=="JPN":
        status=read(jp.parent/"status.json")
        verified=status.get("run_date_jst")
        for key,section,label,raw,note in (
            ("cpi","prices","Consumer inflation","cpi_yy","All items, 12-month change."),
            ("core","prices","Core inflation","cpi_core_yy",CORE["JPN"]+" Change over 12 months."),
            ("cc","prices","Core excluding energy","cpi_cc_yy","Excludes fresh food and energy. Change over 12 months."),
            ("xfe","prices","CPI excluding food and energy","cpi_xfe_yy","Change over 12 months."),
            ("unemp","labor","Unemployment rate","ur","Seasonally adjusted share of the labor force."),
            ("earn","labor","Total cash earnings","tce_yy","Change over 12 months, including bonuses."),
            ("basepay","labor","Scheduled earnings","sched_yy","Base pay, change over 12 months."),
            ("realw","labor","Real wages","realw_yy","Official inflation-adjusted pay, change over 12 months."),
            ("households","activity","Real household spending","hh_real_yy","Change from the same month a year earlier.")):
            vals={t[:4]+"-"+t[4:6]:float(v) for t,v in read(jp/"estat"/raw)
                  if re.fullmatch(r"\d{4}(0[1-9]|1[0-2])00",t) and v not in ("",None)}
            ok=status.get("ok") and "estat" not in status.get("stale_sources",[])
            add(key,section,label,note,vals,"JPN",dict(verified=verified if ok else None,status="ok" if ok else "cached"))
    for k in ("cpi","core","food","energy","serv","cpi3","core3","pce","pce_core","pce3","pce_core3"):
        direct(k,"prices",{"cpi":"Consumer inflation","core":"Core inflation"}.get(k))
    for k in ("unemp","payrolls","earn_yy","productivity"):
        direct(k,"growth" if k=="productivity" else "labor")
    if "earn_yy" in bundle:
        bundle["earn"]=bundle.pop("earn_yy")
    if code not in {"BRA","JPN"} and "earn" in bundle and "cpi" in bundle and "realw" not in bundle:
        pay,prices=bundle["earn"],bundle["cpi"]
        add("realw","labor","Real earnings growth","Earnings growth adjusted by the change in headline consumer prices over the same year. Quarterly series use the average of three monthly inflation rates.",
            deflate(pay["data"],prices["data"]),"kei",dict(verified=min(pay["verified"] or "",prices["verified"] or ""),
            status="cached" if "cached" in [pay["status"],prices["status"]] else "derived"),
            source=pay["source"]+" + CPI",url=pay["url"])

    # Monthly end-of-period policy history plus a dated reading for the open month.
    pm, pd = series_at("policy_m."+pa), series_at("policy_d."+pa)
    hist = dict(pm)
    stamp = None
    # A daily quote is a point-in-time update, never a substitute for missing month-ends.
    if pd and max(pd)[:7]>max(pm,default=""):
        stamp=max(pd)
        hist[stamp[:7]]=pd[stamp]
    rate_info=info(("policy_d." if stamp else "policy_m.")+pa)
    details=POLICY[pa]+" BIS month-end history with the latest daily observation where available."
    feed="policy"
    source=None
    # BIS can trail a decision by a week, so prefer a newer central bank reading.
    quote=(boj_rate(jp) if code=="JPN" else X.get("series",{}).get("EU",{}).get("policy")
           if pa=="XM" else extra.get("policy"))
    if quote:
        day=max(quote["data"])
        if day>=(stamp or max(hist,default="")) and day[:7]>max(pm,default=""):
            hist=dict(pm)
            hist[day[:7]]=quote["data"][day]
            stamp=day
            rate_info=quote
            details=POLICY[pa]+" Latest quote checked on the date shown. Earlier observations from BIS. Gaps are left blank."
            source=quote.get("source","Reserve Bank of India")+" / BIS"
    if hist:
        add("policy","markets","Policy rate",details,hist,feed,rate_info,stamp=stamp,digits=3 if code=="USA" else 2,
            source=source)
    area="Euro area benchmark. " if code=="EU" else ""
    if code=="BRA":
        standard("tjlp","markets","Long-term lending rate (TJLP)","Brazil’s administered long-term financing rate, set quarterly. Excluded from government bond comparisons.",f"y10.{ya}","fin",digits=2)
    else:
        standard("y10","markets","10-year bond yield",area+"Monthly benchmark yield. National reporting conventions vary.",f"y10.{ya}","fin",digits=2)
    for k in ("y10","y2","spread"):
        direct(k,"markets")
    standard("r3m","markets","Three-month money rate",area+"Short-term interbank rate, monthly average.",f"r3m.{ya}","fin",digits=2)
    stocks=series_at("stocks."+ya)
    if len(set(list(stocks.values())[-6:]))>1:
        standard("stocks","markets","Share prices",area+"Local share price index, change over 12 months. Excludes dividends.",f"stocks.{ya}","fin",delta)
    if cur!="USD":
        standard("fx","markets",cur+" against the dollar","Change in the dollar value of the currency from a year earlier. Positive means appreciation. Monthly averages.",
                 f"fx_m.{cur}","fx",lambda s:delta(s,inv=True))
    standard("reer","markets","Real effective exchange rate", area+"Broad trade-weighted exchange rate adjusted for prices, change over 12 months. Positive means appreciation.",
             f"reer.{bis}","reer",delta)
    # EU-27 consumer prices cannot be paired with a euro-area policy rate.
    if code != "EU" and "policy" in bundle and "cpi" in bundle:
        price=bundle["cpi"]
        # A recent daily quote may come from a different source or vintage
        # than the completed month-ends used in this historical comparison.
        monthly_info=info("policy_m."+pa)
        verified=min(monthly_info.get("verified") or "",price["verified"] or "") or None
        cached="cached" in (monthly_info.get("status"),price["status"])
        spread={p:v-price["data"][p] for p,v in pm.items() if p in price["data"] and p<today.isoformat()[:7]}
        add("realrate","markets","Policy rate less inflation","Policy rate minus headline inflation for the same month. This is a backward-looking comparison.",spread,"policy",
            dict(status="cached" if cached else "derived",verified=verified,
                 stale=monthly_info.get("stale",False) or price["late"]),
            unit="pp",digits=2,source="BIS + "+price["source"]+" prices" if price["source"]!="BIS" else "BIS")

    for k,title,desc,path,feed in (
        ("house","Real house prices","Residential prices adjusted for inflation, change over four quarters.","house_real_yy","house"),
        ("credit","Private debt","Credit to the private nonfinancial sector from all lenders, at market value, as a share of GDP.","credit_gdp","credit"),
        ("debt","Government debt","General government credit at nominal value from all lenders, as a share of GDP. BIS series adjusted for breaks.","gov_debt","credit"),
        ("dsr","Debt service ratio","Interest and principal payments as a share of private nonfinancial sector income.","dsr","dsr")):
        standard(k,"prices" if k=="house" else "external",title,area+desc,path+"."+bis,feed)
    standard("ca","external","Current account balance","Quarterly balance as a share of GDP. Positive is a surplus.",f"ca_gdp.{ca}","bop")
    for k in ("exports","imports"):
        standard(k,"external","Goods "+k,"Value of merchandise "+k+" in current US dollars, change over 12 months.",k+"."+oa,"kei",delta)
    if G.get("provenance"):
        standard("ip","activity","Industrial production","Industry excluding construction. Output change over 12 months.",f"ip_yy.{oa}","kei")
        standard("mfg","activity","Manufacturing output","Manufacturing production, change over 12 months.",f"mfg_yy.{oa}","kei")
    standard("retail","activity","Retail sales volume","Retail trade volume, change over 12 months.",f"retail_yy.{oa}","kei")
    for raw,method in (("ip_ix",delta),("ip_yy",None)):
        national("ip","activity","Industrial production",("Real value added of industrial firms above the size threshold. " if code=="CHN" else "")+"Change over 12 months.",raw,method)
    national("retail","activity","Retail sales volume","Volume change over 12 months.","retail_ix",delta)
    national("retail","activity","Retail sales value","Nominal change over 12 months. China reports January and February jointly.","retail_yy")
    for k,label in (("cli","Leading indicator"),("bconf","Business confidence"),("cconf","Consumer confidence")):
        standard(k,"activity",label,"OECD standardized index. The long-run reference is 100.",k+"."+oa,"cli",unit="index")
    for k,label in (("ob","Order books"),("pr","Production trend"),("em","Expected hiring"),("sp","Expected selling prices"),("xr","Export orders")):
        standard("bts_"+k,"activity",label,"Manufacturing survey balance. Positive responses less negative responses in percentage points.","bts_"+k+"."+oa,"bts",unit="pp")
    for i,item in enumerate(N.get("extra",{}).get(code,[])):
        if item["kind"]=="focus":
            continue
        section={"inflation":"prices","pipeline":"prices","wages":"labor","gdp":"growth"}.get(item["sec"],item["sec"])
        if section not in SECTIONS:
            continue
        n=item["label"].replace("; 50 = no change",", 50 = no change")
        title=n.split(" (")[0].split(", on a year")[0]
        if item["kind"]=="yyq":
            n += ". National year-on-year measure, without OECD seasonal adjustment."
            title += " · national series"
        if item["kind"]=="ytd":
            n+=". Cumulative change from the same period of the prior year."
        unit="index" if item["kind"]=="ix" or not item["unit"] else item["unit"]
        key="youth" if section=="labor" and "Youth" in n else "local"+str(i)
        add(key,section,title,n,item["data"],code,item.get("provenance"),unit=unit,source=item["src"])
    price_pace.augment(G,jp,code,today,bundle)
    return {"name":name,"items":bundle}


def payload(G, jp, root=ROOT, today=None):
    today=today or date.today()
    directory=Path(root)/"data"
    n,x,w=[read(directory/filename) for filename in ("national.json","vitals_extra.json","world.json")]
    countries={c:country(G,n,x,w,Path(jp),c,today) for c in COUNTRIES}
    for code,row in countries.items():
        if not {"gdp","ann","cpi","unemp","policy","tjlp" if code=="BRA" else "y10"} <= row["items"].keys():
            raise ValueError("Missing essential series for "+code)
    dates=[G["asOf"],n.get("asOf"),x.get("checked")]
    return dict(countries=countries,checked=min(d for d in dates if d),columns=COLUMNS,
                tabs={k:v.split() for k,v in TABS.items()},sections=SECTIONS,
                flagged=sum(int(s["status"]=="cached") for c in countries.values() for s in c["items"].values()))


def pages(G,jp,output,today=None,*,data=None):
    """Render all linked routes from a single checked snapshot. No live requests at page load."""
    import hashlib
    import html
    from urllib.parse import quote
    import world
    if data is None:
        data=payload(G,jp,today=today)
    root=ROOT/"site"
    folder=Path(output)/"g20"
    folder.mkdir(exist_ok=True,parents=True)
    assets=[]
    for filename in ["vitals.css","vitals-plot.js","vitals.js"]:
        content=(root/filename).read_bytes()
        if filename=="vitals.js":
            content=content.replace(b"/*inflation*/",(root/"inflation.js").read_bytes())
        elif filename=="vitals.css":
            content+=b"\n"+(root/"inflation.css").read_bytes()
        (folder/filename).write_bytes(content)
        url="/g20/"+quote(filename)+"?v="+hashlib.sha256(content).hexdigest()[:10]
        assets.append(f'<link rel="stylesheet" href="{url}">' if filename.endswith("css") else f'<script defer src="{url}"></script>')
    countries=data["countries"]
    names={c:v["name"] for c,v in countries.items()}
    # Preserve the original population reference, separate from the monthly dashboard.
    fertility=[]
    W=read(ROOT/"data/world.json")
    for code in COUNTRIES:
        v,p,src,link,*_=world._latest(code,W)
        wb=W.get("wb",{}).get("tfr",{}).get(code,{})
        if v is None and wb:
            p=max(wb)
            v,src,link=wb[p],"World Bank","https://data.worldbank.org/indicator/SP.DYN.TFRT.IN"
        if v is not None:
            fertility.append([code,v,str(p),src,link])
    for route in [""]+COUNTRIES+["inflation"]:
        infl = route=="inflation"
        code = "" if infl else route
        name=names[code] if code else "The Big Economies"
        if infl:
            name = "Global Inflation"
        path="/g20/"+(route.lower()+"/" if route else "")
        rows=[]
        if code:
            subset={code:countries[code]}
        else:
            subset={c:{"name":v["name"],"items":{k:s for k,s in v["items"].items() if k in COLUMNS}}
                    for c,v in countries.items()}
        if infl:
            columns = set(" ".join(INFLATION_TABS.values()).split())
            subset={c:{"name":v["name"],"items":{k:s for k,s in v["items"].items() if k in columns}}
                    for c,v in subset.items()}
        for c,row in subset.items():
            cells=[]
            for k in (INFLATION_TABS["Inflation"] if infl else TABS["Key indicators"]).split():
                item=row["items"].get(k)
                if not item:
                    cells.append("<td>—</td>")
                else:
                    p=max(item["data"])
                    cells.append(f'<td>{item["data"][p]:.{item["digits"]}f}% <small>{item.get("stamp",p)}</small></td>')
            rows.append(f'<tr><th><a href="/g20/{c.lower()}/">{html.escape(names[c])}</a></th>{"".join(cells)}</tr>')
        keys = (INFLATION_TABS["Inflation"] if infl else TABS["Key indicators"]).split()
        column_html = "".join(f"<th>{html.escape(COLUMNS[k][0])} · {html.escape(COLUMNS[k][1])}</th>" for k in keys)
        fallback=(f'<h1>{html.escape(name)}</h1><p>Enable JavaScript for interactive charts and source details.</p>'
                  f'<div class="scroll"><table><thead><tr><th>Economy</th>{column_html}</tr></thead>'
                  '<tbody>'+"".join(rows)+'</tbody></table></div>')
        count=sum(s["status"]=="cached" for row in subset.values() for s in row["items"].values())
        view=dict(data,countries=subset,flagged=count,code=code,names=names,fertility=[] if route else fertility)
        if not route:
            view["index"]={c:{k:s["label"] for k,s in v["items"].items()} for c,v in countries.items()}
        if infl:
            view.update(inflation=world.inflation_summary(data),tabs={k:v.split() for k,v in INFLATION_TABS.items()})
        model=json.dumps(view,
                         ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
        body=(f'<main id="vitals"><div id="screen">{fallback}</div><div id="notice" role="status"></div>'
              f'<script type="application/json" id="vdata">{model}</script></main>')
        title=name+(" · The Big Economies" if code else "")+" · Tyler Horn"
        desc=(f"Track {name} with dated charts and tables for GDP, prices, employment, interest rates and trade." if code
              else "Compare ten economies and the European Union with dated indicators, country dashboards and downloadable historical charts.")
        if infl:
            desc="Compare headline and core inflation, recent price changes, policy rates and inflation trends across ten major economies and the European Union."
        yield path,title,desc,body,"".join(assets)
