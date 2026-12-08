import json, os
"""The Big Economies: an overview table for every G20 member plus the EU, and one page per country,
in the Econvitals style. Built from data/g20.json (tools/g20_fetch.py). Nothing typed by hand.

render(G, chart, spark) -> list of (path, title, description, body_html)
"""
from datetime import date, timedelta
from html import escape as esc

MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
FLAGS = {"ARG": "🇦🇷", "AUS": "🇦🇺", "BRA": "🇧🇷", "CAN": "🇨🇦", "CHN": "🇨🇳", "FRA": "🇫🇷", "DEU": "🇩🇪", "IND": "🇮🇳", "IDN": "🇮🇩", "ITA": "🇮🇹",
         "JPN": "🇯🇵", "KOR": "🇰🇷", "MEX": "🇲🇽", "RUS": "🇷🇺", "SAU": "🇸🇦", "ZAF": "🇿🇦", "TUR": "🇹🇷", "GBR": "🇬🇧", "USA": "🇺🇸", "EU": "🇪🇺"}
CB = {"XM": "European Central Bank", "US": "Federal Reserve", "JP": "Bank of Japan", "GB": "Bank of England", "CN": "People's Bank of China",
      "CA": "Bank of Canada", "AU": "Reserve Bank of Australia", "IN": "Reserve Bank of India", "BR": "Central Bank of Brazil", "MX": "Bank of Mexico",
      "KR": "Bank of Korea", "ID": "Bank Indonesia", "TR": "Central Bank of the Republic of Türkiye", "ZA": "South African Reserve Bank",
      "SA": "Saudi Central Bank", "RU": "Bank of Russia", "AR": "Central Bank of Argentina"}

def _sg(x, d=1):
    if x is None: return '–'
    x = round(x, d) + 0.0
    return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'
def _n(x, d=1, unit=''): return '–' if x is None else ('−' if x < 0 else '') + f'{abs(x):,.{d}f}' + unit
def _plab(p):
    if 'Q' in p: return f'Q{p[-1]} {p[:4]}'
    if len(p) == 7: return f'{MON[int(p[5:7]) - 1]} {p[:4]}'
    return f'{MON[int(p[5:7]) - 1]} {int(p[8:])}, {p[:4]}'
def _months_old(p, today):
    y, m = int(p[:4]), (int(p[-1]) * 3 if 'Q' in p else int(p[5:7]))
    return (today.year - y) * 12 + today.month - m
def _last(s): k = max(s); return k, s[k]
def _ago(s, p, months):
    """value `months` before period p in a monthly ('YYYY-MM') or quarterly ('YYYY-Qn') series"""
    if 'Q' in p:
        t = int(p[:4]) * 4 + int(p[-1]) - 1 - months // 3; return s.get(f'{t // 4}-Q{t % 4 + 1}')
    t = int(p[:4]) * 12 + int(p[5:7]) - 1 - months; return s.get(f'{t // 12}-{t % 12 + 1:02d}')

def metrics(G, code, today):
    S = G["series"]; name, oa, ca, ya, ba, cur, pa = G["countries"][code]
    m = {"code": code, "name": name, "cur": cur, "cb": CB.get(pa, "central bank"), "notes": []}
    stale = lambda p, limit: _months_old(p, today) > limit
    qq = S.get("gdp", {}).get("qq", {}).get(oa); yy = S.get("gdp", {}).get("yy", {}).get(oa)
    if qq:
        p, v = _last(qq); m["gdp_p"] = p; m["gdp_ann"] = ((1 + v / 100) ** 4 - 1) * 100; m["gdp_stale"] = stale(p, 8)
        m["gdp_series"] = [(k, ((1 + x / 100) ** 4 - 1) * 100) for k, x in qq.items()]
    if yy:
        p, v = _last(yy); m["gdp_yy"] = v; m["gdp_yy_series"] = list(yy.items())
    cp = S.get("cpi_yy", {}).get(ca)
    if cp:
        s = cp["data"]; p, v = _last(s); m.update(cpi=v, cpi_p=p, cpi_yago=_ago(s, p, 12), cpi_stale=stale(p, 5), cpi_series=list(s.items()),
                                               cpi_method="harmonised index (HICP)" if cp["method"] == "HICP" else "consumer price index")
    un = S.get("unemp", {}).get(oa)
    if un:
        s = un["data"]; p, v = _last(s); m.update(unemp=v, unemp_p=p, unemp_yago=_ago(s, p, 12), unemp_series=list(s.items()), unemp_stale=stale(p, 6))
    pd_ = S.get("policy_d", {}).get(pa); pm = S.get("policy_m", {}).get(pa)
    if pd_ or pm:
        lp, lv = _last(pd_) if pd_ else _last(pm)
        if pm and pd_ and max(pm) > lp[:7]: lp, lv = _last(pm)
        m.update(pol=lv, pol_p=lp, pol_stale=stale(lp[:7], 3))
        if pm:
            ya_ = pm.get(f'{int(lp[:4]) - 1}{lp[4:7]}'); m["pol_yago"] = ya_
            m["pol_series"] = sorted(pm.items())
    y10 = S.get("y10", {}).get(ya)
    if y10:
        p, v = _last(y10); m.update(y10=v, y10_p=p, y10_stale=stale(p, 4), y10_series=list(y10.items()),
                                    y10_ytd=(v - y10[f'{int(p[:4]) - 1}-12']) * 100 if f'{int(p[:4]) - 1}-12' in y10 else None)
    st = S.get("stocks", {}).get(ya)
    if st:
        p, v = _last(st); a = _ago(st, p, 12); m.update(stk_p=p, stk_12=(v / a - 1) * 100 if a else None, stk_stale=stale(p, 4),
                                                       stk_series=list(st.items()))
    fx = {k: v for k, v in (S.get("fx", {}).get(cur) or {}).items() if v == v}
    if fx and cur != "USD":
        p, v = _last(fx); y0 = max((d for d in fx if d <= f'{int(p[:4]) - 1}-12-31'), default=None)
        m.update(fx=v, fx_p=p, fx_ytd=(fx[y0] / v - 1) * 100 if y0 else None, fx_series=list(fx.items()))
    # drop readings more than a year old, and series that have stopped moving (frozen, not measured)
    for key, per, extra in [("gdp_ann", "gdp_p", ("gdp_yy", "gdp_series", "gdp_yy_series")), ("cpi", "cpi_p", ("cpi_series", "cpi_yago")),
                            ("unemp", "unemp_p", ("unemp_series",)), ("y10", "y10_p", ("y10_series", "y10_ytd")), ("stk_12", "stk_p", ("stk_series",))]:
        if m.get(per) and _months_old(m[per], today) > 12:
            for k in (key, per) + extra: m.pop(k, None)
    if m.get("stk_series") and len({v for _, v in m["stk_series"][-6:]}) == 1:
        for k in ("stk_12", "stk_p", "stk_series"): m.pop(k, None)
    if m.get("fx") is not None and not (m["fx"] == m["fx"]): m.pop("fx", None); m.pop("fx_ytd", None)
    if m.get("fx_ytd") is not None and not (m["fx_ytd"] == m["fx_ytd"]): m["fx_ytd"] = None
    if m.get("pol") is not None and m.get("cpi") is not None and not m.get("cpi_stale") and not m.get("pol_stale"):
        core_ = _ser(G["series"], "core_pce_yy" if code == "USA" else "core", G["countries"][code][2], today, 5) or _ser(G["series"], "core", G["countries"][code][2], today, 5)
        m["real"] = m["pol"] - (_last(core_)[1] if core_ else m["cpi"])
    if code == "CHN": m["real"] = None   # the BIS rate for China is a lending rate, not the rate the central bank steers
    if code == "RUS": m["notes"].append("The OECD stopped publishing Russia's GDP, inflation and market data in 2022, so this page shows what is still published: the Bank of Russia's rate and the rouble.")
    if code == "ARG" and m.get("pol_stale"): m["notes"].append("Argentina's central bank has set no policy rate since July 2025, so the last one is shown for reference.")
    if code == "EU": m["notes"].append("Policy rate: the European Central Bank (euro area). 10-year yield and share prices: the euro area.")
    if code in ("FRA", "DEU", "ITA"): m["notes"].append("Policy rate: the European Central Bank, which sets rates for the whole euro area.")
    if code == "USA": m["notes"].append("Policy rate: the midpoint of the Federal Reserve's target range, as the BIS reports it, dated the day a change takes effect (the day after the FOMC announces it).")
    if code == "CHN": m["notes"].append("Rate: the one-year loan prime rate, the benchmark for bank lending, which the BIS reports as China's policy rate. The People's Bank steers short-term money-market rates with its own, lower reverse repo rate, so no real policy rate is shown.")
    if code == "SAU": m["notes"].append("The riyal is pegged to the dollar, so Saudi rates track the Federal Reserve's.")
    return m

def short(m):
    parts = []
    if m.get("gdp_yy") is not None and not m.get("gdp_stale"):
        g = m["gdp_yy"]
        parts.append(f"The economy {'grew' if g >= 0.5 else 'barely grew' if g >= 0 else 'shrank'} {abs(g):.1f}% over the past year")
    if m.get("cpi") is not None and not m.get("cpi_stale"):
        c = m["cpi"]; parts.append(f"prices rose {c:.1f}%" if c >= 0 else f"prices fell {abs(c):.1f}%")
    s = (" and ".join(parts) + ".") if parts else ""
    if m.get("real") is not None and not m.get("pol_stale"):
        r = m["real"]
        tone = ("well above inflation" if r > 2 else "above inflation" if r > 0.5 else "about level with inflation" if r >= -0.5 else "below inflation")
        s += f" The {m['cb']}'s rate of {m['pol']:.2f}% is {tone} (real rate {_sg(r)}%)."
    elif m.get("pol") is not None and not m.get("pol_stale"):
        s += (f" The one-year loan prime rate is {m['pol']:.2f}%." if m["code"] == "CHN" else f" The {m['cb']}'s policy rate is {m['pol']:.2f}%.")
    return s[0].upper() + s[1:] if s else ""

