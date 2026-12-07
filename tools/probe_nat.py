"""Temporary probe: can GitHub reach China's, India's and Brazil's statistics offices, and what do they return?"""
import json, time, urllib.request, urllib.parse, ssl, traceback
UA = {"User-Agent": "Mozilla/5.0 (theimbalance.net G20 Ledger; tyler@theimbalance.net)", "Accept": "application/json, text/plain, */*"}
out = []
def get(url, data=None, headers=None, timeout=60, insecure=False):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    ctx = ssl._create_unverified_context() if insecure else None
    return urllib.request.urlopen(req, timeout=timeout, context=ctx).read().decode("utf-8", "replace")
def log(*a): out.append(" ".join(str(x) for x in a))
# ---- Brazil: BCB SGS ----
SGS = [433, 13522, 4466, 11426, 11427, 16121, 16122, 27838, 27839, 432, 11, 4189, 24369, 24364, 24363, 21859, 21862, 28473, 1455, 28503, 28561,
       22707, 23079, 22701, 24382, 24381, 28763, 28795, 4380, 22099, 22109, 189, 10844, 1, 3698, 25433, 7832, 29038, 29039, 20542, 21424, 7341, 24366]
for c in SGS:
    try:
        j = json.loads(get(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{c}/dados/ultimos/3?formato=json"))
        log("SGS", c, j)
    except Exception as e: log("SGS", c, "FAIL", e)
    time.sleep(0.3)
# BCB Focus expectations
try:
    q = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativaMercadoMensais?$top=3&$orderby=Data%20desc&$format=json&$filter=Indicador%20eq%20'IPCA'"
    log("FOCUS", get(q)[:600])
    q = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$top=4&$orderby=Data%20desc&$format=json&$filter=Indicador%20eq%20'IPCA'"
    log("FOCUS_A", get(q)[:800])
except Exception as e: log("FOCUS FAIL", e)
# IBGE SIDRA
for path in ["/values/t/6381/n1/all/v/4099/p/last%203", "/values/t/1737/n1/all/v/2265/p/last%203", "/values/t/5932/n1/all/v/6564/p/last%203",
             "/values/t/8888/n1/all/v/12607/p/last%203/c544/129314", "/values/t/8880/n1/all/v/7170/p/last%203/c11046/56734", "/values/t/6390/n1/all/v/5929/p/last%203"]:
    try: log("SIDRA", path, get("https://apisidra.ibge.gov.br" + path)[:700])
    except Exception as e: log("SIDRA", path, "FAIL", e)
# ---- China: NBS easyquery ----
for ins in (False, True):
    try:
        u = "https://data.stats.gov.cn/easyquery.htm?" + urllib.parse.urlencode({"m": "QueryData", "dbcode": "hgyd", "rowcode": "zb", "colcode": "sj", "wds": "[]",
             "dfwds": json.dumps([{"wdcode": "zb", "valuecode": "A01010101"}, {"wdcode": "sj", "valuecode": "LAST6"}]), "k1": str(int(time.time() * 1000))})
        log("NBS insecure" if ins else "NBS", get(u, timeout=90, insecure=ins)[:900]); break
    except Exception as e: log("NBS", ins, "FAIL", repr(e))
try:
    u = "https://data.stats.gov.cn/easyquery.htm"
    d = urllib.parse.urlencode({"id": "zb", "dbcode": "hgyd", "wdcode": "zb", "m": "getTree"}).encode()
    log("NBS tree", get(u, data=d, timeout=90, insecure=True)[:1500])
except Exception as e: log("NBS tree FAIL", repr(e))
# ---- India: MOSPI MCP and API ----
def mcp(method, params, sid=None, rid=1):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"] = sid
    req = urllib.request.Request("https://mcp.mospi.gov.in/", data=json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode(), headers={**UA, **h})
    r = urllib.request.urlopen(req, timeout=90)
    return r.headers.get("Mcp-Session-Id"), r.read().decode("utf-8", "replace")
try:
    sid, body = mcp("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "imbalance", "version": "1"}})
    log("MCP init", sid, body[:400])
    try:
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Mcp-Session-Id": sid or ""}
        urllib.request.urlopen(urllib.request.Request("https://mcp.mospi.gov.in/", data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}).encode(), headers={**UA, **h}), timeout=30)
    except Exception as e: log("notif", e)
    _, body = mcp("tools/list", {}, sid, 2); log("MCP tools", body[:3000])
    _, body = mcp("tools/call", {"name": "list_datasets", "arguments": {}}, sid, 3); log("MCP datasets", body[:4000])
except Exception as e: log("MCP FAIL", repr(e), traceback.format_exc()[-400:])
for u in ["https://api.mospi.gov.in/api/cpi/getCPIIndex?Format=JSON&year=2026", "https://esankhyiki.mospi.gov.in/"]:
    try: log("MOSPI", u, get(u, timeout=60)[:300])
    except Exception as e: log("MOSPI", u, "FAIL", repr(e))
# RBI DBIE / FRED-free alt: check BIS/IMF reachability for India
try: log("IMF", get("https://api.imf.org/external/sdmx/2.1/dataflow/IMF.STA/CPI", timeout=60)[:200])
except Exception as e: log("IMF FAIL", repr(e))
open("data/probe_nat.txt", "w").write("\n".join(out))
