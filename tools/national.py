"""National indicators to supplement harmonized OECD feeds.
Brazil (central bank SGS and IBGE SIDRA), India (MoSPI's public data service) and China (NBS press releases).
Writes data/national.json atomically. A failed indicator retains its last validated observations."""
import json, os, re, time, html as H, urllib.request
from datetime import date, timedelta
from pathlib import Path
import tempfile, math, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "national.json")
UA = {"User-Agent": "Mozilla/5.0 (theimbalance.net Big Economies; tyler@theimbalance.net)"}
problems = []

def get(url, data=None, headers=None, timeout=18, tries=2):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(3 * (i + 1))

OLD, S, X = {}, {}, {}
TODAY = date.today()
def put(key, area, data, freq=None):
    if not data: return
    data = dict(sorted(data.items()))
    S.setdefault(key, {})[area] = {"freq": freq, "data": data} if freq else data
def extra(code, sec, label, data, kind="yy", src="", unit="%"):
    if data: X.setdefault(code, []).append({"sec": sec, "label": label, "kind": kind, "src": src, "unit": unit, "data": dict(sorted(data.items()))})
def compound12(m):
    """12-month change from monthly % changes"""
    ks = sorted(m); out = {}
    for i in range(11, len(ks)):
        w = ks[i - 11:i + 1]
        if _mdiff(w[0], w[-1]) != 11: continue
        p = 1
        for k in w: p *= 1 + m[k] / 100
        out[ks[i]] = round((p - 1) * 100, 2)
    return out
def _mdiff(a, b): return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])
def yoy(s):
    out = {}
    for k, v in s.items():
        a = s.get(f"{int(k[:4]) - 1}{k[4:]}")
        if a: out[k] = round((v / a - 1) * 100, 2)
    return out
def section(name, fn):
    try: return fn()
    except Exception as e:
        problems.append(f"{name}: {type(e).__name__}")

