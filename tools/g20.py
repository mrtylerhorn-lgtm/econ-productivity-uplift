"""The G20 Ledger: an overview table for every G20 member plus the EU, and one page per country,
in the Econvitals style. Built from data/g20.json (tools/g20_fetch.py). Nothing typed by hand.

render(G, chart, spark) -> list of (path, title, description, body_html)
"""
from datetime import date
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
        m["real"] = m["pol"] - m["cpi"]
    if code == "RUS": m["notes"].append("The OECD stopped publishing Russia's GDP, inflation and market data in 2022, so this page shows what is still published: the Bank of Russia's rate and the rouble.")
    if code == "ARG" and m.get("pol_stale"): m["notes"].append("Argentina's central bank has set no policy rate since July 2025, so the last one is shown for reference.")
    if code == "EU": m["notes"].append("Policy rate: the European Central Bank (euro area). 10-year yield and share prices: the euro area.")
    if code in ("FRA", "DEU", "ITA"): m["notes"].append("Policy rate: the European Central Bank, which sets rates for the whole euro area.")
    if code == "USA": m["notes"].append("Policy rate: the midpoint of the Federal Reserve's target range, as the BIS reports it.")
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
        tone = ("well above inflation, so money is expensive in real terms" if r > 2 else "above inflation, so policy is leaning tight" if r > 0.5 else
                "close to inflation, so policy is roughly neutral in real terms" if r >= -0.5 else "below inflation, so money is still cheap after inflation")
        s += f" The {m['cb']}'s rate of {m['pol']:.2f}% is {tone} (real rate {_sg(r)}%)."
    elif m.get("pol") is not None and not m.get("pol_stale"):
        s += f" The {m['cb']}'s policy rate is {m['pol']:.2f}%."
    return s[0].upper() + s[1:] if s else ""

PICK_CSS = """<style>
.gp{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 6px}
.gp a{display:inline-flex;gap:6px;align-items:center;padding:5px 10px;border:1px solid var(--line);border-radius:999px;font-size:15px;text-decoration:none;color:var(--ink);background:var(--bg);white-space:nowrap}
.gp a:hover{border-color:var(--red);color:var(--ink)}
.gp a[aria-current]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.gp a.all{font-variant-caps:all-small-caps;letter-spacing:.06em}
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

def picker(codes, G, current=None):
    items = [f'<a class="all" href="/g20/"{" aria-current=page" if current is None else ""}>All G20</a>']
    for c in codes:
        items.append(f'<a href="/g20/{c.lower()}/"{" aria-current=page" if c == current else ""}>{FLAGS.get(c, "")} {esc(G["countries"][c][0])}</a>')
    return '<nav class="gp" aria-label="Choose a country">' + "".join(items) + '</nav>'

def render(G, chart, spark, today=None):
    today = today or date.today()
    order = sorted([c for c in G["countries"] if c != "EU"], key=lambda c: G["countries"][c][0]) + ["EU"]
    M = {c: metrics(G, c, today) for c in order}
    pages = []

    # ---------- overview table ----------
    cols = [("Economy", None), ("GDP, last qtr (ann.)", "gdp_ann"), ("GDP, past year", "gdp_yy"), ("Inflation, 12-mo", "cpi"),
            ("Unemployment", "unemp"), ("Policy rate", "pol"), ("Real policy rate", "real"), ("10-year yield", "y10"),
            ("Currency vs $, YTD", "fx_ytd"), ("Stocks, 12-mo", "stk_12")]
    stale_of = {"gdp_ann": "gdp_stale", "gdp_yy": "gdp_stale", "cpi": "cpi_stale", "unemp": "unemp_stale", "pol": "pol_stale",
                "y10": "y10_stale", "stk_12": "stk_stale"}
    fmt = {"gdp_ann": lambda v: _sg(v), "gdp_yy": lambda v: _sg(v), "cpi": lambda v: _n(v), "unemp": lambda v: _n(v), "pol": lambda v: _n(v, 2),
           "real": lambda v: _sg(v), "y10": lambda v: _n(v, 2), "fx_ytd": lambda v: _sg(v), "stk_12": lambda v: _sg(v)}
    head = "".join(f'<th scope="col" data-k="{i}">{esc(t)}</th>' for i, (t, _) in enumerate(cols))
    rows = ""
    for c in order:
        m = M[c]; tds = f'<td><a href="/g20/{c.lower()}/">{FLAGS.get(c, "")} {esc(m["name"])}</a></td>'
        for _, k in cols[1:]:
            v = m.get(k)
            if k == "fx_ytd" and c == "USA": tds += '<td data-v="">$</td>'; continue
            st = m.get(stale_of.get(k, ""), False)
            if v is None: tds += '<td data-v="">–</td>'
            else: tds += f'<td data-v="{v:.4f}"{" class=st" if st else ""}>{fmt[k](v)}{"*" if st else ""}</td>'
        rows += f'<tr{" class=agg" if c == "EU" else ""}>{tds}</tr>'
    sort_js = """<script>{const t=document.querySelector('.gt');t.querySelectorAll('th').forEach((th,i)=>th.addEventListener('click',()=>{
const b=t.tBodies[0],rs=[...b.rows].filter(r=>!r.classList.contains('agg')),agg=[...b.rows].filter(r=>r.classList.contains('agg'));
const asc=th.getAttribute('aria-sort')==='descending';t.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));th.setAttribute('aria-sort',asc?'ascending':'descending');
const val=r=>{if(i===0)return r.cells[0].textContent;const v=r.cells[i].dataset.v;return v===''?null:+v};
rs.sort((x,y)=>{const a=val(x),c=val(y);if(i===0)return asc?c.localeCompare(a):a.localeCompare(c);if(a===null)return 1;if(c===null)return -1;return asc?a-c:c-a});
rs.concat(agg).forEach(r=>b.appendChild(r));}));}</script>"""
    latest = max((M[c]["gdp_p"] for c in order if M[c].get("gdp_p")), default="")
    body = PICK_CSS + f"""<main class="wrap g20">