PICK_CSS = """<style>
.gt td .per{color:var(--mut);font-size:.74em;margin-left:2px;font-variant-numeric:tabular-nums}
.gp{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 6px}
.gp a{display:inline-flex;gap:6px;align-items:center;padding:5px 10px;border:1px solid var(--line);border-radius:999px;font-size:15px;text-decoration:none;color:var(--ink);background:var(--bg);white-space:nowrap}
.gp a:hover{border-color:var(--red);color:var(--ink)}
.gp a[aria-current]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.gp a.all{font-variant-caps:all-small-caps;letter-spacing:.06em;font-weight:600}
.gp.gtop{margin-bottom:2px}.gp.gtop a{font-size:16.5px;padding:6px 14px}
.gp.gcty{margin-top:4px;gap:5px}.gp.gcty a{font-size:13.5px;padding:3px 8px;gap:4px}
@media (max-width:640px){.gp{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;padding-bottom:6px;margin-right:calc(-1 * max(18px,env(safe-area-inset-right,0px)))}.gp a{flex:none}}
.gt{width:100%;border-collapse:collapse;font-size:15.5px}
.gt th{font:600 13px/1.25 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.06em;color:var(--mut);text-align:right;padding:8px 0 8px 12px;border-bottom:1px solid var(--ink);vertical-align:bottom;cursor:pointer;user-select:none}
.gt th:first-child,.gt td:first-child{text-align:left;padding-left:0}
.gt th[aria-sort]{color:var(--red)}
.gt td{padding:7px 0 7px 12px;border-bottom:1px dotted var(--line);text-align:right;font-variant-numeric:lining-nums tabular-nums;white-space:nowrap}
.gt td:first-child a{text-decoration:none;font-weight:600}.gt td:first-child a:hover{text-decoration:underline}
.gt td.st{color:var(--mut);font-style:italic}
.gt tr.agg td{border-top:1px solid var(--line)}
.gnote{font-size:13.5px;color:var(--mut);font-style:italic;margin:10px 0 0;line-height:1.5}
.jcs{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:26px}
.cnote{font-size:15px;padding:10px 14px;background:var(--soft);border-left:3px solid var(--line);margin:12px 0 0}
</style>"""

TOPICS = [("overview", "/g20/", "At a glance"), ("inflation", "/g20/inflation/", "Inflation")]

def picker(codes, G, current=None):
    """one row on every Big Economies page: the cross-country topic pages, then each economy's own page"""
    current = current or "overview"
    items = [f'<a class="all" href="{h}"{" aria-current=page" if k == current else ""}>{t}</a>' for k, h, t in TOPICS]
    topics = '<nav class="gp gtop" aria-label="Topics">' + "".join(items) + '</nav>'
    items = []
    for c in codes:
        h = "/japan/" if c == "JPN" else f"/g20/{c.lower()}/"
        items.append(f'<a href="{h}"{" aria-current=page" if c == current else ""}>{FLAGS.get(c, "")} {esc({"USA": "US", "GBR": "UK", "EU": "EU"}.get(c, G["countries"][c][0]))}</a>')
    return topics + '<nav class="gp gcty" aria-label="Economies">' + "".join(items) + '</nav>'

# the ten largest economies get a full page (largest first), plus the EU; the rest appear in the overview table
DEEP = ["USA", "CHN", "DEU", "JPN", "IND", "GBR", "FRA", "ITA", "CAN", "BRA", "EU"]
NAT_SRC = {"BRA": "Banco Central do Brasil and IBGE", "IND": "MoSPI (India's statistics ministry)", "CHN": "the National Bureau of Statistics of China"}

def _merge_national(G, today):
    """Brazil, India and China from their own statistics offices (data/national.json), where the OECD has nothing or older figures"""
    import json as _j, os as _o
    try: N = _j.load(open(_o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), "data", "national.json")))
    except Exception: return
    S = G["series"]; G["national"] = N
    for key, areas in (N.get("series") or {}).items():
        if key.startswith("_"): continue
        for a, v in areas.items():
            new = v["data"] if isinstance(v, dict) and "data" in v else v
            cur = (S.get(key) or {}).get(a); cur_d = cur["data"] if isinstance(cur, dict) and "data" in cur else cur
            if new and (not cur_d or max(new) >= max(cur_d)):
                # national figures win where they overlap; older history from the OECD or BIS is kept
                merged = dict(sorted({**(cur_d or {}), **new}.items())) if key in ("cpi_yy",) else new
                S.setdefault(key, {})[a] = {**v, "data": merged} if isinstance(v, dict) and "data" in v else merged
                S.setdefault("nat_src", {}).setdefault(a, set()).add(key)

def redirect_page(code, name):
    body = (f'<meta http-equiv="refresh" content="0; url=/g20/"><script>location.replace("/g20/")</script><main class="wrap">'
            f'<p>The Big Economies now covers the ten largest economies and the EU. {esc(name)} is no longer included; <a href="/g20/">see the overview</a>.</p></main>')
    return (f"/g20/{code.lower()}/", f"{name} · The Big Economies · Tyler Horn", "The Big Economies: the ten largest economies and the EU.", body)

def render(G, chart, spark, today=None):
    today = today or date.today()
    order = sorted([c for c in G["countries"] if c != "EU"], key=lambda c: G["countries"][c][0]) + ["EU"]
    _merge_eurostat(G); _merge_bis_cpi(G, today); _merge_national(G, today); _merge_us(G)
    M = {c: metrics(G, c, today) for c in order}
    pages = []

    # ---------- overview table ----------
    cols = [("Economy", None), ("GDP, last qtr (ann.)", "gdp_ann"), ("GDP, on a year earlier", "gdp_yy"), ("Inflation, 12-mo", "cpi"),
            ("Unemployment", "unemp"), ("Policy rate", "pol"), ("Real policy rate", "real"), ("10-year yield", "y10"),
            ("Currency vs $, YTD", "fx_ytd"), ("Stocks, 12-mo", "stk_12"), ("TFR", "tfr")]
    stale_of = {"gdp_ann": "gdp_stale", "gdp_yy": "gdp_stale", "cpi": "cpi_stale", "unemp": "unemp_stale", "pol": "pol_stale",
                "y10": "y10_stale", "stk_12": "stk_stale"}
    fmt = {"gdp_ann": lambda v: _sg(v), "gdp_yy": lambda v: _sg(v), "cpi": lambda v: _n(v), "unemp": lambda v: _n(v), "pol": lambda v: _n(v, 2),
           "real": lambda v: _sg(v), "y10": lambda v: _n(v, 2), "fx_ytd": lambda v: _sg(v), "stk_12": lambda v: _sg(v), "tfr": lambda v: f"{v:.2f}"}
    # fertility: the latest official national figure (tools/world.py), or the World Bank's (UN) estimate where there is none
    try:
        import world
        W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "world.json")))
        wbt = (W.get("wb") or {}).get("tfr") or {}
        for c in DEEP:
            tfr, lab = world._latest(c, W)[:2]
            if tfr is None and wbt.get(c): lab = max(wbt[c]); tfr = wbt[c][lab]
            if tfr is not None: M[c]["tfr"], M[c]["tfr_p"] = tfr, str(lab)
    except Exception as e:
        print("::warning::fertility column skipped:", repr(e)[:200])
    head = "".join(f'<th scope="col" data-k="{i}">{esc(t)}</th>' for i, (t, _) in enumerate(cols))
    rows = ""
    for c in DEEP:
        m = M[c]; tds = (f'<td><a href="/g20/{c.lower()}/">{FLAGS.get(c, "")} {esc(m["name"])}</a></td>' if c in DEEP
                         else f'<td>{FLAGS.get(c, "")} {esc(m["name"])}</td>')
        for _, k in cols[1:]:
            v = m.get(k)
            if k == "fx_ytd" and c == "USA": tds += '<td data-v="">$</td>'; continue
            st = m.get(stale_of.get(k, ""), False)
            if v is None: tds += '<td data-v="">–</td>'
            elif k == "tfr": tds += f'<td data-v="{v:.4f}" title="{esc(m.get("tfr_p", ""))}">{fmt[k](v)} <span class="per">{esc(m.get("tfr_p", "")[-4:])}</span></td>'
            else: tds += f'<td data-v="{v:.4f}"{" class=st" if st else ""}>{fmt[k](v)}{"*" if st else ""}</td>'
        rows += f'<tr{" class=agg" if c == "EU" else ""}>{tds}</tr>'
    sort_js = """<script>{const t=document.querySelector('.gt');t.querySelectorAll('th').forEach((th,i)=>th.addEventListener('click',()=>{
const b=t.tBodies[0],rs=[...b.rows].filter(r=>!r.classList.contains('agg')),agg=[...b.rows].filter(r=>r.classList.contains('agg'));
const asc=th.getAttribute('aria-sort')==='descending';t.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));th.setAttribute('aria-sort',asc?'ascending':'descending');
const val=r=>{if(i===0)return r.cells[0].textContent;const v=r.cells[i].dataset.v;return v===''?null:+v};
rs.sort((x,y)=>{const a=val(x),c=val(y);if(i===0)return asc?c.localeCompare(a):a.localeCompare(c);if(a===null)return 1;if(c===null)return -1;return asc?a-c:c-a});
rs.concat(agg).forEach(r=>b.appendChild(r));}));}</script>"""
    latest = max((M[c]["gdp_p"] for c in DEEP if M[c].get("gdp_p")), default="")
    body = PICK_CSS + f"""<main class="wrap g20">
<header class="jh"><span class="k">Data · 世界経済</span><h1>The Big Economies</h1>
<p class="lede">The ten largest economies and the EU, side by side: growth, inflation, jobs, interest rates, currencies and stocks, refreshed every day from official sources. Pick one for its full page.</p>
<p class="asof">Data fetched {esc(_plab(G['asOf']))}</p></header>
{picker(DEEP, G)}
<section class="js" id="table"><h2>At a glance <a class="pil" href="#table">¶</a></h2>
<div class="tw"><table class="gt"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>
<p class="gnote">Click a column to sort. GDP: OECD quarterly national accounts, latest quarter {esc(_plab(latest)) if latest else ''} at an annual rate, and the change on a year earlier. Inflation: consumer prices on a year earlier (the harmonised index for EU members and the UK; BLS for the U.S.). Unemployment: OECD harmonised rates; for Brazil, China and India the national measure (Brazil's PNAD, China's urban surveyed rate, India's monthly PLFS), which are not strictly comparable. Policy rates: BIS, latest. For China the BIS figure is the one-year loan prime rate, a lending benchmark, so no real rate is shown. Real policy rate: policy rate less core inflation where it is published (core PCE for the U.S., the Fed's target measure), headline otherwise; a rough, backward-looking gauge, since what matters is expected inflation and each economy's neutral rate. 10-year yields and share prices: OECD, monthly averages. Currencies: BIS, daily; plus means stronger against the dollar. * marks a reading more than a few months old; – means the series isn't published. For France, Germany, Italy and the EU the policy rate is the ECB's. TFR: total fertility rate, children per woman; the latest official national figure (England and Wales for the UK; the CDC's latest 12 months for the US); China publishes none, so its figure is the UN's estimate via the World Bank. Replacement is about 2.1.</p></section>
<div class="credit"><b>Credit where it's due.</b> Built in the spirit of Jason's <a href="https://econvitals.org/">Econvitals</a>, whose International table is the model for this page. Built by Tyler Horn with Claude.</div>
</main>{sort_js}"""
    pages.append(("/g20/", "The Big Economies · Tyler Horn",
                  "Growth, inflation, jobs, interest rates, currencies and stocks for the ten largest economies and the EU, side by side, refreshed daily from official sources.", body))

    # ---------- one page per economy: Econvitals' structure ----------
    for c in order:
        if c == "JPN":   # Japan has its own, fuller page; this address just forwards there
            pages.append(("/g20/jpn/", "Japan · The Big Economies · Tyler Horn", "Japan in depth.",
                          '<meta http-equiv="refresh" content="0; url=/japan/"><script>location.replace("/japan/")</script>'
                          '<main class="wrap"><p><a href="/japan/">Japan in depth →</a></p></main>')); continue
        pages.append(country_page(G, M[c], DEEP, chart, spark, today) if c in DEEP else redirect_page(c, G["countries"][c][0]))
    return pages

