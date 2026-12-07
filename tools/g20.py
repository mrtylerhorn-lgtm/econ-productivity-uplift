"""G20 economic vitals: an overview table for every G20 member plus the EU, and one page per country,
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

def _sg(x, d=1): return '–' if x is None else ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'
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
<header class="jh"><span class="k">Data · G20 · 世界経済</span><h1>G20 economic vitals</h1>
<p class="lede">The numbers that matter for every G20 economy, side by side: growth, inflation, jobs, interest rates, currencies and stocks. Refreshed every day from the OECD and the Bank for International Settlements. Pick an economy for its own page.</p>
<p class="asof">Data fetched {esc(_plab(G['asOf']))}</p></header>
{picker(order, G)}
<section class="js" id="table"><h2>The G20 at a glance <a class="pil" href="#table">¶</a></h2>
<div class="tw"><table class="gt"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>
<p class="gnote">Click a column to sort. GDP: OECD quarterly national accounts, latest quarter {esc(_plab(latest)) if latest else ''} at an annual rate, and the change on a year earlier. Inflation: consumer prices on a year earlier (the harmonised index for EU members and the UK). Unemployment: OECD harmonised rates, published for OECD members only. Policy rates: BIS, latest. Real policy rate: policy rate less inflation. 10-year yields and share prices: OECD, monthly averages. Currencies: BIS, daily; plus means stronger against the dollar. * marks a reading more than a few months old; – means the series isn't published. For France, Germany, Italy and the EU the policy rate is the ECB's.</p></section>
<div class="credit"><b>Credit where it's due.</b> Built in the spirit of Jason's <a href="https://econvitals.org/">Econvitals</a>, whose International table is the model for this page. Built by Tyler Horn with Claude.</div>
</main>{sort_js}"""
    pages.append(("/g20/", "G20 economic vitals · Tyler Horn",
                  "Growth, inflation, jobs, interest rates, currencies and stocks for every G20 economy, side by side, refreshed daily from the OECD and the BIS.", body))

    # ---------- one page per economy ----------
    def tk(lab, val, unit, per, note, sp, href=None):
        return (f'<div class="jt"><span class="l">{esc(lab)}</span><span class="n">{esc(val)}{f"<small>{esc(unit)}</small>" if unit else ""}</span>'
                f'{sp}<span class="p">{esc(per)}</span>{f"<span class=c>{esc(note)}</span>" if note else ""}</div>')
    def yrs(series, y0):
        return [(int(p[:4]) + ((int(p[-1]) - 1) / 4 if 'Q' in p else (int(p[5:7]) - 1) / 12 if len(p) == 7 else 0), v) for p, v in series if p[:4] >= y0]
    for c in order:
        m = M[c]; t = []
        if m.get("gdp_ann") is not None:
            t.append(tk("Real GDP", f'{_sg(m["gdp_ann"])}%', "q/q ann.", _plab(m["gdp_p"]) + (" · latest available" if m.get("gdp_stale") else ""),
                        f'{_sg(m.get("gdp_yy"))}% on a year earlier' if m.get("gdp_yy") is not None else "", spark([v for _, v in m["gdp_series"][-12:]], 0)))
        if m.get("cpi") is not None:
            t.append(tk("Inflation", f'{m["cpi"]:.1f}%', "y/y", _plab(m["cpi_p"]) + (" · latest available" if m.get("cpi_stale") else ""),
                        f'{m["cpi_yago"]:.1f}% a year earlier' if m.get("cpi_yago") is not None else "", spark([v for _, v in m["cpi_series"][-24:]], 2)))
        if m.get("unemp") is not None:
            t.append(tk("Unemployment", f'{m["unemp"]:.1f}%', "", _plab(m["unemp_p"]),
                        f'{m["unemp_yago"]:.1f}% a year earlier' if m.get("unemp_yago") is not None else "", spark([v for _, v in m["unemp_series"][-24:]])))
        if m.get("pol") is not None:
            ch = (m["pol"] - m["pol_yago"]) * 100 if m.get("pol_yago") is not None else None
            t.append(tk("Policy rate", f'{m["pol"]:.2f}%', "", _plab(m["pol_p"]) + (" · last set" if m.get("pol_stale") else ""),
                        (m["cb"] if m.get("pol_stale") or ch is None else f'{_sg(ch, 0)} bp on a year earlier'), spark([v for _, v in m.get("pol_series", [])[-24:]])))
        if m.get("real") is not None:
            t.append(tk("Real policy rate", f'{_sg(m["real"])}%', "", "policy rate less inflation", "", ""))
        if m.get("y10") is not None:
            t.append(tk("10-year yield", f'{m["y10"]:.2f}%', "", _plab(m["y10_p"]) + " avg" + (" · latest available" if m.get("y10_stale") else ""),
                        f'{_sg(m["y10_ytd"], 0)} bp this year' if m.get("y10_ytd") is not None else "", spark([v for _, v in m["y10_series"][-24:]])))
        if m.get("fx") is not None:
            t.append(tk(f'{m["cur"]} per dollar', f'{m["fx"]:,.{4 if m["fx"] < 2 else 2 if m["fx"] < 200 else 0}f}', "", _plab(m["fx_p"]),
                        f'{m["cur"]} {_sg(m["fx_ytd"])}% vs $ this year' if m.get("fx_ytd") is not None else "", spark([v for _, v in m["fx_series"][::5]])))
        if m.get("stk_12") is not None:
            t.append(tk("Share prices", f'{_sg(m["stk_12"])}%', "12 mo", _plab(m["stk_p"]) + " avg", "OECD share price index", spark([v for _, v in m["stk_series"][-24:]])))
        charts = []
        if m.get("cpi_series"):
            charts.append(chart([("Inflation", "var(--red)", yrs(m["cpi_series"], "2019"), False)], lambda v: f'{v:g}%', "Inflation, % on a year earlier", zero=0))
        if m.get("gdp_yy_series") and not m.get("gdp_stale"):
            charts.append(chart([("Real GDP, on a year earlier", "var(--red)", yrs(m["gdp_yy_series"], "2019"), False)], lambda v: f'{v:g}%', "Real GDP, % on a year earlier", zero=0))
        rs = []
        if m.get("pol_series"): rs.append(("Policy rate", "var(--red)", yrs(m["pol_series"], "2019"), True))
        if m.get("y10_series") and not m.get("y10_stale"): rs.append(("10-year yield", "var(--ink)", yrs(m["y10_series"], "2019"), False))
        if rs: charts.append(chart(rs, lambda v: f'{v:g}%', "Interest rates, %"))
        more = ""
        if c == "JPN": more = '<p class="cnote">Japan has a fuller page: <a href="/japan/">Japan\'s economic vitals →</a> (wages, the Tankan, BOJ markets, GDP components and more).</p>'
        if c == "USA": more = '<p class="cnote">For far more on the U.S., see Jason\'s <a href="https://econvitals.org/">Econvitals →</a>, and this site\'s <a href="/productivity/">AI productivity tracker</a>.</p>'
        notes = "".join(f'<p class="cnote">{esc(x)}</p>' for x in m["notes"])
        sv = short(m)
        body = PICK_CSS + f"""<main class="wrap jp g20c">
<header class="jh"><span class="k">G20 vitals · <a href="/g20/" style="color:inherit">all economies</a></span><h1>{FLAGS.get(c, "")} {esc(m['name'])}</h1>
{f'<p class="short"><b>The short version.</b> {esc(sv)}</p>' if sv else ''}
<p class="asof">Data fetched {esc(_plab(G['asOf']))}</p></header>
{picker(order, G, c)}
<section class="js" id="key"><h2>Key indicators <a class="pil" href="#key">¶</a></h2><div class="jgrid">{''.join(t)}</div>{notes}{more}</section>
{f'<section class="js" id="charts"><h2>Charts <a class="pil" href="#charts">¶</a></h2><div class="jcs">{"".join(charts)}</div></section>' if charts else ''}
<p class="gnote">Sources: OECD (GDP, consumer prices{', unemployment' if m.get('unemp') is not None else ''}, 10-year yield, share prices) and the Bank for International Settlements (policy rate, exchange rate). Inflation is the {esc(m.get('cpi_method', 'consumer price index'))}. Built in the spirit of Jason's <a href="https://econvitals.org/">Econvitals</a>.</p>
</main>"""
        pages.append((f"/g20/{c.lower()}/", f"{m['name']} · G20 economic vitals · Tyler Horn",
                      f"{m['name']}'s economy on one page: growth, inflation, jobs, interest rates, the currency and stocks, refreshed daily from official sources.", body))
    return pages