<header class="jh"><span class="k">Data · G20 · 世界経済</span><h1>The G20 Ledger</h1>
<p class="lede">The numbers that matter for every G20 economy, side by side: growth, inflation, jobs, interest rates, currencies and stocks. Refreshed every day from the OECD and the Bank for International Settlements. Pick an economy for its own page.</p>
<p class="asof">Data fetched {esc(_plab(G['asOf']))}</p></header>
{picker(order, G)}
<section class="js" id="table"><h2>The G20 at a glance <a class="pil" href="#table">¶</a></h2>
<div class="tw"><table class="gt"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>
<p class="gnote">Click a column to sort. GDP: OECD quarterly national accounts, latest quarter {esc(_plab(latest)) if latest else ''} at an annual rate, and the change on a year earlier. Inflation: consumer prices on a year earlier (the harmonised index for EU members and the UK). Unemployment: OECD harmonised rates, published for OECD members only. Policy rates: BIS, latest. Real policy rate: policy rate less inflation. 10-year yields and share prices: OECD, monthly averages. Currencies: BIS, daily; plus means stronger against the dollar. * marks a reading more than a few months old; – means the series isn't published. For France, Germany, Italy and the EU the policy rate is the ECB's.</p></section>
<div class="credit"><b>Credit where it's due.</b> Built in the spirit of Jason's <a href="https://econvitals.org/">Econvitals</a>, whose International table is the model for this page. Built by Tyler Horn with Claude.</div>
</main>{sort_js}"""
    pages.append(("/g20/", "The G20 Ledger · Tyler Horn",
                  "Growth, inflation, jobs, interest rates, currencies and stocks for every G20 economy, side by side, refreshed daily from the OECD and the BIS.", body))

    # ---------- one page per economy: Econvitals' structure ----------
    for c in order:
        pages.append(country_page(G, M[c], order, chart, spark, today))
    return pages

# ======================= country pages =======================
ISO2 = {"FRA": "FR", "DEU": "DE", "ITA": "IT", "EU": "XM"}

def _ser(S, key, area, today, max_age=12):
    s = (S.get(key) or {}).get(area)
    if not s: return None
    s = {k: v for k, v in s.items() if v == v}
    if not s: return None
    p = max(s)
    if _months_old(p, today) > max_age: return None
    return s

def _row_cols(s, months_back):
    """latest, and the values `months_back` before it, from a monthly or quarterly series"""
    p = max(s); vals = [s[p]] + [_ago(s, p, k) for k in months_back]
    return p, vals

def country_page(G, m, order, chart, spark, today):
    S = G["series"]; code = m["code"]; name, oa, ca, ya, ba, cur, pa = G["countries"][code]
    b2 = ISO2.get(code, ba); bop_a = "EU27_2020" if code == "EU" else oa; kei_a = "EU" if code == "EU" else oa
    GDP = S.get("gdp", {})
    get = lambda key, area, age=12: _ser(S, key, area, today, age)
    gget = lambda key: _ser(GDP, key, oa, today, 12)
    core = get("core", ca); food = get("food", ca); serv = get("serv", ca); energy = get("energy", ca)
    ip = get("ip_yy", kei_a); retail = get("retail_yy", kei_a); earn = get("earn_yy", kei_a)
    cli = get("cli", oa, 6); bconf = get("bconf", kei_a if code != "EU" else "EA20", 6); cconf = get("cconf", kei_a if code != "EU" else "EA20", 6)
    exp_ = get("exports", kei_a); imp_ = get("imports", kei_a)
    cagdp = get("ca_gdp", bop_a, 15); goods = get("goods_bal", bop_a, 15)
    reer = get("reer", b2); house = get("house_real_yy", b2, 15); credit = get("credit_gdp", b2, 15); dsr = get("dsr", b2, 15)
    r3m = get("r3m", ya, 6); y10 = get("y10", ya, 6)
    pct = lambda v, d=1: '–' if v is None else f'{v:.{d}f}%'
    sp = lambda v, d=1: '–' if v is None else f'{_sg(v, d)}%'
    per = lambda p: f'<span class="per">· {_plab(p)}</span>'

    def tk(lab, val, unit, period, note, sl):
        return (f'<div class="jt"><span class="l">{esc(lab)}</span><span class="n">{esc(val)}{f"<small>{esc(unit)}</small>" if unit else ""}</span>'
                f'{sl}<span class="p">{esc(period)}</span>{f"<span class=c>{esc(note)}</span>" if note else ""}</div>')
    tail = lambda s, n: [v for _, v in sorted(s.items())][-n:]
    T = []
    if m.get("gdp_ann") is not None:
        T.append(tk("Real GDP", f'{_sg(m["gdp_ann"])}%', "q/q ann.", _plab(m["gdp_p"]), f'{_sg(m.get("gdp_yy"))}% on a year earlier' if m.get("gdp_yy") is not None else "", spark([v for _, v in m["gdp_series"][-12:]], 0)))
    if m.get("cpi") is not None:
        T.append(tk("Inflation", f'{m["cpi"]:.1f}%', "y/y", _plab(m["cpi_p"]), f'{m["cpi_yago"]:.1f}% a year earlier' if m.get("cpi_yago") is not None else "", spark([v for _, v in m["cpi_series"][-24:]], 2)))
    if core:
        p, v = _last(core); T.append(tk("Core inflation", f'{v:.1f}%', "y/y", _plab(p), "less food and energy", spark(tail(core, 24), 2)))
    if m.get("unemp") is not None:
        T.append(tk("Unemployment", f'{m["unemp"]:.1f}%', "", _plab(m["unemp_p"]), f'{m["unemp_yago"]:.1f}% a year earlier' if m.get("unemp_yago") is not None else "", spark([v for _, v in m["unemp_series"][-24:]])))
    if m.get("pol") is not None:
        ch = (m["pol"] - m["pol_yago"]) * 100 if m.get("pol_yago") is not None else None
        T.append(tk("Policy rate", f'{m["pol"]:.2f}%', "", _plab(m["pol_p"]) + (" · last set" if m.get("pol_stale") else ""),
                    m["cb"] if m.get("pol_stale") or ch is None else f'{_sg(ch, 0)} bp on a year earlier', spark([v for _, v in m.get("pol_series", [])[-24:]])))
    if m.get("y10") is not None:
        T.append(tk("10-year yield", f'{m["y10"]:.2f}%', "", _plab(m["y10_p"]) + " avg", f'{_sg(m["y10_ytd"], 0)} bp this year' if m.get("y10_ytd") is not None else "", spark([v for _, v in m["y10_series"][-24:]])))
    curve = None
    if y10 and r3m:
        common = sorted(set(y10) & set(r3m))
        if common:
            curve = {k: (y10[k] - r3m[k]) * 100 for k in common}
            p, v = _last(curve); T.append(tk("10y – 3m spread", f'{v:+.0f} bp', "", _plab(p), "negative = inverted curve", spark(tail(curve, 24), 0)))
    if m.get("fx") is not None:
        T.append(tk(f'{m["cur"]} per dollar', f'{m["fx"]:,.{4 if m["fx"] < 2 else 2 if m["fx"] < 200 else 0}f}', "", _plab(m["fx_p"]),
                    f'{m["cur"]} {_sg(m["fx_ytd"])}% vs $ this year' if m.get("fx_ytd") is not None else "", spark([v for _, v in m["fx_series"][::5]])))
    if m.get("stk_12") is not None:
        T.append(tk("Share prices", f'{_sg(m["stk_12"])}%', "12 mo", _plab(m["stk_p"]) + " avg", "", spark([v for _, v in m["stk_series"][-24:]])))
    if cagdp:
        p, v = _last(cagdp); ya_ = _ago(cagdp, p, 12)
        T.append(tk("Current account", f'{_sg(v)}%', "of GDP", _plab(p), f'{_sg(ya_)}% a year earlier' if ya_ is not None else "", spark(tail(cagdp, 12), 0)))
    if cli:
        p, v = _last(cli); a3 = _ago(cli, p, 3)
        T.append(tk("Leading indicator", f'{v:.1f}', "", _plab(p), ("rising" if a3 is not None and v > a3 else "falling" if a3 is not None and v < a3 else "flat") + " · 100 = trend", spark(tail(cli, 24), 100)))
    if ip and len(T) < 12:
        p, v = _last(ip); T.append(tk("Industrial production", f'{_sg(v)}%', "y/y", _plab(p), "", spark(tail(ip, 24), 0)))

    # ---- four questions ----
    def q(title, rows, txt, href, link):
        rows = [(a, b) for a, b in rows if b not in (None, '–')]
        if len(rows) < 2: return ''
        return (f'<div class="q"><h3>{esc(title)}</h3><dl>' + ''.join(f'<dt>{esc(a)}</dt><dd>{esc(b)}</dd>' for a, b in rows) +
                f'</dl><p>{esc(txt)}</p><a href="{href}">{esc(link)} →</a></div>')
    cpi_s = dict(m.get("cpi_series", []))
    cpi6 = _ago(cpi_s, m["cpi_p"], 6) if m.get("cpi_p") else None
    trade12 = None
    if exp_ and imp_:
        ks = sorted(set(exp_) & set(imp_))[-12:]
        if len(ks) == 12: trade12 = sum(exp_[k] - imp_[k] for k in ks)
    reer_y = None
    if reer:
        p, v = _last(reer); a = _ago(reer, p, 12); reer_y = (v / a - 1) * 100 if a else None
    cli_dir = None
    if cli:
        p, v = _last(cli); a3 = _ago(cli, p, 3)
        cli_dir = f'{v:.1f}, ' + ("rising" if a3 is not None and v > a3 else "falling" if a3 is not None and v < a3 else "flat")
    Q = [
        q("Is inflation cooling?", [("Inflation, past 12 months", pct(m.get("cpi"))), ("Six months earlier", pct(cpi6)),
                                    ("Core, less food and energy", pct(_last(core)[1]) if core else None)],
          "Headline inflation includes food and energy, which swing. Core leaves them out and shows the trend. Now against six months ago shows the direction.", "#prices", "Prices"),
        q("Is the economy growing or slowing?", [("GDP, last quarter (ann.)", sp(m.get("gdp_ann"))), ("Past four quarters", sp(m.get("gdp_yy"))),
                                                ("OECD leading indicator", cli_dir)],
          "One quarter is noisy and often revised. The OECD's leading indicator is built to turn six to nine months before the economy does; above 100 means growth above trend.", "#gdp", "GDP"),
        q("Is money tight or loose?", [("Policy rate", pct(m.get("pol"), 2) if not m.get("pol_stale") else None), ("Less inflation (real rate)", sp(m.get("real"))),
                                       ("10-year less 3-month", f'{_last(curve)[1]:+.0f} bp' if curve else None)],
          "A policy rate above inflation squeezes borrowing; below it, money is cheap after inflation. A negative 10-year less 3-month spread, an inverted curve, has often come before slowdowns.", "#markets", "Money and markets"),
        q("How does it stand with the world?", [("Current account, % of GDP", sp(_last(cagdp)[1]) if cagdp else None),
                                                ("Goods trade, past 12 months", f'{"+" if trade12 >= 0 else "−"}${abs(trade12):,.0f} bn' if trade12 is not None else None),
                                                ("Real exchange rate, on a year earlier", sp(reer_y))],
          "A current account surplus means the country sells the world more than it buys and lends the difference abroad; a deficit means it borrows. One country's surplus is another's deficit.", "#world", "The rest of the world"),
    ]
    q_html = "".join(x for x in Q if x)

    def tbl(cols, rows, note=''):
        rows = [r for r in rows if r and any(v not in ('–', None, '') for v in r[1:])]
        if not rows: return ''
        h = '<tr>' + ''.join(f'<th>{esc(x)}</th>' for x in cols) + '</tr>'
        for r in rows: h += '<tr>' + ''.join(f'<td>{v}</td>' if i == 0 else f'<td>{esc(v)}</td>' for i, v in enumerate(r)) + '</tr>'
        return f'<div class="tw"><table class="vt">{h}</table></div>' + (f'<p class="tn">{note}</p>' if note else '')
    def lvl_row(lab, s, fmt, months=(6, 12)):
        if not s: return None
        p, vals = _row_cols(s, months); return [lab + ' ' + per(p)] + [fmt(v) for v in vals]
    def yrs(series, y0):
        return [(int(p[:4]) + ((int(p[-1]) - 1) / 4 if 'Q' in p else (int(p[5:7]) - 1) / 12 if len(p) == 7 else 0), v) for p, v in series if p[:4] >= y0]

    # GDP
    comp = [("<b>Real GDP</b>", "qq", "yy"), ("Household spending", "hh_qq", "hh_yy"), ("Government spending", "gov_qq", "gov_yy"),
            ("Investment", "inv_qq", "inv_yy"), ("Exports", "exp_qq", "exp_yy"), ("Imports", "imp_qq", "imp_yy")]
    grows = []
    for lab, kq, ky in comp:
        sq, sy = gget(kq), gget(ky)
        if not sq: continue
        p, v = _last(sq); grows.append([lab + ' ' + per(p), sp(((1 + v / 100) ** 4 - 1) * 100), sp(sy.get(p) if sy else None)])
    gdp_tbl = tbl(["Real growth, %", "Last quarter (ann.)", "Past year"], grows, "OECD quarterly national accounts, seasonally adjusted. Components are growth rates, not contributions.")
    gdp_chart = chart([("Real GDP, on a year earlier", "var(--red)", yrs(m["gdp_yy_series"], "2019"), False)], lambda v: f'{v:g}%', "Real GDP, % on a year earlier", zero=0) if m.get("gdp_yy_series") else ''
    # prices
    prow = [lvl_row("<b>All items</b>", dict(m["cpi_series"]) if m.get("cpi_series") else None, lambda v: pct(v)),
            lvl_row("Core (less food and energy)", core, lambda v: pct(v)), lvl_row("Food", food, lambda v: pct(v)),
            lvl_row("Energy", energy, lambda v: pct(v)), lvl_row("Services", serv, lambda v: pct(v))]
    p_tbl = tbl(["Consumer prices, % on a year earlier", "Latest", "6 months earlier", "A year earlier"], prow,
                f"OECD consumer price statistics ({esc(m.get('cpi_method', 'consumer price index'))}). Where a component is missing, the country doesn't report it to the OECD on this basis.")
    pl = []
    if m.get("cpi_series"): pl.append(("All items", "var(--red)", yrs(m["cpi_series"], "2019"), False))
    if core: pl.append(("Core", "var(--ink)", yrs(sorted(core.items()), "2019"), False))
    p_chart = chart(pl, lambda v: f'{v:g}%', "Inflation, % on a year earlier", zero=0) if pl else ''
    # jobs and activity
    arow = [lvl_row("Unemployment rate", dict(m["unemp_series"]) if m.get("unemp_series") else None, lambda v: pct(v)),
            lvl_row("Hourly earnings, on a year earlier", earn, lambda v: sp(v)),
            lvl_row("Industrial production, on a year earlier", ip, lambda v: sp(v)),
            lvl_row("Retail sales volume, on a year earlier", retail, lambda v: sp(v)),
            lvl_row("Business confidence (100 = average)", bconf, lambda v: _n(v)),
            lvl_row("Consumer confidence (100 = average)", cconf, lambda v: _n(v)),
            lvl_row("OECD leading indicator (100 = trend)", cli, lambda v: _n(v))]
    a_tbl = tbl(["Measure", "Latest", "6 months earlier", "A year earlier"], arow,
                "OECD key economic indicators and composite leading indicators. Confidence and the leading indicator are scaled so 100 is the long-run average or trend.")
    # money and markets
    def mk(lab, s, fmt):
        if not s: return None
        p, vals = _row_cols(s, (3, 12)); return [lab + ' ' + per(p)] + [fmt(v) for v in vals]
    pol_s = dict(m["pol_series"]) if m.get("pol_series") and not m.get("pol_stale") else None
    stk_s = None
    if m.get("stk_series"):
        st = dict(m["stk_series"]); stk_s = {k: (v / _ago(st, k, 12) - 1) * 100 for k, v in st.items() if _ago(st, k, 12)}
    fx_m = None
    if m.get("fx_series"):
        fx_m = {}
        for d, v in m["fx_series"]: fx_m[d[:7]] = v
    mrows = [mk("Policy rate", pol_s, lambda v: pct(v, 2)), mk("3-month rate", r3m, lambda v: pct(v, 2)), mk("10-year yield", y10, lambda v: pct(v, 2)),
             mk("10-year less 3-month", curve, lambda v: f'{v:+.0f} bp'), mk("Share prices, 12-month change", stk_s, lambda v: sp(v)),
             mk(f'{m["cur"]} per dollar', fx_m, lambda v: f'{v:,.{4 if v < 2 else 2 if v < 200 else 0}f}') if code != "USA" else None,
             mk("Real effective exchange rate (2020 = 100)", reer, lambda v: _n(v))]
    m_tbl = tbl(["Market", "Latest", "3 months earlier", "A year earlier"], mrows,
                "Policy rates and exchange rates: BIS (monthly figures here; the key indicators above use the latest daily reading). 3-month and 10-year rates and share prices: OECD, monthly averages. Real effective exchange rate: BIS broad index; higher means a stronger currency after inflation.")
    rs = []
    if m.get("pol_series"): rs.append(("Policy rate", "var(--red)", yrs(m["pol_series"], "2019"), True))
    if y10: rs.append(("10-year yield", "var(--ink)", yrs(sorted(y10.items()), "2019"), False))
    if r3m: rs.append(("3-month rate", "var(--g2)", yrs(sorted(r3m.items()), "2019"), False))
    m_chart = chart(rs, lambda v: f'{v:g}%', "Interest rates, %") if rs else ''
    # credit and housing
    crow = [lvl_row("Private credit, % of GDP", credit, lambda v: _n(v), (3, 12)), lvl_row("Debt service ratio, % of income", dsr, lambda v: _n(v), (3, 12)),
            lvl_row("Real house prices, on a year earlier", house, lambda v: sp(v), (3, 12))]
    c_tbl = tbl(["BIS measure", "Latest", "A quarter earlier", "A year earlier"], crow,
                "Bank for International Settlements: credit to households and firms from all lenders, the share of income they spend on interest and principal, and house prices after inflation.")
    # the rest of the world
    wrows = []
    bn = lambda x: f'{"+" if x >= 0 else "−"}${abs(x):,.0f} bn'
    if cagdp:
        p, vals = _row_cols(cagdp, (12,)); wrows.append(["<b>Current account, % of GDP</b> " + per(p)] + [sp(v) for v in vals])
    if goods:
        ks = sorted(goods)
        if len(ks) >= 8: wrows.append(["Goods balance, last 4 quarters " + per(ks[-1]), bn(sum(goods[k] for k in ks[-4:]) / 1000), bn(sum(goods[k] for k in ks[-8:-4]) / 1000)])
    if exp_ and imp_:
        ks = sorted(set(exp_) & set(imp_))
        if len(ks) >= 24:
            for lab, s_ in (("Exports", exp_), ("Imports", imp_)):
                wrows.append([f"{lab}, past 12 months " + per(ks[-1]), f'${sum(s_[k] for k in ks[-12:]):,.0f} bn', f'${sum(s_[k] for k in ks[-24:-12]):,.0f} bn'])
    w_tbl = tbl(["Measure", "Latest", "A year earlier"], wrows,
                "Current account and goods balance: OECD balance of payments. Exports and imports: OECD monthly trade in goods, US dollars.")
    w_chart = chart([("Current account, % of GDP", "var(--red)", yrs(sorted(cagdp.items()), "2017"), False)], lambda v: f'{v:g}%', "Current account balance, % of GDP", zero=0) if cagdp else ''

    more = ""
    if code == "JPN": more = '<p class="cnote">Japan has a fuller page: <a href="/japan/">Japan in depth →</a> (wages, the Tankan, GDP components from the Cabinet Office, BOJ markets and the release calendar).</p>'
    if code == "USA": more = '<p class="cnote">For far more on the U.S., see Jason\'s <a href="https://econvitals.org/">Econvitals →</a>, and this site\'s <a href="/productivity/">AI productivity tracker</a>.</p>'
    notes = "".join(f'<p class="cnote">{esc(x)}</p>' for x in m["notes"])
    sec = lambda i, t, inner: f'<section class="js" id="{i}"><h2>{esc(t)} <a class="pil" href="#{i}">¶</a></h2>{inner}</section>' if inner.strip() else ''
    two = lambda a, b: f'<div class="two">{a}<div>{b}</div></div>' if a else b
    nav = ' · '.join(f'<a href="#{a}">{b}</a>' for a, b, ok in [("gdp", "GDP", grows), ("prices", "Prices", p_tbl), ("activity", "Jobs and activity", a_tbl),
                                                                  ("markets", "Money and markets", m_tbl), ("credit", "Credit and housing", c_tbl), ("world", "The world", w_tbl or w_chart)] if ok)
    sv = short(m)
    body = PICK_CSS + f"""<main class="wrap jp g20c">