# ======================= country pages, Japan-in-depth style =======================
ISO2 = {"FRA": "FR", "DEU": "DE", "ITA": "IT", "EU": "XM"}
# central bank inflation targets: (target, low, high, note). None = no formal target.
TARGET = {"USA": (2, 1.9, 2.1, "The Fed's 2% goal is set for the PCE price index, so this page judges U.S. inflation by core PCE. The CPI, which comes out about two weeks earlier, is shown too."),
          "EU": (2, 1.9, 2.1, "The ECB targets 2% euro-area inflation over the medium term."),
          "FRA": (2, 1.9, 2.1, "The ECB targets 2% inflation for the euro area as a whole."), "DEU": (2, 1.9, 2.1, "The ECB targets 2% inflation for the euro area as a whole."),
          "ITA": (2, 1.9, 2.1, "The ECB targets 2% inflation for the euro area as a whole."), "JPN": (2, 1.9, 2.1, ""), "GBR": (2, 1.9, 2.1, ""),
          "CAN": (2, 1, 3, "The Bank of Canada aims for 2%, the midpoint of a 1 to 3% range."), "AUS": (2.5, 2, 3, "The Reserve Bank of Australia aims for 2 to 3%, at the midpoint."),
          "KOR": (2, 1.9, 2.1, ""), "IND": (4, 2, 6, "The Reserve Bank of India's target is 4%, with a band of 2 to 6%."),
          "IDN": (2.5, 1.5, 3.5, "Bank Indonesia's target is 2.5%, plus or minus 1 point."), "BRA": (3, 1.5, 4.5, "Brazil's target is 3%, with a tolerance of 1.5 points either way."),
          "MEX": (3, 2, 4, "Banxico's target is 3%, plus or minus 1 point."), "ZAF": (3, 2, 4, "South Africa moved to a 3% target, plus or minus 1 point, in November 2025."),
          "TUR": (5, 4.9, 5.1, "The central bank's medium-term target is 5%; it also sets interim year-end goals on the way down."),
          "RUS": (4, 3.9, 4.1, "")}
EU_AREAS = {"EU27_2020", "FRA", "DEU", "ITA"}

def _merge_eurostat(G):
    """use Eurostat's HICP (current) where the OECD's copy stopped when the HICP changed classification"""
    S = G["series"]
    for a in EU_AREAS:
        eu = (S.get("eu_yy_all") or {}).get(a)
        cur = (S.get("cpi_yy") or {}).get(a)
        if eu and (not cur or max(eu) > max(cur["data"])):
            S.setdefault("cpi_yy", {})[a] = {"freq": "M", "method": "HICP", "data": eu}
        for k, ek in (("core", "eu_yy_core"), ("food", "eu_yy_food"), ("energy", "eu_yy_energy"), ("serv", "eu_yy_serv"),
                      ("cpi_ix", "eu_ix_all"), ("core_ix", "eu_ix_core")):
            e = (S.get(ek) or {}).get(a); c = (S.get(k) or {}).get(a)
            if e and (not c or max(e) > max(c)): S.setdefault(k, {})[a] = e

def _merge_bis_cpi(G, today):
    """where the OECD's consumer prices have gone stale, use the BIS's long CPI series (same national index)"""
    S = G["series"]; src = S.setdefault("cpi_src", {})
    for code, (name, oa, ca, ya, ba, cur, pa) in G["countries"].items():
        if code == "EU": continue
        b = ISO2.get(code, ba)
        by = (S.get("bis_cpi_yy") or {}).get(b); bi = (S.get("bis_cpi_ix") or {}).get(b)
        cur_ = (S.get("cpi_yy") or {}).get(ca)
        if by and (not cur_ or max(by) > max(cur_["data"])) and _months_old(max(by), today) <= 6:
            S.setdefault("cpi_yy", {})[ca] = {"freq": "M", "method": "N", "data": by}; src[ca] = "BIS"
        ci = (S.get("cpi_ix") or {}).get(ca)
        if bi and (not ci or max(bi) > max(ci)): S.setdefault("cpi_ix", {})[ca] = bi

def _yy(ix):
    out = {}
    for p, v in ix.items():
        a = ix.get(_mshift(p, -12))
        if a: out[p] = (v / a - 1) * 100
    return out

def _merge_us(G):
    """U.S. prices, pay and payrolls from BLS and BEA (data/g20.json "us", fetched from FRED) in place of the OECD's copies:
    12-month rates from the unadjusted indexes, as BLS computes them; short-run rates from BLS's own seasonally adjusted indexes;
    and the PCE price index, which is what the Fed targets. A month BLS did not publish (October 2025) stays blank."""
    U = G["series"].get("us") or {}
    if not U.get("cpi_nsa") or G.get("_us_merged"): return
    S = G["series"]; G["_us_merged"] = True
    S.setdefault("cpi_yy", {})["USA"] = {"freq": "M", "method": "N", "data": _yy(U["cpi_nsa"])}
    S.setdefault("cpi_src", {})["USA"] = "BLS"
    for k, u in (("core", "core_nsa"), ("food", "food_nsa"), ("energy", "energy_nsa"), ("serv", "serv_nsa")):
        if U.get(u): S.setdefault(k, {})["USA"] = _yy(U[u])
    for k, u in (("cpi_ix", "cpi_nsa"), ("core_ix", "core_nsa"), ("cpi_ix_sa", "cpi_sa"), ("core_ix_sa", "core_sa"), ("pce_ix_sa", "pce"), ("core_pce_ix_sa", "core_pce")):
        if U.get(u): S.setdefault(k, {})["USA"] = U[u]
    for k, u in (("pce_yy", "pce"), ("core_pce_yy", "core_pce"), ("earn_yy", "ahe")):
        if U.get(u): S.setdefault(k, {})["USA"] = _yy(U[u])
    if U.get("payems"):
        q = {}
        for p, v in U["payems"].items(): q.setdefault(_q_of(p), []).append(v)
        S.setdefault("emp_q", {})["USA"] = {k: sum(v) / 3 for k, v in sorted(q.items()) if len(v) == 3}

def _ser(S, key, area, today, max_age=12):
    s = (S.get(key) or {}).get(area)
    if isinstance(s, dict) and "data" in s: s = s["data"]
    if not s: return None
    s = {k: v for k, v in s.items() if v == v and v is not None}
    if not s: return None
    if _months_old(max(s), today) > max_age: return None
    if len(s) >= 8 and len({v for k, v in sorted(s.items())[-6:]}) == 1: return None   # frozen, not measured
    return dict(sorted(s.items()))

