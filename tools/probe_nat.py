"""Temporary probe 3: India get_data shapes; China NBS English press releases."""
import json, re, time, urllib.request, html as H
UA = {"User-Agent": "Mozilla/5.0 (theimbalance.net G20 Ledger; tyler@theimbalance.net)"}
out = []
def log(*a): out.append(" ".join(str(x) for x in a))
def get(url, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "replace")
class MCP:
    def __init__(s):
        s.sid = None; s.n = 0
        s.raw("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "imbalance", "version": "1"}})
    def raw(s, method, params):
        s.n += 1
        h = {**UA, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if s.sid: h["Mcp-Session-Id"] = s.sid
        r = urllib.request.urlopen(urllib.request.Request("https://mcp.mospi.gov.in/", data=json.dumps({"jsonrpc": "2.0", "id": s.n, "method": method, "params": params}).encode(), headers=h), timeout=180)
        s.sid = r.headers.get("Mcp-Session-Id") or s.sid
        body = r.read().decode("utf-8", "replace")
        for line in body.splitlines():
            if line.startswith("data:"): return json.loads(line[5:])
        return json.loads(body)
    def tool(s, name, **a):
        r = s.raw("tools/call", {"name": name, "arguments": a})
        try: return r["result"]["content"][0]["text"]
        except Exception: return json.dumps(r)[:3000]
try:
    m = MCP()
    r = m.raw("tools/list", {})
    for t in r["result"]["tools"]:
        if t["name"] == "get_data": log("GET_DATA DESC", t["description"][:3000], json.dumps(t["inputSchema"])[:2000])
    for ds, kw in [("PLFS", {"indicator_code": 3, "frequency_code": 3}), ("NAS", {"indicator_code": 5}), ("IIP", {"base_year": "2022-23", "frequency": "Monthly"}),
                   ("CPI", {"base_year": "2024", "level": "Group"})]:
        log(f"== META {ds} {kw}", m.tool("get_metadata", dataset=ds, **kw)[:3500])
except Exception as e: log("MCP FAIL", repr(e))
# China
for u in ["https://www.stats.gov.cn/english/PressRelease/", "https://www.stats.gov.cn/english/PressRelease/index_1.html"]:
    try:
        t = get(u)
        links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S)
        log("CN LIST", u)
        for h, x in links:
            x = re.sub(r"<.*?>|\s+", " ", x).strip()
            if len(x) > 20: log("   ", h, "|", x[:120])
    except Exception as e: log("CN LIST FAIL", u, repr(e))
def page(u):
    t = get(u); t = re.sub(r"<(script|style).*?</\1>", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<.*?>", " ", t)))
try:
    t = get("https://www.stats.gov.cn/english/PressRelease/")
    links = re.findall(r'href="(\./?[^"]+\.html)"[^>]*>\s*(?:<[^>]+>)*\s*([^<]{15,200})', t)
    seen = 0
    for h, x in links:
        if any(k in x for k in ["National Economy", "Consumer Price", "Producer Price", "Purchasing Managers", "Industrial Production", "Retail"]) and seen < 5:
            u = "https://www.stats.gov.cn/english/PressRelease/" + h.lstrip("./")
            log("CN PAGE", x, u); log(page(u)[:3500]); seen += 1
except Exception as e: log("CN PAGE FAIL", repr(e))
open("data/probe_nat.txt", "w").write("\n".join(out))