<header class="jh"><span class="k">The G20 Ledger · <a href="/g20/" style="color:inherit">all economies</a></span><h1>{FLAGS.get(code, "")} {esc(name)}</h1>
{f'<p class="short"><b>The short version.</b> {esc(sv)}</p>' if sv else ''}
<p class="asof">Data fetched {esc(_plab(G['asOf']))} · <span class="jnav">{nav}</span></p></header>
{picker(order, G, code)}
<section class="js" id="key"><h2>Key indicators <a class="pil" href="#key">¶</a></h2><div class="jgrid">{''.join(T)}</div>{notes}{more}</section>
{sec("four", f"{name} in four questions", f'<div class="qs">{q_html}</div>') if q_html else ''}
{sec("gdp", "GDP", two(gdp_chart, gdp_tbl))}
{sec("prices", "Prices", two(p_chart, p_tbl))}
{sec("activity", "Jobs and activity", a_tbl)}
{sec("markets", "Money and markets", two(m_chart, m_tbl))}
{sec("credit", "Credit and housing", c_tbl)}
{sec("world", "The rest of the world", two(w_chart, w_tbl))}
<p class="gnote">Sources: OECD (national accounts, prices, labour, key economic and leading indicators, financial markets, balance of payments) and the Bank for International Settlements (policy rates, exchange rates, credit, debt service and property prices). Readings more than a year old are left out. Built in the spirit of Jason's <a href="https://econvitals.org/">Econvitals</a>.</p>
</main>"""
    return (f"/g20/{code.lower()}/", f"{name} · The G20 Ledger · Tyler Horn",
            f"{name}'s economy on one page: growth, prices, jobs, money and markets, credit and the rest of the world, refreshed daily from official sources.", body)