def _mshift(p, k):
    t = int(p[:4]) * 12 + int(p[5:7]) - 1 + k; return f'{t // 12}-{t % 12 + 1:02d}'

def _sa(s):
    """seasonally adjust a monthly index: divide by each calendar month's typical ratio to its centred 12-month average (last 6 years)"""
    ks = sorted(s)
    if len(ks) < 48: return None
    ratios = {}
    for i in range(6, len(ks) - 6):
        win = [s.get(_mshift(ks[i], j)) for j in range(-6, 7)]
        if None in win: continue
        ma = (sum(win[1:12]) + (win[0] + win[12]) / 2) / 12
        ratios.setdefault(ks[i][5:7], []).append((ks[i], s[ks[i]] / ma))
    f = {}
    for mm, rs in ratios.items():
        rs = sorted(r for _, r in sorted(rs)[-6:]); f[mm] = rs[len(rs) // 2] if len(rs) % 2 else (rs[len(rs) // 2 - 1] + rs[len(rs) // 2]) / 2
    if len(f) < 12: return None
    g = 1
    for v in f.values(): g *= v
    g = g ** (1 / 12)
    return {k: s[k] / (f[k[5:7]] / g) for k in ks}

def _ar(sa, p, k):
    if not sa or p not in sa: return None
    a = sa.get(_mshift(p, -k)); return None if not a else ((sa[p] / a) ** (12 / k) - 1) * 100

def _onb(s, day):
    ks = [k for k in s if k <= day]; return s[max(ks)] if ks else None

def _yrs(series, y0):
    out = []
    for p, v in series:
        if p[:4] < y0 or v is None: continue
        if 'Q' in p: x = int(p[:4]) + (int(p[-1]) - 1) / 4
        elif len(p) == 7: x = int(p[:4]) + (int(p[5:7]) - 1) / 12
        else: x = int(p[:4]) + (int(p[5:7]) - 1) / 12 + (int(p[8:]) - 1) / 365
        out.append((x, v))
    return out

def _q_of(p): return f'{p[:4]}-Q{(int(p[5:7]) - 1) // 3 + 1}'

QUOTED_IN_DOLLARS = {"EUR": "euro", "GBP": "pound", "AUD": "Australian dollar"}   # market convention: dollars per unit

def country_page(G, m, order, chart, spark, today):
    S = G["series"]; code = m["code"]; name, oa, ca, ya, ba, cur, pa = G["countries"][code]
    b2 = ISO2.get(code, ba); eu = code == "EU"
    bop_a = "EU27_2020" if eu else oa; kei_a = "EU" if eu else oa; ea = "EA20" if eu else oa
    get = lambda key, area, age=12: _ser(S, key, area, today, age)
    gget = lambda key: _ser(S.get("gdp", {}), key, oa, today, 12)
    pct = lambda v, d=1: '–' if v is None else ('−' if v < 0 else '') + f'{abs(v):.{d}f}%'
    sp = lambda v, d=1: '–' if v is None else f'{_sg(v, d)}%'
    bp = lambda v: '–' if v is None else f'{_sg(v, 0)} bp'
    per = lambda p: f' <span class="per">· {_plab(p)}</span>'
    tail = lambda s, n: [v for _, v in sorted(s.items())][-n:]
    tgt = TARGET.get(code)

    # ---------- series ----------
    cpi = get("cpi_yy", ca, 6); core = get("core", ca, 6); food = get("food", ca, 6); energy = get("energy", ca, 6); serv = get("serv", ca, 6)
    cpi_ix = get("cpi_ix", ca, 6); core_ix = get("core_ix", ca, 6)
    cpi_sa = get("cpi_ix_sa", ca, 6) or (_sa(cpi_ix) if cpi_ix else None); core_sa = get("core_ix_sa", ca, 6) or (_sa(core_ix) if core_ix else None)
    official_sa = bool(get("cpi_ix_sa", ca, 6))
    pce = get("pce_yy", ca, 6); cpce = get("core_pce_yy", ca, 6); pce_sa = get("pce_ix_sa", ca, 6); cpce_sa = get("core_pce_ix_sa", ca, 6)
    unemp = get("unemp", oa, 9); youth = get("youth", oa, 9)
    emp_rate = get("emp_rate", ea, 12); part = get("part_rate", ea, 12); emp_q = get("emp_q", kei_a, 12)
    earn = get("earn_yy", kei_a if not eu else "EA20", 12) or get("earn_yy", kei_a, 12); ulc = get("ulc_yy", kei_a, 12) or get("ulc_yy", "EA20", 12)
    ip_ix = get("ip_ix", kei_a, 9); ret_ix = get("retail_ix", kei_a, 9); ip_yy = get("ip_yy", kei_a, 9); ret_yy = get("retail_yy", kei_a, 9)
    def _smooth_ok(ix):   # some indexes are not continuous series; drop any that jump more than 8% in a month
        if not ix: return ix
        ks = sorted(ix)[-7:]
        return None if any(abs(ix[b] / ix[a] - 1) > 0.08 for a, b in zip(ks, ks[1:]) if _mshift(a, 1) == b) else ix
    ip_ix, ret_ix = _smooth_ok(ip_ix), _smooth_ok(ret_ix)
    cars = get("cars_yy", kei_a, 9); permits = get("permits_yy", kei_a, 12)
    cli = get("cli", oa, 6); bconf = get("bconf", "EA20" if eu else kei_a, 6); cconf = get("cconf", "EA20" if eu else kei_a, 6)
    bts = {k: get(k, ea, 9) for k in ("bts_ob", "bts_pr", "bts_xr", "bts_em", "bts_sp", "bts_curt")}
    defl = get("gdp_defl", oa, 12); gnom = get("gdp_nom", oa, 12)
    cagdp = get("ca_gdp", bop_a, 15)
    reer = get("reer", b2); house = get("house_real_yy", b2, 15); credit = get("credit_gdp", b2, 15); dsr = get("dsr", b2, 15)
    r3m = get("r3m", ya, 6); y10 = get("y10", ya, 6); call = get("call", kei_a if not eu else "EA20", 6) or get("call", ya, 6)
    us10 = get("y10", "USA", 6)
    pol_d = None if m.get("pol_stale") else {k: v for k, v in (S.get("policy_d", {}).get(pa) or {}).items() if v == v}
    fx_d = {k: v for k, v in (S.get("fx", {}).get(cur) or {}).items() if v == v} if cur != "USD" and m.get("fx") is not None else None
    stk = dict(m["stk_series"]) if m.get("stk_series") else None

    # real wages: earnings growth less inflation over the same months
    realw = None
    if earn and cpi:
        realw = {}
        for p, v in earn.items():
            if 'Q' in p:
                ms = [f'{p[:4]}-{3 * int(p[-1]) - i:02d}' for i in (2, 1, 0)]
                cs = [cpi.get(x) for x in ms]
                if None in cs: continue
                c_ = sum(cs) / 3
            else:
                c_ = cpi.get(p)
                if c_ is None: continue
            realw[p] = ((1 + v / 100) / (1 + c_ / 100) - 1) * 100
        realw = realw or None
    infl_key = core if core else cpi      # the trend measure we judge against the target
    infl_lab = "core inflation" if core else "inflation"
    infl_sa = core_sa if core else cpi_sa
    if cpce:   # the U.S.: the Fed's target is set for the PCE price index, so judge it by core PCE
        infl_key, infl_lab, infl_sa = cpce, "core PCE inflation", cpce_sa

    # current account by part, as a share of GDP over four quarters (BOP dollars / nominal GDP in dollars)
    ca_rows, ca_note = [], ''
    def gdp_usd(q):
        if not gnom or q not in gnom: return None
        if cur == "USD": fx_ = 1
        else:
            fm = (S.get("fx_m") or {}).get(cur) or {}
            vals = [fm.get(f'{q[:4]}-{3 * int(q[-1]) - i:02d}') for i in (2, 1, 0)]
            if None in vals: return None
            fx_ = sum(vals) / 3
        return gnom[q] * 10 ** (S.get("gdp_nom_mult", {}).get(oa, 6)) / fx_
    def qsh(q, k): t = int(q[:4]) * 4 + int(q[-1]) - 1 - k; return f'{t // 4}-Q{t % 4 + 1}'
    parts = {k: (S.get(k) or {}).get(bop_a) for k in ("bop_g", "bop_s", "bop_in1", "bop_in2", "bop_ca")}
    if parts["bop_ca"] and gnom and cagdp:
        lq = max(q for q in parts["bop_ca"] if q in gnom) if any(q in gnom for q in parts["bop_ca"]) else None
        def share(k, q, scale):
            s_ = parts.get(k); qs = [qsh(q, i) for i in range(4)]
            if not s_ or any(x not in s_ for x in qs): return None
            gd = [gdp_usd(x) for x in qs]
            if None in gd: return None
            return sum(s_[x] for x in qs) * 1e6 / (sum(gd) * scale) * 100
        if lq and _months_old(lq, today) <= 15:
            pub = [cagdp.get(qsh(lq, i)) for i in range(4)]
            scale = None
            if None not in pub:
                target_ca = sum(pub) / 4
                for sc in (1, 4):
                    mine = share("bop_ca", lq, sc)
                    if mine is not None and abs(mine - target_ca) <= max(0.6, abs(target_ca) * 0.15): scale = sc; break
            if scale:
                for k, lab in (("bop_g", "Goods trade"), ("bop_s", "Services trade"), ("bop_in1", "Primary income (mostly investment income)"), ("bop_in2", "Secondary income (transfers)"), ("bop_ca", "<b>Current account</b>")):
                    ca_rows.append([lab, sp(share(k, lq, scale)), sp(share(k, qsh(lq, 4), scale))])
                ca_note = f'Four quarters to {_plab(lq)}, as a share of GDP. OECD balance of payments in US dollars, divided by OECD nominal GDP converted at BIS average exchange rates; the total is checked against the OECD\'s own current-account ratio.'
    if not ca_rows and cagdp:
        p = max(cagdp); a_ = [cagdp.get(qsh(p, i)) for i in range(4)]; b_ = [cagdp.get(qsh(p, i)) for i in range(4, 8)]
        ca_rows = [["<b>Current account</b>", sp(sum(a_) / 4 if None not in a_ else cagdp[p]), sp(sum(b_) / 4 if None not in b_ else None)]]
        ca_note = f'Four quarters to {_plab(p)}, as a share of GDP. OECD balance of payments.'

    # ---------- key indicators ----------
    T = []
    def tile(lab, val, unit, period, note, href, sl): T.append((lab, val, unit, period, note, href, sl))
    if m.get("gdp_ann") is not None:
        tile("Real GDP", f'{_sg(m["gdp_ann"])}%', "q/q ann.", _plab(m["gdp_p"]), f'{_sg(m.get("gdp_yy"))}% on a year earlier' if m.get("gdp_yy") is not None else "", "#gdp", spark([v for _, v in m["gdp_series"][-12:]], 0))
    if unemp:
        p, v = _last(unemp); a_ = _ago(unemp, p, 12) if 'Q' not in p else _ago(unemp, p, 12)
        tile("Unemployment", f'{v:.1f}%', "", _plab(p), f'{a_:.1f}% a year earlier' if a_ is not None else "", "#labor", spark(tail(unemp, 24)))
    if emp_rate:
        p, v = _last(emp_rate); a_ = _ago(emp_rate, p, 12)
        tile("Employment rate", f'{v:.1f}%', "ages 15–64", _plab(p), f'{_sg(v - a_)} pt on a year earlier' if a_ is not None else "", "#labor", spark(tail(emp_rate, 12)))
    if realw:
        p, v = _last(realw); tile("Real wages", f'{_sg(v)}%', "y/y", _plab(p), "average earnings less inflation" if code == "BRA" else "hourly earnings less inflation", "#wages", spark(tail(realw, 12), 0))
    if cpi:
        p, v = _last(cpi); tile("Inflation", f'{v:.1f}%', "y/y", _plab(p), ("CPI; the 2% target is for PCE" if cpce else f'target {tgt[0]:g}%') if tgt else "no formal target", "#inflation", spark(tail(cpi, 24), tgt[0] if tgt else None))
    if core:
        p, v = _last(core); tile("Core inflation", f'{v:.1f}%', "y/y", _plab(p), "BCB trimmed mean" if code == "BRA" else "CPI less food and energy" if cpce else "less food and energy", "#inflation", spark(tail(core, 24), tgt[0] if tgt else None))
    if cpce:
        p, v = _last(cpce); tile("Core PCE inflation", f'{v:.1f}%', "y/y", _plab(p), "the Fed's target measure", "#inflation", spark(tail(cpce, 24), tgt[0] if tgt else None))
    steps = []
    if pol_d:
        for k in sorted(pol_d):
            if not steps or pol_d[k] != steps[-1][1]: steps.append((k, pol_d[k]))
    if m.get("pol") is not None:
        note = (f'last changed {_plab(steps[-1][0])}' if len(steps) > 1 else m["cb"]) if not m.get("pol_stale") else "last set; " + m["cb"]
        tile("Loan prime rate, 1-yr" if code == "CHN" else "Policy rate", f'{m["pol"]:.2f}%', "", _plab(m["pol_p"]), note, "#markets", spark([v for _, v in m.get("pol_series", [])[-24:]]))
    if m.get("y10") is not None:
        tile("10-year yield", f'{m["y10"]:.2f}%', "", _plab(m["y10_p"]) + " avg", f'{_sg(m["y10_ytd"], 0)} bp this year' if m.get("y10_ytd") is not None else "", "#markets", spark([v for _, v in m["y10_series"][-24:]]))
    if m.get("fx") is not None:
        fxl, fxv = (f'Dollars per {QUOTED_IN_DOLLARS[cur]}', f'{1 / m["fx"]:.4f}') if cur in QUOTED_IN_DOLLARS else (f'{cur} per dollar', f'{m["fx"]:,.{4 if m["fx"] < 2 else 2 if m["fx"] < 200 else 0}f}')
        tile(fxl, fxv, "", _plab(m["fx_p"]),
             f'{cur} {_sg(m["fx_ytd"])}% vs $ this year' if m.get("fx_ytd") is not None else "", "#markets", spark([v for _, v in m["fx_series"][::5]]))
    if m.get("stk_12") is not None:
        tile("Share prices", f'{_sg(m["stk_12"])}%', "12 mo", _plab(m["stk_p"]) + " avg", "", "#markets", spark([v for _, v in m["stk_series"][-24:]]))
    if bconf:
        p, v = _last(bconf); tile("Business confidence", f'{v:.1f}', "", _plab(p), "100 = long-run average", "#activity", spark(tail(bconf, 24), 100))
    elif cli:
        p, v = _last(cli); tile("Leading indicator", f'{v:.1f}', "", _plab(p), "100 = trend", "#activity", spark(tail(cli, 24), 100))
    if cagdp:
        p, v = _last(cagdp); a4 = [_ago(cagdp, p, 3 * i) for i in range(4)]
        tile("Current account", f'{_sg(v)}%', "of GDP", _plab(p), f'{_sg(sum(a4) / 4)}% over four quarters' if None not in a4 else "latest quarter", "#external", spark(tail(cagdp, 12), 0))
    if len(T) < 12 and youth:
        p, v = _last(youth); tile("Youth unemployment", f'{v:.1f}%', "ages 15–24", _plab(p), "", "#labor", spark(tail(youth, 24)))
    ip_tile = ip_yy
    if ip_ix:   # the index the activity table uses, when there is one
        ip_tile = {k: (v / ip_ix[_mshift(k, -12)] - 1) * 100 for k, v in ip_ix.items() if ip_ix.get(_mshift(k, -12))} or ip_yy
    if len(T) < 12 and ip_tile:
        p, v = _last(ip_tile); tile("Industrial value added" if code == "CHN" else "Industrial production", f'{_sg(v)}%', "y/y", _plab(p), "", "#activity", spark(tail(ip_tile, 24), 0))
    T = T[:12]
    tile_html = ''.join(f'<a class="jt" href="{h}"><span class="l">{esc(a)}</span><span class="n">{esc(b)}{f"<small>{esc(c)}</small>" if c else ""}</span>'
                        f'{sl}<span class="p">{esc(p_)}</span>{f"<span class=c>{esc(e)}</span>" if e else ""}</a>' for a, b, c, p_, e, h, sl in T)

    # ---------- four questions ----------
    iv = _last(infl_key)[1] if infl_key else None; ip_ = _last(infl_key)[0] if infl_key else None
    i3 = _ar(infl_sa, ip_, 3) if infl_sa and ip_ else None
    real_rate = (m["pol"] - iv) if (m.get("pol") is not None and not m.get("pol_stale") and iv is not None and code != "CHN") else None
    def q(title, rows, txt, href, link):
        rows = [(a, b) for a, b in rows if b not in (None, '–')]
        if len(rows) < 2: return ''
        return (f'<div class="q"><h3>{esc(title)}</h3><dl>' + ''.join(f'<dt>{esc(a)}</dt><dd>{esc(b)}</dd>' for a, b in rows) +
                f'</dl><p>{esc(txt)}</p><a href="{href}">{esc(link)} →</a></div>')
    Q = []
    if tgt:
        Q.append(q(f'Is inflation back to {tgt[0]:g}%?', [(f'{infl_lab[0].upper() + infl_lab[1:]}, past 12 months', pct(iv)), ('Recent pace (3-month, annualized)', pct(i3)), ('Target', f'{tgt[0]:g}%')],
                   f'The central bank aims for {tgt[0]:g}% inflation. ' + ('The Fed\'s goal is set for the PCE price index, and core PCE, which leaves out food and energy, is the cleaner read on the trend. ' if cpce else (('Core strips out the most volatile prices, so it is the cleaner read on the trend. ' if code == "BRA" else 'Core leaves out food and energy, so it is the cleaner read on the trend. ') if core else '')) + 'The 12-month rate says where inflation has been; the recent pace says where it is heading.', '#inflation', 'Inflation'))
    else:
        Q.append(q('Is inflation cooling?', [('Inflation, past 12 months', pct(iv)), ('Recent pace (3-month, annualized)', pct(i3)), ('Six months earlier', pct(_ago(infl_key, ip_, 6)) if infl_key else None)],
                   'There is no formal inflation target here. Compare the past year with the recent pace, and with where it stood six months ago.', '#inflation', 'Inflation'))
    if realw:
        Q.append(q('Are wages beating prices?', [('Hourly earnings, on a year earlier', sp(_last(earn)[1])), ('Less inflation (real wages)', sp(_last(realw)[1])),
                                                 ('Unit labour costs, on a year earlier', sp(_last(ulc)[1]) if ulc else None)],
                   'Pay rising faster than prices lets households keep spending. But pay rising much faster than output per worker pushes up labour costs, and with them prices.', '#wages', 'Wages'))
    else:
        u_now = _last(unemp)[1] if unemp else None; u_ago = _ago(unemp, _last(unemp)[0], 12) if unemp else None
        Q.append(q('Are jobs holding up?', [('Unemployment rate', pct(u_now)), ('A year earlier', pct(u_ago)), ('Employment rate, ages 15–64', pct(_last(emp_rate)[1]) if emp_rate else None)],
                   'A rising unemployment rate is the clearest sign that an economy is losing steam.', '#labor', 'Labor market'))
    cli_dir = None
    if cli:
        p, v = _last(cli); a3 = _ago(cli, p, 3)
        cli_dir = f'{v:.1f}, ' + ("rising" if a3 is not None and v > a3 else "falling" if a3 is not None and v < a3 else "flat")
    Q.append(q('Is the economy growing?', [('Real GDP, last quarter (annualized)', sp(m.get("gdp_ann"))), ('Past four quarters', sp(m.get("gdp_yy"))), ('OECD leading indicator', cli_dir)],
               "One quarter is noisy and often revised. The four-quarter change is the steadier read; the OECD's leading indicator is built to turn before the economy does: above 100 means activity is above its long-run trend, and rising means it is gaining.", '#gdp', 'GDP'))
    Q.append(q('Is money tight or loose?', [('Policy rate', pct(m.get("pol"), 2) if not m.get("pol_stale") else None), (f'Less {infl_lab} (real rate)', sp(real_rate)),
                                            ('10-year yield, this year', bp(m.get("y10_ytd")))],
               'Subtract inflation from the policy rate to get the real rate. Below zero, borrowing is cheap after inflation. How far above zero counts as tight depends on the neutral rate, which is higher in fast-growing economies and nobody observes directly.', '#markets', 'Central bank and markets'))
    q_html = ''.join(x for x in Q if x)

    # ---------- tables ----------
    def tbl(cols, rows, note=''):
        rows = [r for r in rows if r is not None and (isinstance(r, str) or any(v not in ('–', None, '') for v in r[1:]))]
        clean = []
        for i, r in enumerate(rows):   # drop sub-heads with nothing under them
            if isinstance(r, str) and (i + 1 >= len(rows) or isinstance(rows[i + 1], str)): continue
            clean.append(r)
        if not any(not isinstance(r, str) for r in clean): return ''
        h = '<tr>' + ''.join(f'<th>{esc(c)}</th>' for c in cols) + '</tr>'
        for r in clean:
            if isinstance(r, str): h += f'<tr class="sh"><td colspan="{len(cols)}">{esc(r)}</td></tr>'; continue
            h += '<tr>' + ''.join(f'<td>{v}</td>' if i == 0 else f'<td>{esc(v)}</td>' for i, v in enumerate(r)) + '</tr>'
        return f'<div class="tw"><table class="vt">{h}</table></div>' + (f'<p class="tn">{note}</p>' if note else '')
    def lvl(lab, s, fmt, back=(1, 12)):
        if not s: return None
        p, v = _last(s); qd = 'Q' in p
        b1 = _ago(s, p, 3 if qd else back[0]); b2_ = _ago(s, p, back[1])
        return [lab + per(p), fmt(v), fmt(b1), fmt(b2_)]

    # GDP
    comp = [("<b>Real GDP</b>", "qq", "yy"), ("Household spending", "hh_qq", "hh_yy"), ("Government spending", "gov_qq", "gov_yy"),
            ("Investment", "inv_qq", "inv_yy"), ("Exports", "exp_qq", "exp_yy"), ("Imports", "imp_qq", "imp_yy")]
    grows = []
    for lab, kq, ky in comp:
        sq, sy = gget(kq), gget(ky)
        if not sq: continue
        p, v = _last(sq); grows.append([lab, sp(((1 + v / 100) ** 4 - 1) * 100), sp(sy.get(p) if sy else None)])
    other = []
    if gnom:
        p = max(gnom); a_ = gnom.get(qsh(p, 4)); other.append(['Nominal GDP' + per(p), '–', sp((gnom[p] / a_ - 1) * 100 if a_ else None)])
    if defl:
        p = max(defl); a_ = defl.get(qsh(p, 4)); other.append(['GDP price deflator' + per(p), '–', sp((defl[p] / a_ - 1) * 100 if a_ else None)])
    gdp_tbl = tbl(["Component", "Last quarter (ann.)", "Four quarters"], grows + (['Other measures'] + other if other else []),
                  f'Real, seasonally adjusted, through {_plab(m["gdp_p"])}. OECD quarterly national accounts. Components are growth rates, not contributions.' if m.get("gdp_p") else '')
    gdp_chart = chart([("Real GDP growth, annualized", "var(--red)", _yrs(m["gdp_series"], "2022"), False)], lambda t: f'{t:g}%',
                      "Real GDP, % change on the previous quarter at an annual rate", zero=0) if m.get("gdp_series") else ''

    # labor
    lab_rows = [lvl("Unemployment rate", unemp, lambda v: pct(v)), lvl("Youth unemployment, ages 15–24", youth, lambda v: pct(v)),
                lvl("Employment rate, ages 15–64", emp_rate, lambda v: pct(v)), lvl("Participation rate, ages 15–64", part, lambda v: pct(v))]
    if emp_q:
        p = max(emp_q); a1, a4, a8 = emp_q.get(qsh(p, 1)), emp_q.get(qsh(p, 4)), emp_q.get(qsh(p, 8))
        lab_rows.append([('Payroll employment' if code == "USA" and S.get("us") else 'Employment') + ', change on a year earlier' + per(p), sp((emp_q[p] / a4 - 1) * 100 if a4 else None),
                         sp((a1 / emp_q.get(qsh(p, 5)) - 1) * 100 if a1 and emp_q.get(qsh(p, 5)) else None), sp((a4 / a8 - 1) * 100 if a4 and a8 else None)])
    UNOTE = {"BRA": "Unemployment: IBGE's PNAD Contínua, rolling three months, ages 14+. ", "CHN": "Unemployment: NBS urban surveyed rate (cities only). ",
             "IND": "Unemployment: MoSPI's monthly PLFS, current weekly status, ages 15+, rural and urban. "}
    lab_tbl = tbl(["Measure", "Latest", "Period before", "Year before"], lab_rows,
                  UNOTE.get(code, "") + ("Employment and participation: " if code in UNOTE else "") + "OECD labour force statistics, seasonally adjusted. Monthly rates where the country publishes them, quarterly otherwise; the employment and participation rates are quarterly." + (" Payroll employment: BLS establishment survey, quarterly average (via FRED)." if code == "USA" and S.get("us") else ""))

    # wages
    wrow = lambda lab, s: lvl(lab, s, lambda v: sp(v))
    wage_tbl = tbl(["% change on a year earlier", "Latest", "Period before", "Year before"],
                   [wrow("Average monthly earnings (PNAD)" if code == "BRA" else "Hourly earnings", earn),
                    wrow("<b>Real earnings</b> (less inflation)" if code == "BRA" else "<b>Real hourly earnings</b> (less inflation)", realw), wrow("Unit labour costs", ulc)],
                   ("IBGE's PNAD Contínua: average usual monthly earnings of all workers, rolling three months. " if code == "BRA" else "") + ("Hourly earnings: BLS average hourly earnings of all private employees (via FRED). Unit labour costs: OECD." if code == "USA" and S.get("us") else "OECD key economic indicators: hourly earnings (manufacturing or the whole economy, depending on the country) and unit labour costs.") + " Real earnings deflate by consumer prices over the same months.")
    wl = []
    if realw: wl.append(("Real hourly earnings", "var(--red)", _yrs(sorted(realw.items()), "2019"), False))
    if earn: wl.append(("Average earnings" if code == "BRA" else "Hourly earnings", "var(--ink)", _yrs(sorted(earn.items()), "2019"), False))
    wage_chart = chart(wl, lambda t: f'{t:g}%', "Wages, % change on a year earlier", zero=0) if wl else ''

    # inflation
    def irow(lab, sa_, yy):
        if not yy: return None
        p = max(yy); return [lab + per(p), pct(_ar(sa_, p, 3)), pct(_ar(sa_, p, 6)), pct(yy[p])]
    inf_rows = [irow("All items", cpi_sa, cpi), irow("<b>Core</b> (less food and energy)", core_sa, core), irow("Food", None, food),
                irow("Energy", None, energy), irow("Services less energy services" if cpce else "Services", None, serv)]
    if cpce: inf_rows += ["PCE price index (the Fed's target measure)", irow("All items", pce_sa, pce), irow("<b>Core</b> (less food and energy)", cpce_sa, cpce)]
    method = (S.get("cpi_yy", {}).get(ca) or {}).get("method", "N")
    inf_tbl = tbl(["Consumer prices, %", "3-mo ann.", "6-mo ann.", "12-mo"], inf_rows,
                  ("Consumer price index: Bureau of Labor Statistics; PCE price index: Bureau of Economic Analysis; both via FRED. 12-month rates are from the unadjusted indexes, as BLS reports them. BLS published no October 2025 index, so October 2026 has no 12-month rate. " if S.get("cpi_src", {}).get(ca) == "BLS" else "Eurostat harmonised index (HICP). " if ca in EU_AREAS else "National consumer price index, via the Bank for International Settlements" + ("; components from the OECD. " if (food or core) else ". ") if S.get("cpi_src", {}).get(ca) == "BIS" else "OECD consumer price statistics" + (" (harmonised index). " if method == "HICP" else ". "))
                  + ("Short-run rates are annualized from the agencies' seasonally adjusted indexes." if official_sa else "Short-run rates are annualized from the price index after this page's own seasonal adjustment (each month's typical gap from its 12-month average over the past six years), so treat them as a guide to direction."))
    pipe = []
    if defl:
        p = max(defl); a_ = defl.get(qsh(p, 4)); pipe.append(['GDP price deflator, on a year earlier' + per(p), sp((defl[p] / a_ - 1) * 100 if a_ else None)])
    if bts["bts_sp"]:
        p, v = _last(bts["bts_sp"]); pipe.append(['Manufacturers planning to raise prices, net balance' + per(p), f'{_sg(v, 0)}'])
    pipe_tbl = tbl(["Pipeline", "Latest"], pipe, "OECD: the GDP deflator covers everything produced at home, not just what consumers buy; the business survey balance is the share of firms expecting to raise selling prices less the share expecting to cut them.") if pipe else ''
    il = []
    if cpi: il.append(("All items", "var(--g2)" if core else "var(--red)", _yrs(sorted(cpi.items()), "2019"), False))
    if core: il.append(("Core CPI" if cpce else "Core", "var(--ink)" if cpce else "var(--red)", _yrs(sorted(core.items()), "2019"), False))
    if cpce: il.append(("Core PCE", "var(--red)", _yrs(sorted(cpce.items()), "2019"), False))
    inf_chart = chart(il, lambda t: f'{t:g}%', f'Inflation, % change on a year earlier' + (f' (band: the {tgt[0]:g}% target)' if tgt else ''), zero=0,
                      band=(tgt[1], tgt[2]) if tgt else None) if il else ''

    # central bank and markets
    ystart = f'{today.year - 1}-12-31' if today.month > 1 else f'{today.year - 2}-12-31'
    def drow(lab, s, dgt=2, unit='%', pctchg=False, inv=False):
        if not s: return None
        d, v = _last(s); w = _onb(s, (date.fromisoformat(d) - timedelta(days=7)).isoformat()); y0 = _onb(s, ystart)
        if inv: return [lab + per(d), f'{v:,.{dgt}f}{unit}', '–' if w is None else f'{_sg((w / v - 1) * 100)}%', '–' if y0 is None else f'{_sg((y0 / v - 1) * 100)}%']
        ch = (lambda a: '–' if a is None else f'{_sg((v / a - 1) * 100)}%') if pctchg else (lambda a: '–' if a is None else bp((v - a) * 100))
        return [lab + per(d), f'{v:,.{dgt}f}{unit}', ch(w), ch(y0)]
    def mrow_(lab, s, dgt=2, unit='%', pctchg=False):
        if not s: return None
        p, v = _last(s); y0 = s.get(f'{int(ystart[:4])}-12')
        ch = (lambda a: '–' if a is None else f'{_sg((v / a - 1) * 100)}%') if pctchg else (lambda a: '–' if a is None else bp((v - a) * 100))
        return [lab + per(p), _n(v, dgt) + unit, '–', ch(y0)]
    gap = {k: y10[k] - us10[k] for k in y10 if us10 and k in us10} if y10 and us10 and code != "USA" else None
    fxd = 4 if (m.get("fx") or 0) < 2 else 2 if (m.get("fx") or 0) < 200 else 0
    mk_rows = ['Rates', drow("Policy rate", pol_d) if pol_d else None, mrow_("Overnight interbank rate", call), mrow_("3-month rate", r3m), mrow_("10-year government yield", y10),
               mrow_(f"{name} minus U.S., 10-year", gap, 2, " pt") if gap else None,
               'Currency and stocks', (drow(f'Dollars per {QUOTED_IN_DOLLARS[cur]}', {k: 1 / v for k, v in fx_d.items()}, 4, '', True) if cur in QUOTED_IN_DOLLARS
                                    else drow(f'{cur} per dollar (changes: {cur} vs $)', fx_d, fxd, '', True, True)) if fx_d else None, mrow_("Share prices (index)", stk, 1, '', True) if stk else None]
    if reer:
        p, v = _last(reer); a_ = _ago(reer, p, 12); mk_rows.append(['Real effective exchange rate' + per(p), f'{v:.1f}', '–', f'{_sg((v / a_ - 1) * 100)}% y/y' if a_ else '–'])
    mk_tbl = tbl(["Market", "Latest", "1 week", "This year"], mk_rows,
                 "Policy rates and the dollar exchange rate: BIS, daily. Interbank, 3-month and 10-year rates and share prices: OECD, monthly averages, so they have no one-week change. Currency changes are the currency against the dollar, so plus means stronger. Real effective exchange rate: BIS broad index; higher means a dearer currency after inflation. Changes in rates are in basis points (100 bp = 1 point). This year compares with the end of last year: the last daily reading, or December's average for monthly series.")
    lead = ''
    if m.get("pol") is not None and not m.get("pol_stale"):
        moves = [(steps[i][0], steps[i][1] - steps[i - 1][1]) for i in range(1, len(steps))]
        last_move = (f'The last move was a {"cut" if moves[-1][1] < 0 else "rise"} of {abs(moves[-1][1]) * 100:.0f} basis points on {_plab(moves[-1][0])}. ' if moves else
                     'It has not changed in the past year. ')
        rr = (f'With {infl_lab} at {iv:.1f}%, the real policy rate is about {_sg(real_rate)}%, '
              + ('well above zero.' if real_rate > 1.5 else 'above zero.' if real_rate > 0.25 else 'close to zero.' if real_rate >= -0.25 else 'below zero, so borrowing is cheap after inflation.')
              + " Whether that is tight depends on the economy's neutral rate, which nobody observes directly.") if real_rate is not None else ''
        lead = (f'China\'s one-year loan prime rate, the benchmark for bank lending, is {m["pol"]:.2f}%. {last_move}' if code == "CHN" else f'The {m["cb"]} sets a policy rate of {m["pol"]:.2f}%. {last_move}{rr}')
    elif m.get("pol_stale"):
        lead = m["notes"][0] if m["notes"] else ''
    rs = []
    if pol_d: rs.append(("Policy rate", "var(--red)", _yrs(sorted(pol_d.items()), "2019"), True))
    elif m.get("pol_series"): rs.append(("Policy rate", "var(--red)", _yrs(m["pol_series"], "2019"), True))
    if m.get("pol_series") and pol_d:
        rs[0] = ("Policy rate", "var(--red)", _yrs([x for x in m["pol_series"] if x[0] < min(pol_d)[:7]] + sorted(pol_d.items()), "2019"), True)
    if y10: rs.append(("10-year yield", "var(--ink)", _yrs(sorted(y10.items()), "2019"), False))
    if r3m: rs.append(("3-month rate", "var(--g2)", _yrs(sorted(r3m.items()), "2019"), False))
    mk_chart = chart(rs, lambda t: f'{t:g}%', "Interest rates, %") if rs else ''

    # activity
    def arow(lab, ix, yy):
        if ix:   # some indexes are not continuous series; skip any that jump more than 8% in a month
            ks = sorted(ix)[-7:]
            if any(abs(ix[b] / ix[a] - 1) > 0.08 for a, b in zip(ks, ks[1:]) if _mshift(a, 1) == b): ix = None
        if ix:
            p, v = _last(ix); a1, a12 = ix.get(_mshift(p, -1)), ix.get(_mshift(p, -12))
            return [lab + per(p), f'{v:.1f}', sp((v / a1 - 1) * 100 if a1 else None), sp((v / a12 - 1) * 100 if a12 else None)]
        if yy:
            p, v = _last(yy); return [lab + per(p), '–', '–', sp(v)]
        return None
    def yrow(lab, yy):
        if not yy: return None
        p, v = _last(yy); return [lab + per(p), '–', '–', sp(v)]
    def crow(lab, s):
        if not s: return None
        p, v = _last(s); a1, a12 = _ago(s, p, 1 if 'Q' not in p else 3), _ago(s, p, 12)
        pt = lambda a: '–' if a is None else f'{_sg(v - a)} pt'
        return [lab + per(p), f'{v:.1f}', pt(a1), pt(a12)]
    act_rows = ['Output', arow("Industrial value added" if code == "CHN" else "Industrial production (index)", ip_ix, ip_yy), yrow("Car registrations", cars), yrow("Building permits for homes", permits),
                'Spending', arow("Retail sales, value (not adjusted for prices)" if code == "CHN" else "Retail sales volume (index)", ret_ix, ret_yy),
                'Cycle and mood (100 = long-run average)', crow("OECD leading indicator", cli), crow("Business confidence", bconf), crow("Consumer confidence", cconf)]
    act_tbl = tbl(["Measure", "Latest", "1 month", "12 months"], act_rows,
                  "Changes are percent, except the survey indexes, which are in points. OECD key economic indicators and composite leading indicators, seasonally adjusted. Where only the change on a year earlier is published, that is all that is shown.")
    def brow(lab, s, unit=''):
        if not s: return None
        p, v = _last(s); a1, a12 = _ago(s, p, 1 if 'Q' not in p else 3), _ago(s, p, 12)
        if unit and v < 40: unit, lab = '', lab.replace(', %', ', net balance')   # some countries publish a balance, not a rate
        f = lambda x: '–' if x is None else (_n(x, 1) + unit if unit else _sg(x, 0))
        return [lab + per(p), f(v), f(a1), f(a12)]
    bts_tbl = tbl(["Manufacturing survey (net balance of firms)", "Latest", "Period before", "Year before"],
                  [brow("Order books", bts["bts_ob"]), brow("Export orders", bts["bts_xr"]), brow("Production trend", bts["bts_pr"]),
                   brow("Hiring plans", bts["bts_em"]), brow("Selling-price plans", bts["bts_sp"]), brow("Capacity utilization, %", bts["bts_curt"], '%')],
                  "OECD business tendency surveys, manufacturing. A balance is the share of firms answering up (or above normal) less the share answering down; positive is good news, except for prices.")

    # credit and housing (BIS)
    cr_tbl = tbl(["BIS measure", "Latest", "A quarter earlier", "A year earlier"],
                 [lvl("Private credit, % of GDP", credit, lambda v: _n(v), (3, 12)), lvl("Debt service ratio, % of income", dsr, lambda v: _n(v), (3, 12)),
                  lvl("Real house prices, on a year earlier", house, lambda v: sp(v), (3, 12))],
                 "Bank for International Settlements: credit to households and firms from all lenders, the share of income they spend on interest and principal, and house prices after inflation.")

    # current account
    ca_tbl = tbl(["% of GDP", "Latest", "A year before"], ca_rows, ca_note) if ca_rows else ''
    ca_chart = chart([("Current account, % of GDP", "var(--red)", _yrs(sorted(cagdp.items()), "2017"), False)], lambda t: f'{t:g}%', "Current account balance, % of GDP", zero=0) if cagdp else ''

    # ---------- short version ----------
    bits = []
    if m.get("gdp_ann") is not None:
        g = m["gdp_ann"]; gw = 'shrank' if g <= -1 else 'stalled' if g < 1 else 'grew'
        bits.append(f'{"The economy" if gw != "stalled" else "Growth"} {gw} last quarter ({_sg(g)}% annualized' + (f', {_sg(m["gdp_yy"])}% over the year)' if m.get("gdp_yy") is not None else ')'))
    if iv is not None:
        if tgt:
            bits.append(f'{infl_lab} is ' + ('near' if abs(iv - tgt[0]) <= 0.5 else 'above' if iv > tgt[0] else 'below') + f' the {tgt[0]:g}% target ({iv:.1f}%)')
        else:
            bits.append(f'{infl_lab} is {iv:.1f}%')
    if realw:
        rv = _last(realw)[1]; bits.append(f'pay is {"beating" if rv > 0 else "trailing"} prices (real wages {_sg(rv)}%)')
    if real_rate is not None:
        bits.append(('interest rates are below inflation' if real_rate < -0.25 else 'interest rates are about level with inflation' if real_rate <= 0.25 else 'interest rates are above inflation')
                    + f' (real policy rate {_sg(real_rate)}%)')
    short_v = ''
    if bits:
        short_v = (', '.join(bits[:-1]) + (', and ' if len(bits) > 1 else '') + bits[-1] + '.') if len(bits) > 1 else bits[0] + '.'
        short_v = short_v[0].upper() + short_v[1:]

    # ---------- page ----------
    notes = "".join(f'<p class="cnote">{esc(x)}</p>' for x in m["notes"] if not (m.get("pol_stale") and x == lead))
    if tgt and tgt[3]: notes += f'<p class="cnote">{esc(tgt[3])}</p>'
    more = ""
    if code == "JPN": more = '<p class="cnote">Japan has an even fuller page built from Japanese sources: <a href="/japan/">Japan in depth →</a> (wages by type, the Tankan, Cabinet Office GDP, daily JGB yields and the release calendar).</p>'
    if code == "USA": more = '<p class="cnote">For far more on the U.S., see Jason\'s <a href="https://econvitals.org/">Econvitals →</a>, the original this page follows, and this site\'s <a href="/productivity/">AI productivity tracker</a>.</p>'
    # ---- figures from the national statistics office (Brazil, China, India) ----
    NX = [r for r in ((G.get("national") or {}).get("extra") or {}).get(code, []) if r.get("data")]
    natsrc = NAT_SRC.get(code)
    def xrow(r):
        d = {k: v for k, v in r["data"].items() if v is not None}
        if not d: return None
        p = max(d)
        if r["kind"] != "focus" and _months_old(p, today) > 12: return None
        q_ = 'Q' in p
        b1 = _ago(d, p, 3 if q_ else 1); b12 = _ago(d, p, 12)
        if r["kind"] == "ix":
            v = d[p]; return [esc(r["label"]) + per(p), _n(v, 1), sp((v / b1 - 1) * 100 if b1 else None), sp((v / b12 - 1) * 100 if b12 else None)]
        f = (lambda x: '–' if x is None else _n(x, 1) + r.get("unit", "%")) if r["kind"] == "lvl" else (lambda x: sp(x))
        return [esc(r["label"]) + per(p), f(d[p]), f(b1), f(b12)]
    def xtbl(secname, cols=("From the national statistics", "Latest", "Period before", "Year before"), note=''):
        rows = [xrow(r) for r in NX if r["sec"] == secname]
        rows = [r for r in rows if r]
        if not rows: return ''
        return tbl(list(cols), rows, note or f'Source: {esc(natsrc)}.')
    for r in NX:
        if r["sec"] != "pipeline": continue
        if r["kind"] == "focus":
            yrs_ = sorted(k for k in r["data"] if k >= str(today.year))[:2]
            for y_ in yrs_: pipe.append([f'Economists expect inflation in {y_} (BCB Focus survey, median) <span class="per">· {esc(_plab(r.get("asof", "")))}</span>', pct(r["data"][y_])])
        else:
            xr = xrow(r)
            if xr: pipe.append(xr[:2])
    if any(r["sec"] == "pipeline" for r in NX):
        pipe_tbl = tbl(["Pipeline", "Latest"], pipe, f"OECD and {esc(natsrc)}. The GDP deflator covers everything produced at home, not just what consumers buy.") if pipe else ''
    if code == "IND" and any(r["sec"] == "gdp" for r in NX): gdp_tbl = ''   # India's own accounts replace the OECD's estimates
    gdp_tbl += xtbl("gdp", ("Real growth on a year earlier, national accounts", "Latest", "Quarter before", "Year before"),
                    f"India's own quarterly accounts ({esc(natsrc)}), 2022-23 base. Quarters are calendar quarters (India's fiscal year starts in April). Not seasonally adjusted, so compare with a year earlier." if code == "IND" else '')
    lab_tbl += xtbl("labor"); inf_tbl += xtbl("inflation")
    act_tbl += xtbl("activity", ("From the national statistics", "Latest", "Month before", "Year before"),
                    f"Source: {esc(natsrc)}. Year-to-date figures compare the months so far this year with the same months last year." if code == "CHN" else '')
    ca_tbl += xtbl("external")
    sec = lambda i, t, inner: f'<section class="js" id="{i}"><h2>{esc(t)} <a class="pil" href="#{i}" aria-label="Link to this section">¶</a></h2>{inner}</section>' if inner.strip() else ''
    two = lambda a, b: (f'<div class="two">{a}<div>{b}</div></div>' if a and b else (a or b))
    blocks = [("gdp", "GDP", two(gdp_chart, gdp_tbl)), ("labor", "Labor market", lab_tbl), ("wages", "Wages" if code != "CHN" else "Incomes", two(wage_chart, wage_tbl) + xtbl("wages", ("Household income, year to date on a year earlier", "Latest", "Quarter before", "Year before"),
                                                f"Source: {esc(natsrc)}. Per person disposable income, cumulative from January." if code == "CHN" else '')),
              ("inflation", "Inflation", two(inf_chart, inf_tbl + pipe_tbl)),
              ("markets", "Central bank and markets", (f'<p class="lead">{esc(lead)}</p>' if lead else '') + two(mk_chart, mk_tbl) if (mk_tbl or mk_chart) else ''),
              ("activity", "Activity and business mood", act_tbl + bts_tbl), ("credit", "Credit and housing", cr_tbl),
              ("external", "Current account", two(ca_chart, ca_tbl))]
    nav = ' · '.join(f'<a href="#{i}">{t}</a>' for i, t, inner in blocks if inner.strip())
    body = PICK_CSS + f"""<main class="wrap jp g20c">
<header class="jh"><span class="k">The Big Economies · <a href="/g20/" style="color:inherit">overview</a></span><h1>{FLAGS.get(code, "")} {esc(name)}</h1>
<p class="lede">A running read on the health of {esc(name if not eu else "the European Union")}'s economy, on one page, refreshed every day from the official sources.</p>
{f'<p class="short"><b>The short version.</b> {esc(short_v)}</p>' if short_v else ''}
<p class="asof">Data fetched {esc(_plab(G['asOf']))} · <span class="jnav">{nav}</span></p></header>
{picker(order, G, code)}
<section class="js" id="key"><h2>Key indicators <a class="pil" href="#key">¶</a></h2><div class="jgrid">{tile_html}</div>{notes}{more}</section>
{sec("four", f"{name}'s economy in four questions" if not eu else "The EU economy in four questions", f'<div class="qs">{q_html}</div>') if q_html else ''}
{''.join(sec(i, t, inner) for i, t, inner in blocks)}
<div class="credit"><b>Credit where it's due.</b> This page follows Jason's <a href="https://econvitals.org/">Econvitals</a>, the U.S. original: the key indicators, the four questions and the section tables are his structure. Built by Tyler Horn with Claude.<br>
<span class="src">Every number comes straight from the official files, fetched every morning; nothing is typed by hand, and readings more than a year old are left out. Sources: OECD (national accounts, prices, labour, key economic and leading indicators, business surveys, financial markets, balance of payments), Eurostat (EU consumer prices), {esc(natsrc) + ", " if natsrc else ""}and the Bank for International Settlements (policy rates, exchange rates, credit, debt service, property prices).</span></div>
</main>"""
    return (f"/g20/{code.lower()}/", f"{name} · The Big Economies · Tyler Horn",
            f"{name}'s economy on one page: growth, jobs, wages, inflation, the central bank and markets, activity, credit and the current account, refreshed daily from official sources.", body)
