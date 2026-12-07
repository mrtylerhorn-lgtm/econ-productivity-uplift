"""Temporary probe 2: India (MoSPI) parameters, China alternatives."""
import json, time, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0 (theimbalance.net G20 Ledger; tyler@theimbalance.net)"}
out = []
def log(*a): out.append(" ".join(str(x) for x in a))
def get(url, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "replace")
class MCP:
    def __init__(s):
        s.sid = None; s.n = 0
        r = s.call_raw("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "imbalance", "version": "1"}})
    def call_raw(s, method, params):
        s.n += 1
        h = {**UA, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if s.sid: h["Mcp-Session-Id"] = s.sid
        r = urllib.request.urlopen(urllib.request.Request("https://mcp.mospi.gov.in/", data=json.dumps({"jsonrpc": "2.0", "id": s.n, "method": method, "params": params}).encode(), headers=h), timeout=120)
        s.sid = r.headers.get("Mcp-Session-Id") or s.sid
        body = r.read().decode("utf-8", "replace")
        for line in body.splitlines():
            if line.startswith("data:"): return json.loads(line[5:])
        return json.loads(body)
    def tool(s, name, **args):
        r = s.call_raw("tools/call", {"name": name, "arguments": args})
        try: return r["result"]["content"][0]["text"]
        except Exception: return json.dumps(r)[:3000]
try:
    m = MCP()
    for ds in ["CPI", "IIP", "WPI", "NAS", "PLFS", "RBI"]:
        log(f"== {ds} indicators"); log(m.tool("get_indicators", dataset=ds)[:2500])
    for ds, kw in [("CPI", {"base_year": "2024"}), ("CPI", {"base_year": "2012"}), ("IIP", {}), ("PLFS", {"frequency_code": 3}), ("NAS", {}), ("WPI", {})]:
        log(f"== {ds} metadata {kw}"); log(m.tool("get_metadata", dataset=ds, **kw)[:3000])
except Exception as e: log("MCP FAIL", repr(e))
# China alternatives
for u in ["https://www.stats.gov.cn/english/PressRelease/", "https://www.stats.gov.cn/sj/zxfb/", "https://api.imf.org/external/sdmx/2.1/dataflow/all/all/latest",
          "https://www.pbc.gov.cn/en/3688247/3688975/index.html"]:
    try: t = get(u); log("CN", u, len(t), t[:300].replace("\n", " "))
    except Exception as e: log("CN", u, "FAIL", repr(e))
try:
    t = get("https://api.imf.org/external/sdmx/2.1/dataflow/all/all/latest")
    import re
    log("IMF flows", re.findall(r'id="([A-Z_0-9]+)"[^>]*agencyID="([A-Z.]+)"', t)[:200])
except Exception as e: log("IMF flows FAIL", repr(e))
for path in ["IMF.STA,CPI/CHN.CPI._T.IX.M", "IMF.STA,CPI/CHN.CPI._T.YOY_PCH_PA_PT.M", "IMF.STA,CPI/CHN..._T..M", "IMF.STA,ITG/CHN....M", "IMF.STA,QNEA/CHN.....Q", "IMF.STA,LS/CHN....M", "IMF.STA,MFS_IR/CHN....M"]:
    try: t = get(f"https://api.imf.org/external/sdmx/2.1/data/{path}?startPeriod=2025-06&dimensionAtObservation=AllDimensions", 120); log("IMF", path, len(t), t[:1200].replace("\n", " "))
    except Exception as e: log("IMF", path, "FAIL", repr(e))
open("data/probe_nat.txt", "w").write("\n".join(out))
