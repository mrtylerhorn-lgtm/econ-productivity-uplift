"""National statistics for The Big Economies' three big economies the OECD covers thinly:
Brazil (central bank SGS and IBGE SIDRA), India (MoSPI's public data service) and China (NBS press releases).
Writes data/national.json. Fail-soft: anything that breaks is logged and the page falls back to the OECD."""
import json, os, re, sys, time, html as H, urllib.request, urllib.parse
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "national.json")
UA = {"User-Agent": "Mozilla/5.0 (theimbalance.net Big Economies; tyler@theimbalance.net)"}
problems, notes = [], []
DEBUG = "--debug" in sys.argv
dbg = []

def get(url, data=None, headers=None, timeout=90, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
            return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(3 * (i + 1))

try: OLD = json.load(open(OUT))
except Exception: OLD = {"series": {}, "extra": {}, "china_hist": {}}
S, X = {}, {}          # S: series in the G20 file's shape; X: extra rows per country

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
    try: fn()
    except Exception as e:
        problems.append(f"{name}: {type(e).__name__}: {str(e)[:160]}")

# ======================= Brazil =======================
def sgs(code, start="01/01/2015"):
    j = json.loads(get(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json&dataInicial={start}"))
    out = {}
    for r in j:
        d, m_, y = r["data"].split("/")
        try: out[f"{y}-{m_}"] = float(r["valor"])
        except Exception: pass
    return out
def sidra(path):
    j = json.loads(get("https://apisidra.ibge.gov.br/values" + path))
    hdr, rows = j[0], j[1:]
    pk = next(k for k, v in hdr.items() if k.endswith("C") and ("Mês" in v or "Trimestre" in v))
    out = {}
    for r in rows:
        try: out[f"{r[pk][:4]}-{r[pk][4:6]}"] = float(r["V"])
        except Exception: pass
    return out
def brazil():
    c = "BRA"
    put("unemp", c, sgs(24369), "M")                                       # PNAD Contínua, rolling three months
    ms = sgs(4466); ex0 = sgs(11427)
    put("core", c, compound12(ms))
    extra(c, "inflation", "Core, exclusion measure EX0 (BCB)", compound12(ex0), "yy", "BCB")
    inc = sidra("/t/6390/n1/all/v/5929/p/last%2060")                         # average usual earnings, nominal
    put("earn_yy", c, yoy(inc))
    put("ip_ix", c, sidra("/t/8888/n1/all/v/12607/p/last%2060/c544/129314"))  # PIM-PF, seasonally adjusted
    put("retail_ix", c, sidra("/t/8880/n1/all/v/7170/p/last%2060/c11046/56734"))
    ibc = sgs(24364)
    extra(c, "activity", "IBC-Br, the central bank's monthly GDP proxy (index)", ibc, "ix", "BCB")
    ca = sgs(23079)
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
        r = urllib.request.urlopen(req, timeout=180)
        s.sid = r.headers.get("Mcp-Session-Id") or s.sid
        body = r.read().decode("utf-8", "replace")
        for line in body.splitlines():
            if line.startswith("data:"): return json.loads(line[5:])
        return json.loads(body)
    def data(s, dataset, **filters):
        r = s.call("tools/call", {"name": "get_data", "arguments": {"dataset": dataset, "filters": {k: str(v) for k, v in filters.items()}}})
        txt = r["result"]["content"][0]["text"]
        j = json.loads(txt)
        if DEBUG: dbg.append(f"MOSPI {dataset} {filters} -> {txt[:1500]}")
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
        j = m.data("PLFS", indicator_code=3, frequency_code=3, year="all", age_code=age, gender_code=3, sector_code=3, limit=100)
        for r in _rows(j):
            p = _period(r); v = _num(r, "value", "Value", "ur", "UR")
            if p and v is not None: dest[p] = v
    put("unemp", c, ur, "M")
    extra(c, "labor", "Youth unemployment, ages 15–29 (PLFS)", yu, "lvl", "MoSPI")
    # industrial production, new 2022-23 base
    ipi = {}
    for yr in (date.today().year - 2, date.today().year - 1, date.today().year):
        j = m.data("IIP", base_year="2022-23", frequency="Monthly", year=yr, type="General", limit=50)
        for r in _rows(j):
            p = _period(r); v = _num(r, "index", "Index", "index_value", "value")
            if p and v is not None: ipi[p] = v
            g = _num(r, "growth_rate", "growth", "Growth Rate")
            if p and g is not None: S.setdefault("_ipg", {})[p] = g
    put("ip_ix", c, ipi) if len(ipi) >= 13 else put("ip_yy", c, S.pop("_ipg", {}))
    S.pop("_ipg", None)
    # consumer prices, new 2024 base: food and the general index, all India, combined
    gen, food = {}, {}
    for yr in (date.today().year - 1, date.today().year):
        for mo in range(1, 13):
            if yr == date.today().year and mo > date.today().month: break
            for div, dest in ((0, gen), (1, food)):
                j = m.data("CPI", base_year="2024", series="Current", year=yr, month_code=mo, state_code=1, sector_code=3, division_code=div, limit=100)
                if "error" in j: continue
                for r in _rows(j):
                    if r.get("group") or r.get("class") or r.get("item"): continue
                    p = _period(r); v = _num(r, "inflation", "inflation_rate", "Inflation (%)", "inflation_percent")
                    if p and v is not None: dest[p] = v
    put("food", c, food)
    if gen: S.setdefault("cpi_yy", {})[c] = {"freq": "M", "method": "N", "data": dict(sorted(gen.items()))}
    # wholesale prices
    wpi = {}
    for yr in (date.today().year - 2, date.today().year - 1, date.today().year):
        j = m.data("WPI", year=yr, major_group_code="1000000000", limit=50)
        for r in _rows(j):
            p = _period(r); v = _num(r, "index_value", "index", "value", "Index")
            if p and v is not None: wpi[p] = v
    extra(c, "pipeline", "Wholesale prices, on a year earlier (WPI)", yoy(wpi), "yy", "MoSPI")
    # quarterly GDP and spending, real, on a year earlier
    for code_, lab in ((5, "Real GDP"), (10, "Household consumption"), (11, "Government consumption"), (9, "Fixed investment"), (14, "Exports"), (15, "Imports")):
        j = m.data("NAS", base_year="2022-23", series="Current", frequency_code="Quarterly", indicator_code=code_, limit=60)
        real, nom = {}, {}
        for r in _rows(j):
            yr = str(r.get("year") or ""); qt = r.get("quarter") or r.get("quarterly_code") or r.get("Quarter")
            v = _num(r, "constant_price"); n_ = _num(r, "current_price")
            qn = int((re.sub(r"\D", "", str(qt)) or "0")[:1]) if qt else 0
            if yr and qn and v is not None:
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
def text(url):
    t = get(url, timeout=60); t = re.sub(r"<(script|style).*?</\1>", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<.*?>", " ", t)))
def chg(t, anchor, window=260):
    """first signed change 'up/down/increased/decreased ... by X%' after an anchor phrase"""
    i = t.find(anchor)
    if i < 0: return None
    seg = t[i:i + window]
    if re.match(r"[^.]{0,120}?(remained unchanged|was flat|kept flat|stayed flat)", seg): return 0.0
    m = re.search(r"(increased|increase|rose|grew|went up|up|decreased|decrease|fell|dropped|declined|went down|down)\s+(?:by\s+|of\s+)?(-?[\d.]+)\s*(?:%|percent)", seg)
    if not m: return None
    v = float(m.group(2)); return -v if m.group(1) in ("decreased", "decrease", "fell", "dropped", "declined", "went down", "down") else v
def level(t, anchor, window=200):
    i = t.find(anchor)
    if i < 0: return None
    m = re.search(r"(?:was|stood at|at|of)\s+([\d.]+)\s*(?:%|percent)", t[i:i + window])
    return float(m.group(1)) if m else None
def china():
    c = "CHN"; hist = OLD.get("china_hist", {}) or {}
    # list pages: newest first; walk back about two years
    links = []
    for pg in range(0, 30):
        try: t = get(NBS + ("" if pg == 0 else f"index_{pg}.html"), timeout=60)
        except Exception: break
        found = re.findall(r'href="\./(\d{6}/t\d+_\d+\.html)"[^>]*>(?:\s*<[^>]+>)*\s*\d*\.?\s*([^<]{10,200})', t)
        links += [(u, H.unescape(x).strip()) for u, x in found]
        if found and found[-1][0][:4] < str(date.today().year - 2): break
        if pg >= 2 and all(re.match(r"\d{6}", u) and u[:6] in hist.get("_seen_months", []) for u, _ in found): break
        time.sleep(0.4)
    seen = set(hist.get("_seen", []))
    for u, title in links:
        if u in seen: continue
        mm = re.search(r"(" + "|".join(MONTHS) + r")\s+(20\d\d)", title)
        try:
            if title.startswith("Consumer Price Index in") and mm:
                p = f"{mm.group(2)}-{MONTHS.index(mm.group(1)) + 1:02d}"; t = text(NBS + u)
                for k, a in (("cpi", "(CPI) "), ("food", "the price index for food"), ("serv", "that for services")):
                    v = chg(t, a)
                    if v is not None: hist.setdefault(k, {})[p] = v
                mc = re.search(r"(?:core CPI|excluding (?:the prices of )?food and energy)[^.]{0,160}?(increased|rose|went up|grew|up|decreased|fell|went down|down|declined)\s+(?:by\s+)?([\d.]+)\s*(?:%|percent)", t)
                if mc: hist.setdefault("core", {})[p] = float(mc.group(2)) * (-1 if mc.group(1) in ("decreased", "fell", "went down", "down", "declined") else 1)
                if DEBUG: dbg.append(f"CPI {p}: " + " | ".join(re.findall(r"[^.]*excluding food and energy[^.]*\.", t)[:2]))
            elif title.startswith("Industrial Producer Price Index") and mm:
                p = f"{mm.group(2)}-{MONTHS.index(mm.group(1)) + 1:02d}"; t = text(NBS + u)
                v = chg(t, "producer prices for industrial products")
                if v is None: v = chg(t, "PPI")
                if v is not None: hist.setdefault("ppi", {})[p] = v
                if DEBUG: dbg.append(f"PPI {p}: {t[700:1100]}")
            elif title.startswith("Purchasing Managers") and mm:
                p = f"{mm.group(2)}-{MONTHS.index(mm.group(1)) + 1:02d}"; t = text(NBS + u)
                v = level(t, "purchasing managers’ index (PMI) of China’s manufacturing industry") or level(t, "manufacturing industry was")
                if v is not None: hist.setdefault("pmi_m", {})[p] = v
                v = level(t, "non-manufacturing business activity index") or level(t, "business activity index for non-manufacturing")
                if v is not None: hist.setdefault("pmi_nm", {})[p] = v
                if DEBUG: dbg.append(f"PMI {p}: " + " | ".join(re.findall(r"[^.]*non-manufacturing[^.]*\.", t)[:2]))
            elif title.startswith("National Economy") or title.startswith("National Economy"):
                mo = re.search(r"in (" + "|".join(MONTHS) + r")\b", title) or re.search(r"(" + "|".join(MONTHS) + r")", title)
                yr = u[:4]; t = text(NBS + u)
                if not mo:
                    m2 = re.search(r"In (" + "|".join(MONTHS) + r"),", t); mo = m2
                if not mo: continue
                mon = MONTHS.index(mo.group(1)) + 1; y = int(yr) - (1 if mon == 12 and u[4:6] == "01" else 0)
                p = f"{y}-{mon:02d}"
                mname = MONTHS[mon - 1]
                for k, a in (("ip", "value added of industrial enterprises above the designated size grew"), ("ip", "value added of industrial enterprises above the designated size"),
                             ("isp", "Index of Services Production grew"), ("isp", "Index of Services Production"),
                             ("retail", f"In {mname}, the total retail sales of consumer goods reached"), ("fai", "investment in fixed assets (excluding rural households) reached"),
                             ("prop", "that in real estate development"), ("prop", "investment in real estate development")):
                    if k in hist and p in hist[k]: continue
                    v = chg(t, a, 400)
                    if v is not None: hist.setdefault(k, {})[p] = v
                mu = re.search(r"In " + mname + r",? the (?:national )?(?:urban surveyed|surveyed urban) unemployment rate (?:was|stood at|registered) ([\d.]+)", t)
                if mu: hist.setdefault("unemp", {})[p] = float(mu.group(1))
                if DEBUG: dbg.append(f"NE {p}: " + " | ".join(re.findall(r"[^.]*(?:unemployment rate|retail sales of consumer goods reached|fixed assets)[^.]*\.", t)[:4]))
            elif title.startswith("Households’ Income") or title.startswith("Households' Income"):
                qm = {"First Quarter": 1, "First Half": 2, "First Three Quarters": 3}
                k_ = next((k for k in qm if k.lower() in title.lower()), None)
                yr_ = re.search(r"(20\d\d)", title)
                if title.lower().find("of 20") >= 0 and not k_: k_ = "Year"
                if not yr_: continue
                qn = qm.get(k_, 4); p = f"{yr_.group(1)}-Q{qn}"; t = text(NBS + u)
                mn = re.search(r"per capita disposable income[^.]{0,200}?nominal (?:growth|increase) of ([\d.]+)", t) or re.search(r"per capita disposable income[^.]{0,200}?(?:up|increased|grew) by ([\d.]+)\s*(?:%|percent)", t)
                mr = re.search(r"real (?:growth|increase) of ([\d.]+)\s*(?:%|percent)", t)
                if mn: hist.setdefault("inc_nom", {})[p] = float(mn.group(1))
                if mr: hist.setdefault("inc_real", {})[p] = float(mr.group(1))
                if DEBUG: dbg.append(f"INC {p}: " + " | ".join(re.findall(r"[^.]*per capita disposable income[^.]*\.[^.]*\.", t)[:2]))
            else:
                continue
            seen.add(u); time.sleep(0.4)
        except Exception as e:
            problems.append(f"china {u}: {type(e).__name__}: {str(e)[:100]}")
    hist["_seen"] = sorted(seen)[-400:]
    S["china_hist"] = hist
    put("core", c, hist.get("core")); put("food", c, hist.get("food")); put("serv", c, hist.get("serv"))
    put("unemp", c, hist.get("unemp"), "M"); put("ip_yy", c, hist.get("ip")); put("retail_yy", c, hist.get("retail"))
    extra(c, "activity", "Manufacturing PMI (NBS; 50 = no change)", hist.get("pmi_m"), "lvl", "NBS", "")
    extra(c, "activity", "Non-manufacturing PMI (NBS; 50 = no change)", hist.get("pmi_nm"), "lvl", "NBS", "")
    extra(c, "activity", "Services production, on a year earlier", hist.get("isp"), "yy", "NBS")
    extra(c, "activity", "Fixed-asset investment, year to date on a year earlier", hist.get("fai"), "ytd", "NBS")
    extra(c, "activity", "Property investment, year to date on a year earlier", hist.get("prop"), "ytd", "NBS")
    extra(c, "pipeline", "Factory-gate prices (PPI), on a year earlier", hist.get("ppi"), "yy", "NBS")
    extra(c, "wages", "Disposable income per person, nominal", hist.get("inc_nom"), "ytd", "NBS")
    extra(c, "wages", "Disposable income per person, after inflation", hist.get("inc_real"), "ytd", "NBS")

section("brazil", brazil)
section("india", india)
section("china", china)
hist = S.pop("china_hist", OLD.get("china_hist", {}))
out = {"asOf": date.today().isoformat(), "series": S, "extra": X, "china_hist": hist, "problems": problems}
# keep last good values for any country whose fetch failed outright
for k, v in (OLD.get("series") or {}).items():
    for a, s in v.items():
        if a not in S.get(k, {}) and any(p.startswith(n) for p in problems for n in ({"BRA": "brazil", "IND": "india", "CHN": "china"}.get(a, "?"),)):
            out["series"].setdefault(k, {})[a] = s
for a, rows in (OLD.get("extra") or {}).items():
    if a not in X: out["extra"][a] = rows
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
if DEBUG: open(os.path.join(ROOT, "data", "national_debug.txt"), "w").write("\n".join(dbg + ["PROBLEMS"] + problems))
print("national:", {k: list(v) for k, v in S.items()}, "extra:", {k: len(v) for k, v in X.items()}, "problems:", problems)