# ======================= Brazil =======================
def sgs(code, start="01/01/2015"):
    j = json.loads(get(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json&dataInicial={start}"))
    out = {}
    for r in j:
        d, m_, y = r["data"].split("/")
        if f"{y}-{m_}" in out: raise ValueError("Duplicate month")
        out[f"{y}-{m_}"] = float(r["valor"])
    return out
BRA_RATES = {
    # PNAD Contínua. IBGE reports nominal and real annual changes for the
    # *same rolling quarter*. A single month's CPI is an incompatible deflator.
    "earn_yy": "/t/6390/n1/all/v/8826/p/last%20144",
    "realw_yy": "/t/6390/n1/all/v/8837/p/last%20144",
    "food": "/t/7060/n1/all/v/2265/p/last%2084/c315/7170",
}


def sidra(path):
    j = json.loads(get("https://apisidra.ibge.gov.br/values" + path))
    hdr, rows = j[0], j[1:]
    pk = next(k for k, v in hdr.items() if k.endswith("C") and ("Mês" in v or "Trimestre" in v))
    out = {}
    for r in rows:
        if r["D1C"] != "1" or r["D2C"] != path.split("/v/")[1].split("/")[0]:
            raise ValueError("Unexpected geography or measure")
        if path in BRA_RATES.values():
            if path == BRA_RATES["food"]:
                if r.get("D4C") != "7170":
                    raise ValueError("Wrong IPCA category")
                # The new IPCA classification begins January 2020. Its first
                # 11 months have no officially published 12-month change.
                if r[pk] < "202012" and r["V"] == "...":
                    continue
            if r.get("MN") != "%" or not re.fullmatch(r"\d{6}", r[pk]):
                raise ValueError("Unexpected SIDRA period or unit")
        month = f"{r[pk][:4]}-{r[pk][4:6]}"
        if month in out: raise ValueError("Duplicate month")
        out[month] = float(r["V"])
    if path in BRA_RATES.values():
        dates = sorted(out)
        if len(dates) < 12 or any(_mdiff(a,b) != 1 for a,b in zip(dates,dates[1:])):
            raise ValueError("Incomplete SIDRA history")
    return out
def brazil():
    c = "BRA"
    section("Brazil unemployment", lambda: put("unemp", c, sgs(24369), "M"))                                       # PNAD Contínua, rolling three months
    ms = section("Brazil core", lambda: sgs(4466)) or {}
    ex0 = section("Brazil EX0", lambda: sgs(11427)) or {}
    put("core", c, compound12(ms))
    extra(c, "inflation", "Core, exclusion measure EX0 (BCB)", compound12(ex0), "yy", "BCB")
    for key, path in BRA_RATES.items():
        section("Brazil "+key, lambda key=key, path=path: put(key, c, sidra(path)))
    section("Brazil industrial production", lambda: put("ip_ix", c, sidra("/t/8888/n1/all/v/12607/p/last%2060/c544/129314")))  # PIM-PF, seasonally adjusted
    section("Brazil retail", lambda: put("retail_ix", c, sidra("/t/8880/n1/all/v/7170/p/last%2060/c11046/56734")))
    ibc = section("Brazil IBC", lambda: sgs(24364))
    extra(c, "activity", "IBC-Br, the central bank's monthly GDP proxy (index)", ibc, "ix", "BCB")
    ca = section("Brazil current account", lambda: sgs(23079))
    extra(c, "external", "Current account, past 12 months, % of GDP (BCB, monthly)", ca, "lvl", "BCB")
    # market inflation expectations (Focus survey): median for this year and next
    q = ("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$top=40&$orderby=Data%20desc&$format=json"
         "&$filter=Indicador%20eq%20'IPCA'%20and%20baseCalculo%20eq%200")
    vals = json.loads(get(q))["value"]
    if vals:
        d0 = vals[0]["Data"]; latest = {v["DataReferencia"]: v["Mediana"] for v in vals if v["Data"] == d0}
        X.setdefault(c, []).append({"sec": "pipeline", "label": "Economists expect (BCB Focus survey, median)", "kind": "focus", "src": "BCB",
                                    "asof": d0, "data": dict(sorted(latest.items()))})

# ======================= India =======================
class MoSPI:
    """MoSPI's public data service (Model Context Protocol over HTTP). No key needed."""
    URL = "https://mcp.mospi.gov.in/"
    def __init__(s):
        s.sid, s.n = None, 0
        s.call("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "theimbalance", "version": "1"}})
    def call(s, method, params):
        s.n += 1
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if s.sid: h["Mcp-Session-Id"] = s.sid
        req = urllib.request.Request(s.URL, data=json.dumps({"jsonrpc": "2.0", "id": s.n, "method": method, "params": params}).encode(), headers={**UA, **h})
        with urllib.request.urlopen(req, timeout=25) as r:
            s.sid = r.headers.get("Mcp-Session-Id") or s.sid
            body = r.read().decode("utf-8", "replace")
        for line in body.splitlines():
            if line.startswith("data:"): return json.loads(line[5:])
        return json.loads(body)
    def data(s, dataset, **filters):
        r = s.call("tools/call", {"name": "get_data", "arguments": {"dataset": dataset, "filters": {k: str(v) for k, v in filters.items()}}})
        txt = r["result"]["content"][0]["text"]
        j = json.loads(txt)
        if "error" in j: raise ValueError("No valid MoSPI result")
        return j
def _rows(j):
    d = j.get("data", j)
    if isinstance(d, dict): d = d.get("data") or d.get("records") or d.get("rows") or []
    return d if isinstance(d, list) else []
MON = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"])}
def _period(r):
    y = r.get("year") or r.get("Year"); m = r.get("month") or r.get("Month") or r.get("month_code") or r.get("month_name")
    if y is None or m is None: return None
    m = MON.get(str(m).strip().lower(), m)
    try: return f"{int(str(y)[:4])}-{int(m):02d}"
    except Exception: return None
def _num(r, *keys):
    for k in keys:
        if k in r and r[k] not in (None, "", "-", "NA"):
            try: return float(str(r[k]).replace(",", ""))
            except Exception: pass
    return None
def india():
    c = "IND"; m = MoSPI()
    # unemployment, monthly PLFS, current weekly status, ages 15+, all persons, rural + urban
    ur, yu = {}, {}
    for age, dest in ((1, ur), (2, yu)):
        j = section(f"India PLFS {age}", lambda: m.data("PLFS", indicator_code=3, frequency_code=3,
                    year="all", age_code=age, gender_code=3, sector_code=3, limit=100)) or {}
        for r in _rows(j):
            if r.get("state") != "All India" or r.get("gender") != "person" or r.get("sector") != "rural + urban": continue
            if r.get("AgeGroup") != ("15 years and above" if age==1 else "15-29 years"): continue
            if not str(r.get("indicator")).startswith("UR ("): continue
            p = _period(r); v = _num(r, "value", "Value", "ur", "UR")
            if p and v is not None: dest[p] = v
    put("unemp", c, ur, "M")
    extra(c, "labor", "Youth unemployment, ages 15–29 (PLFS)", yu, "lvl", "MoSPI")
    # industrial production, new 2022-23 base
    ipi = {}
    for yr in (date.today().year - 2, date.today().year - 1, date.today().year):
        j = section(f"India IIP {yr}", lambda: m.data("IIP", base_year="2022-23", frequency="Monthly", year=yr, type="General", limit=50)) or {}
        for r in _rows(j):
            if r.get("base_year") != "2022-23" or r.get("category") != "General": continue
            p = _period(r); v = _num(r, "index", "Index", "index_value", "value")
            if p and v is not None: ipi[p] = v
            g = _num(r, "growth_rate", "growth", "Growth Rate")
            if p and g is not None: S.setdefault("_ipg", {})[p] = g
    put("ip_ix", c, ipi) if len(ipi) >= 13 else put("ip_yy", c, S.pop("_ipg", {}))
    S.pop("_ipg", None)
    # consumer prices, new 2024 base: food and the general index, all India, combined
    gen, food = {}, {}
    for yr in (TODAY.year-1, TODAY.year):
        data = section(f"India CPI {yr}", lambda: m.data("CPI", base_year="2024", series="Current",
                        year=yr, state_code=1, sector_code=3, division_code=0, limit=100)) or {}
        for r in _rows(data):
            p, v = _period(r), _num(r, "inflation")
            if p and v is not None and r.get("division") == "CPI (General)" and r.get("sector")=="Combined" and r.get("state")=="All India":
                gen[p] = v
    if gen: S.setdefault("cpi_yy", {})[c] = {"freq": "M", "method": "N", "data": dict(sorted(gen.items()))}
    # Food includes item rows. Fetch only months already released, keeping the
    # last three open for revisions and retrying missing observations.
    old_food = OLD.get("series", {}).get("food", {}).get(c, {})
    for p in sorted(set(gen).difference(old_food) | set(sorted(gen)[-3:]), reverse=True):
        data = section(f"India food {p}", lambda: m.data("CPI", base_year="2024", series="Current",
                        year=int(p[:4]), month_code=int(p[5:]), state_code=1, sector_code=3, division_code=1, limit=100)) or {}
        for r in _rows(data):
            if _period(r) != p or r.get("group") or r.get("item") or r.get("class"): continue
            if r.get("sector")!="Combined" or r.get("state")!="All India" or r.get("division")!="Food and beverages": continue
            v = _num(r, "inflation")
            if v is not None: food[p] = v
    put("food", c, food)
    # wholesale prices
    wpi = {}
    for yr in (date.today().year - 2, date.today().year - 1, date.today().year):
        j = section(f"India WPI {yr}", lambda: m.data("WPI", year=yr, major_group_code="1000000000", limit=50)) or {}
        for r in _rows(j):
            if r.get("major_group")!="Wholesale Price Index" or r.get("base_year")!="2022-23": continue
            p = _period(r); v = _num(r, "index_value", "index", "value", "Index")
            if p and v is not None: wpi[p] = v
    extra(c, "pipeline", "Wholesale prices, on a year earlier (WPI)", yoy(wpi), "yy", "MoSPI")
    # quarterly GDP and spending, real, on a year earlier
    for code_, lab in ((5, "Real GDP"), (10, "Household consumption"), (11, "Government consumption"), (9, "Fixed investment"), (14, "Exports"), (15, "Imports")):
        j = section(f"India NAS {code_}", lambda: m.data("NAS", base_year="2022-23", series="Current", frequency_code="Quarterly", indicator_code=code_, limit=60)) or {}
        real, nom = {}, {}
        for r in _rows(j):
            expected = {5:"Gross Domestic Product",10:"Private Final Consumption Expenditure",
                        11:"Government Final Consumption Expenditure",9:"Gross Fixed Capital Formation",
                        14:"Export of Goods and Services",15:"Import of Goods and Services"}
            if r.get("indicator") != expected[code_] or r.get("base_year") != "2022-23": continue
            yr = str(r.get("year") or ""); qt = r.get("quarter") or r.get("quarterly_code") or r.get("Quarter")
            v = _num(r, "constant_price"); n_ = _num(r, "current_price")
            qn = int((re.sub(r"\D", "", str(qt)) or "0")[:1]) if qt else 0
            if yr and qn in (1,2,3,4) and v is not None and r.get("frequency")=="Quarterly":
                y0 = int(yr[:4]); cal = (y0, qn + 1) if qn <= 3 else (y0 + 1, 1)   # fiscal year starts in April
                real[f"{cal[0]}-Q{cal[1]}"] = v
                if n_ is not None: nom[f"{cal[0]}-Q{cal[1]}"] = n_
        g = {k: round((v / real[f"{int(k[:4]) - 1}{k[4:]}"] - 1) * 100, 2) for k, v in real.items() if real.get(f"{int(k[:4]) - 1}{k[4:]}")}
        extra(c, "gdp", lab, g, "yyq", "MoSPI")
        if code_ == 5 and nom:
            d = {k: nom[k] / real[k] for k in real if k in nom}
            extra(c, "pipeline", "GDP price deflator, on a year earlier (MoSPI)", {k: round((v / d[f"{int(k[:4]) - 1}{k[4:]}"] - 1) * 100, 2) for k, v in d.items() if d.get(f"{int(k[:4]) - 1}{k[4:]}")}, "yyq", "MoSPI")

# ======================= China =======================
NBS = "https://www.stats.gov.cn/english/PressRelease/"
MONTHS = "January February March April May June July August September October November December".split()

def clean(t):
    t = re.sub(r"<(script|style).*?</\1>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def tables(raw):
    for table in re.findall(r"<table\b.*?</table>", raw, re.I | re.S):
        yield [[clean(c) for c in re.findall(r"<t[hd]\b.*?</t[hd]>", row, re.I | re.S)]
               for row in re.findall(r"<tr\b.*?</tr>", table, re.I | re.S)]


def change(t, pattern, year_on_year=False):
    # Require the verb next to the exact measure. Picking the first percentage
    # in the paragraph can pull an adjacent industry or quarterly aggregate.
    m = re.search(pattern + r"(?: reached [\d,. ]+ (?:billion|trillion) yuan,?)?"
                  r"\s+(?:was\s+)?(increased|rose|grew|went up|up|decreased|fell|went down|down|declined|dropped)"
                  r"\s+(?:by\s+)?([\d.]+)\s*(?:percent|%)(?!\s+month on month)" + (r"\s+year on year" if year_on_year else ""), t, re.I)
    if m:
        return float(m[2]) * (-1 if m[1].lower() in ("decreased", "fell", "went down", "down", "declined", "dropped") else 1)


def parse_nbs(raw, link):
    title = clean(re.search(r"<title>.*?</title>", raw, re.I | re.S)[0])
    t, values = clean(raw), {}
    if title.startswith(("Consumer Price Index", "Industrial Producer Price", "Purchasing Managers")):
        mm = re.search(r"(" + "|".join(MONTHS) + r")\s+(20\d\d)", title)
        if not mm: raise ValueError("Unrecognized NBS period")
        p = f"{mm[2]}-{MONTHS.index(mm[1]) + 1:02d}"
        for rows in tables(raw):
            if not rows: continue
            if title.startswith("Purchasing"):
                if len(rows)<3 or len(rows[1])<2: continue
                key = {"PMI":"pmi_m", "Business Activity Index":"pmi_nm"}.get(rows[1][1])
                if not key: continue
                year = None
                for row in rows[2:]:
                    if len(row)<2: continue
                    m = re.fullmatch(r"(\d{4})\s*[-–]\s*(\w+)", row[0])
                    if m: year = m[1]
                    mon = m[2] if m else row[0]
                    if not year or mon not in MONTHS: continue
                    period = f"{year}-{MONTHS.index(mon)+1:02d}"
                    if period<=p and row[1]: values.setdefault(key, {})[period] = float(row[1])
                continue
            if len(rows[0])<3 or not re.search(r"y/y|year.on.year|yoy", rows[0][2], re.I): continue
            for r in rows[1:]:
                if len(r)<3: continue
                label = re.sub(r"^(?:of which\s*:\s*|i\.\s*)", "", r[0].lower())
                key = {"consumer price index":"cpi", "food":"food", "services":"serv",
                       "excluding food and energy":"core", "producer price indexes for industrial products":"ppi"}.get(label)
                if (key=="ppi") != title.startswith("Industrial Producer"): continue
                if key and re.fullmatch(r"[+-]?\d+(?:\.\d+)?", r[2]):
                    values.setdefault(key, {})[p] = float(r[2])
    elif title.startswith("National Economy"):
        # Monthly releases are dated the month after the observations. Never
        # substitute the first-half, annual, or Jan–Feb combined number.
        month = date(int(link[:4]), int(link[4:6]), 1) - timedelta(days=1)
        p = month.isoformat()[:7]
        lead = rf"\bIn {MONTHS[month.month-1]},?\s+(?:the )?"
        for key, subject in (("ip", r"(?:total )?value added of (?:the )?industrial enterprises above (?:the )?designated size"),
                             ("retail", "total retail sales of consumer goods"), ("isp", "Index of Services Production")):
            v = change(t, lead + subject, year_on_year=True)
            if v is not None: values[key] = {p:v}
        m = re.search(lead + r"(?:national )?(?:(?:urban surveyed|surveyed urban) unemployment rate|surveyed unemployment rate in urban areas) (?:was|stood at|registered) ([\d.]+)", t, re.I)
        if m: values["unemp"] = {p:float(m[1])}
        for key, subject in (("fai", r"investment in fixed assets \(excluding rural households\)"),
                             ("prop", r"(?:that in |investment in )?real estate development")):
            v = change(t, subject)
            if v is not None: values[key] = {p:v}
    elif title.startswith("Households"):
        y = re.search(r"20\d\d", title)[0]
        q = next((j for j,x in enumerate(("first quarter", "first half", "first three quarters"),1) if x in title.lower()),4)
        p = y + "-Q" + str(q)
        for kind,key in (("nominal","inc_nom"),("real","inc_real")):
            m = re.search(kind+r" (?:growth|increase) of ([\d.]+)\s*(?:%|percent)", t, re.I)
            if m: values[key] = {p:float(m[1])}
    # Never mark an incomplete current table as parsed. Fetch it again on the next run.
    if title.startswith("Consumer Price") and not {"cpi","food","core","serv"} <= values.keys():
        raise ValueError("Incomplete NBS CPI table")
    if title.startswith("National Economy") and not {"unemp","fai"} <= values.keys():
        raise ValueError("Incomplete NBS activity report")
    if not values: raise ValueError("No matching NBS observations")
    return values


def china():
    hist = copy.deepcopy(OLD.get("china_hist") or {})
    links = {}
    # At least three pages, even after days without a macro release.
    for page in range(3):
        body = get(NBS + (f"index_{page}.html" if page else ""))
        found = re.findall(r'title="([^"]+)"\s+href="\./(\d{6}/t\d+_\d+\.html)"', body)
        if not found: raise ValueError("No NBS links")
        links.update({u:title for title,u in found if title.startswith(("Consumer Price Index", "Industrial Producer Price",
                                                                        "Purchasing Managers", "National Economy", "Households"))})
    if not links: raise ValueError("No NBS releases")
    if max(links) < max(hist.get("_seen",[]),default=""):
        raise ValueError("NBS index is older than the latest ingested release")
    seen = set(hist.get("_seen",[]))
    if hist.get("_version") != 2:
        # Migrate the old press-release cache once. Earlier parsing confused
        # quarter-to-date with single-month readings. Reparse those releases.
        links.update({u:"Archive" for u in seen if re.fullmatch(r"\d{6}/t\d+_\d+\.html", u)})
        hist = {}
        seen.clear()
    latest = hist.setdefault("_latest", {})
    for pending in hist.get("_pending", []):
        if re.fullmatch(r"\d{6}/t\d+_\d+\.html", pending): links[pending] = "Retry"
    pending = []
    for u, title in sorted(links.items()):
        if u in seen: continue
        try:
            values = parse_nbs(get(NBS+u), u)
            for k,s in values.items():
                if max(s) >= max(hist.get(k,{}), default=""): latest[k] = u
                hist.setdefault(k,{}).update(s)
            seen.add(u)
        except Exception as exc:
            pending.append(u)
            problems.append(f"China {u}: {type(exc).__name__}")
        time.sleep(.4)
    if pending and not hist.get("_version"):
        raise ValueError("Incomplete NBS cache migration")
    if pending: hist["_pending"] = pending
    else: hist.pop("_pending", None)
    hist["_version"] = 2
    hist["_seen"] = sorted(seen)[-400:]
    S["china_hist"] = hist
    c = "CHN"
    for k,key in (("core","core"),("food","food"),("serv","serv"),("ip","ip_yy"),("retail","retail_yy")):
        put(key,c,hist.get(k))
    if hist.get("cpi"):
        put("cpi_yy", c, hist["cpi"], "M")
        S["cpi_yy"][c]["method"] = "N"
    put("unemp", c, hist.get("unemp"), "M")
    extra(c, "activity", "Manufacturing PMI (NBS; 50 = no change)", hist.get("pmi_m"), "lvl", "NBS", "")
    extra(c, "activity", "Non-manufacturing PMI (NBS; 50 = no change)", hist.get("pmi_nm"), "lvl", "NBS", "")
    extra(c, "activity", "Services production, on a year earlier", hist.get("isp"), "yy", "NBS")
    extra(c, "activity", "Fixed-asset investment, year to date on a year earlier", hist.get("fai"), "ytd", "NBS")
    extra(c, "activity", "Property investment, year to date on a year earlier", hist.get("prop"), "ytd", "NBS")
    extra(c, "pipeline", "Factory-gate prices (PPI), on a year earlier", hist.get("ppi"), "yy", "NBS")
    extra(c, "wages", "Disposable income per person, nominal", hist.get("inc_nom"), "ytd", "NBS")
    extra(c, "wages", "Disposable income per person, after inflation", hist.get("inc_real"), "ytd", "NBS")


def validate_monthly(obs, key, quarterly=False):
    if not obs: raise ValueError("Empty history")
    for period, v in obs.items():
        if not re.fullmatch(r"\d{4}-Q[1-4]" if quarterly else r"\d{4}-(0[1-9]|1[0-2])",period):
            raise ValueError("Invalid period")
        last = f"{TODAY.year}-Q{(TODAY.month-1)//3+1}" if quarterly else TODAY.isoformat()[:7]
        if period > last or type(v) not in (float,int) or not math.isfinite(v):
            raise ValueError("Invalid observation")
        if key.endswith("_ix") and not 0<v<10000: raise ValueError("Invalid index")
        if key=="unemp" and not 0<=v<=100: raise ValueError("Invalid rate")
        if key in ("core","cpi_yy","food","serv","ip_yy","retail_yy","earn_yy","realw_yy") and abs(v)>100:
            raise ValueError("Extreme change")


def merge_series(key, prior, candidate, quarterly=False, reparse=False):
    """Retain history through short rolling windows. Never fall back to older releases."""
    validate_monthly(candidate,key,quarterly)
    if prior and max(candidate) < max(prior): raise ValueError("Observation date regressed")
    overlap = set(candidate).intersection(prior)
    if key.endswith("_ix") and any(not .65<v/prior[p]<1.5 for p,v in candidate.items() if p in overlap):
        raise ValueError("Possible index rebase")
    if prior and not reparse and any(month not in candidate for month in prior if month>=min(candidate)):
        raise ValueError("Previously available observation missing inside refresh")
    return dict(sorted((candidate if reparse else {**prior,**candidate}).items()))


def origin(country, key, hist):
    if country=="CHN":
        field={"ip_yy":"ip","retail_yy":"retail","cpi_yy":"cpi"}.get(key,key)
        return NBS+hist.get("_latest",{}).get(field,"")
    if country=="IND": return "https://www.mospi.gov.in/"
    table={"realw_yy":"6390","food":"7060","earn_yy":"6390","ip_ix":"8888","retail_ix":"8880"}.get(key)
    if table: return "https://sidra.ibge.gov.br/tabela/"+table
    series = {"unemp":"24369", "core":"4466"}.get(key)
    if series:
        return f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{series}/dados?formato=json&dataInicial=01/01/2015"
    return "https://www.bcb.gov.br/"


def publish(old, candidate, extra_rows, hist):
    stamp=TODAY.isoformat()
    prior=old.get("series",{})
    accepted, provenance, extra_out = {}, {}, {}
    reparsing=old.get("china_hist",{}).get("_version")!=2 and hist.get("_version")==2
    def record(country,key,previous,fresh,status=None,focus=False):
        # Keep source check, last successful verification and observation dates distinct.
        fresh_data=(fresh or {}).get("data",fresh or {})
        prior_data=(previous or {}).get("data",previous or {})
        base={"checked":stamp,"url":origin(country,key,hist)}
        try:
            if not fresh_data: raise ValueError("Source did not return observations")
            if country=="CHN" and hist.get("_pending") and prior_data==fresh_data:
                raise ValueError("Incomplete release, keeping earlier observation")
            if focus:
                if fresh["asof"]<(previous or {}).get("asof","") or date.fromisoformat(fresh["asof"])>TODAY:
                    raise ValueError("Invalid forecast publication date")
                if any(not re.fullmatch(r"\d{4}",y) or not math.isfinite(v) for y,v in fresh_data.items()):
                    raise ValueError("Invalid forecast")
                return fresh, dict(base,status="ok",verified=stamp,latest=fresh["asof"])
            data=merge_series(key,prior_data,fresh_data,quarterly="-Q" in max(fresh_data),
                              reparse=reparsing and country=="CHN")
            result={**fresh,"data":data} if "data" in fresh else data
            return result,dict(base,status="ok",latest=max(data),verified=stamp)
        except (ValueError,TypeError,ZeroDivisionError) as exc:
            problems.append(f"{country} {key}: {exc}")
            return previous,dict(base,status="cached" if previous else "missing",
                                 latest=(previous or {}).get("asof") or max(prior_data,default=None),
                                 verified=(status or {}).get("verified"))
    required={"unemp":["BRA","CHN","IND"],"core":["BRA","CHN"],"ip_ix":["IND","BRA"],
              "earn_yy":["BRA"],"realw_yy":["BRA"],"retail_ix":["BRA"],"cpi_yy":["CHN","IND"],
              "ip_yy":["CHN"],"retail_yy":["CHN"],"food":["CHN","IND","BRA"],"serv":["CHN"]}
    for key in sorted(set(prior)|set(candidate)|set(required)):
        last=prior.get(key,{})
        current=candidate.get(key,{})
        for country in sorted(set(last)|set(current)|set(required.get(key,[]))):
            value,info=record(country,key,last.get(country),current.get(country),
                              old.get("provenance",{}).get(country,{}).get(key))
            if value: accepted.setdefault(key,{})[country]=value
            provenance.setdefault(country,{})[key]=info
    for country in sorted(set(extra_rows)|set(old.get("extra",{}))):
        previous={x["label"]:x for x in old.get("extra",{}).get(country,[])}
        fresh={x["label"]:x for x in extra_rows.get(country,[])}
        for key,row in {**previous,**fresh}.items():
            value,info=record(country,key,previous.get(key),fresh.get(key),previous.get(key,{}).get("provenance"),
                              focus=row["kind"]=="focus")
            if value: extra_out.setdefault(country,[]).append({**value,"provenance":info})
    if not any(item["status"]=="ok" for x in provenance.values() for item in x.values()):
        raise RuntimeError("No verified national series, preserving previous edition")
    return {"asOf":stamp,"series":accepted,"extra":extra_out,"china_hist":hist,
            "provenance":provenance,"problems":problems}


def write_atomic(path, out):
    body = json.dumps(out,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    path=Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(body)
            f.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def run():
    global OLD
    OLD=json.loads(Path(OUT).read_text()) if Path(OUT).exists() else {}
    S.clear(); X.clear(); problems.clear()
    # Different hosts are independent. Requests within each agency stay sequential.
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda fn: section(fn.__name__,fn), (brazil, india, china)))
    hist = S.pop("china_hist", OLD.get("china_hist", {}))
    out=publish(OLD,S,X,hist)
    write_atomic(OUT,out)
    print("National economic indicators", {k:list(v) for k,v in out["series"].items()}, "problems",problems)

if __name__=="__main__": run()

