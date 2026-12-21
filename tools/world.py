"""/g20/inflation/ (ten major economies' inflation, side by side) and /g20/fertility/ (their birth rates).

Inflation reuses the Big Economies data (data/g20.json, merged with Eurostat, BIS and national figures exactly as
the country pages are), Japan's own e-Stat series from the Econvitals Japan data, and Statistics Canada's core
measures from data/world.json. Fertility reads data/world.json (tools/world_fetch.py) plus the latest official
national figures listed in LATEST below.
"""
import json, os
from datetime import date
from html import escape as esc
import g20
from g20 import DEEP, FLAGS, TARGET, _ser, _sa, _ar, _mshift, _plab, _months_old, _sg

TEN = [c for c in DEEP if c != "EU"]
NAMES = {"USA": "United States", "CHN": "China", "DEU": "Germany", "JPN": "Japan", "IND": "India", "GBR": "United Kingdom",
         "FRA": "France", "ITA": "Italy", "CAN": "Canada", "BRA": "Brazil", "EU": "European Union", "WLD": "World"}
# weights for the ten-economy average: nominal GDP in 2026, US$ billions, IMF World Economic Outlook, October 2026
GDP_W = {"USA": 32642, "CHN": 21546, "DEU": 5471, "JPN": 4342, "IND": 4060, "GBR": 4268, "FRA": 3554, "ITA": 2702, "CAN": 2490, "BRA": 2655}
COL = {"USA": "#b8322a", "CHN": "#c98a1b", "DEU": "#3d6b8f", "JPN": "#7a4a8c", "IND": "#2f7d5b", "GBR": "#5a5a5a",
       "FRA": "#3f8fbf", "ITA": "#8f6b3d", "CAN": "#c4556e", "BRA": "#6b8f2f"}
CORE_LAB = {"CHN": "excluding food and energy", "USA": "excluding food and energy", "DEU": "excluding energy, food, alcohol and tobacco (HICP)",
            "FRA": "excluding energy, food, alcohol and tobacco (HICP)", "ITA": "excluding energy, food, alcohol and tobacco (HICP)",
            "GBR": "CPIH excluding energy, food, alcohol and tobacco", "EU": "excluding energy, food, alcohol and tobacco (HICP)",
            "JPN": "excluding fresh food and energy", "CAN": "the average of the Bank of Canada's CPI-trim and CPI-median",
            "BRA": "the central bank's trimmed mean"}


def _x(p):
    return int(p[:4]) + (int(p[5:7]) - 1) / 12


def _estat(d, k):
    s = {}
    try:
        for t, v in json.load(open(os.path.join(d, "estat", k))):
            if v in ("", None) or "Q" in t or t[4:6] in ("CY", "FY"): continue
            s[f"{t[:4]}-{t[4:6]}"] = float(v)
    except Exception:
        return None
    return s or None


def _yy_from_ix(ix):
    return {p: (v / ix[_mshift(p, -12)] - 1) * 100 for p, v in ix.items() if ix.get(_mshift(p, -12))}


def inflation_data(G, jp_dir, W, today):
    S = G["series"]; M = {}
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "vitals_extra.json")) as f:
            direct = json.load(f).get("series", {})
    except FileNotFoundError:
        direct = {}
    for c in DEEP:
        ca = G["countries"][c][2]
        head = _ser(S, "cpi_yy", ca, today, 6) or {}
        ix = _ser(S, "cpi_ix", ca, today, 6)
        if ix:   # the index sometimes runs a month ahead of the published rate
            for p, v in _yy_from_ix(ix).items():
                if p not in head and p > max(head, default=""): head[p] = v
        sa = _sa(ix) if ix else None
        core = _ser(S, "core", ca, today, 6); core_ix = _ser(S, "core_ix", ca, today, 6)
        core_sa = _sa(core_ix) if core_ix else None
        if core_ix and core:
            core = dict(core)
            for p, v in _yy_from_ix(core_ix).items():
                if p > max(core): core[p] = v
        food = _ser(S, "food", ca, today, 6); energy = _ser(S, "energy", ca, today, 6)
        if c == "JPN" and jp_dir:
            jh = _estat(jp_dir, "cpi_yy"); jsa = _estat(jp_dir, "cpi_sa")
            jc = _estat(jp_dir, "cpi_cc_yy"); jcsa = _estat(jp_dir, "cpi_cc_sa")
            if jh and max(jh) >= max(head, default=""): head = {**head, **jh}
            if jsa: sa = jsa
            if jc: core = jc
            if jcsa: core_sa = jcsa
        if c == "CAN":
            cc = (W or {}).get("can_core") or {}
            t, m = cc.get("trim") or {}, cc.get("median") or {}
            both = {p: (t[p] + m[p]) / 2 for p in t if p in m}
            if both and _months_old(max(both), today) <= 6: core = both
        country = direct.get(c,{})
        if c == "USA":
            for key, current in (("cpi", head), ("core", core)):
                updated = country.get(key,{}).get("data",{})
                if updated and max(updated) >= max(current or {},default=""):
                    if key == "cpi": head = updated
                    else: core = updated
        head = dict(sorted(head.items())) if head else None
        if head and _months_old(max(head), today) > 6: head = None
        r = {"code": c, "head": head, "core": core, "food": food, "energy": energy, "tgt": TARGET.get(c)}
        if head:
            p = max(head); r.update(h=head[p], hp=p, h_yago=head.get(_mshift(p, -12)), h_6m=head.get(_mshift(p, -6)))
            r["h3"] = _ar(sa, max(sa), 3) if sa and max(sa) >= _mshift(p, -1) else None
            r["h3p"] = max(sa) if sa else None
        if core:
            p = max(core); r.update(c_=core[p], cp=p, c_6m=core.get(_mshift(p, -6)))
            r["c3"] = _ar(core_sa, max(core_sa), 3) if core_sa and max(core_sa) >= _mshift(p, -1) else None
        if c == "USA":
            for k,out_key,prop in (("cpi3","h3","hp"),("core3","c3","cp")):
                pace = country.get(k,{}).get("data",{})
                if pace and max(pace)==r.get(prop):
                    r[out_key] = pace[max(pace)]
                    if k=="cpi3": r["h3p"]=max(pace)
        if food: r["f"] = food[max(food)]; r["fp"] = max(food)
        if energy: r["e"] = energy[max(energy)]; r["ep"] = max(energy)
        m = g20.metrics(G, c, today)
        r["pol"] = m.get("pol"); r["pol_p"] = m.get("pol_p")
        policy = country.get("policy",{}).get("data",{})
        if policy and max(policy)>=(r["pol_p"] or ""):
            r["pol_p"] = max(policy)
            r["pol"] = policy[max(policy)]
        if r.get("pol") is not None and (r.get("c_") is not None or r.get("h") is not None):
            r["real"] = r["pol"] - (r["c_"] if r.get("c_") is not None else r["h"])
        M[c] = r
    return M


def _above(r):
    """more than half a point above a point target, or above the top of a formal band"""
    t = r["tgt"]
    if not t or r.get("h") is None: return None
    lo, hi = t[1], t[2]
    return r["h"] > (hi if hi - lo > 0.5 else t[0] + 0.5)


def _at(s, p):
    """the reading for month p, or the latest of the two months before it (a country that has not yet reported, or skipped a month)"""
    if not s: return None
    for k in (0, -1, -2):
        v = s.get(_mshift(p, k))
        if v is not None: return v
    return None


def _avg(M, key="head", need=None):
    """GDP-weighted average across the ten, month by month. Every economy with the series must count, so the
    average never moves just because a big economy is missing; one that has not reported counts at its last reading."""
    have = [c for c in TEN if M[c].get(key)]
    ps = sorted({p for c in have for p in M[c][key]})
    out, med = {}, {}
    for p in ps:
        vals = [(v, GDP_W[c]) for c in have for v in [_at(M[c][key], p)] if v is not None]
        if len(vals) < len(have): continue
        if sum(1 for c in have if p in M[c][key]) < (len(have) + 1) // 2 + 1: continue   # most must have actually reported the month
        out[p] = sum(v * w for v, w in vals) / sum(w for _, w in vals)
        vs = sorted(v for v, _ in vals); n = len(vs); med[p] = vs[n // 2] if n % 2 else (vs[n // 2 - 1] + vs[n // 2]) / 2
    return out, med


def _breadth(M):
    ps = sorted({p for c in TEN for p in (M[c].get("head") or {})})
    out = {}
    for p in ps:
        n = tot = 0
        for c in TEN:
            r = M[c]; t = r["tgt"]; h = _at(r.get("head"), p)
            if not t or h is None: continue
            tot += 1; lo, hi = t[1], t[2]
            n += h > (hi if hi - lo > 0.5 else t[0] + 0.5)
        if tot == sum(1 for c in TEN if M[c]['tgt'] and M[c].get('head')): out[p] = (n, tot)
    return out


INF_CSS = """<style>
.wx .big{display:flex;flex-wrap:wrap;gap:10px 36px;margin:18px 0 6px}
.wx .big div{display:grid}.wx .big b{font:600 clamp(1.9rem,4.6vw,2.6rem)/1.1 var(--serif);font-variant-numeric:lining-nums}
.wx .big span{font:600 13px/1.3 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.09em;color:var(--mut)}
.wx .big small{font-size:13.5px;color:var(--mut);font-style:italic}
.gt td .spk{width:90px;height:22px;display:inline-block;margin:0;vertical-align:middle}
.gt td.hot{color:var(--red);font-weight:600}
.mult{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px 28px}
@media (max-width:760px){.mult{grid-template-columns:1fr}}
.mult .jc figcaption a{text-decoration:none;color:var(--ink)}.mult .jc figcaption a:hover{color:var(--red)}
.wx .sources{font-size:14px;color:var(--mut);line-height:1.55;max-width:75ch}
.wx .sources li{margin:0 0 6px}
</style>"""


def render_inflation(G, jp_dir, W, chart, spark, today=None):
    today = today or date.today()
    g20._merge_eurostat(G); g20._merge_bis_cpi(G, today); g20._merge_national(G, today)
    M = inflation_data(G, jp_dir, W, today)
    avg, med = _avg(M); br = _breadth(M)
    cavg, _ = _avg(M, "core")
    pct = lambda v, d=1: "–" if v is None else ("−" if v < 0 else "") + f"{abs(v):.{d}f}%"

    # ---------- the short version: plain facts, generated from the numbers ----------
    pa = max(avg) if avg else None
    have = [c for c in TEN if M[c].get("h") is not None]
    above = [c for c in have if _above(M[c])]
    tgt_n = sum(1 for c in have if M[c]["tgt"])
    hi_c = max(have, key=lambda c: M[c]["h"]); lo_c = min(have, key=lambda c: M[c]["h"])
    a6 = avg.get(_mshift(pa, -6)) if pa else None
    bits = []
    if pa:
        bits.append(f"Across ten major economies, weighted by the size of each economy, consumer prices were up <b>{avg[pa]:.1f}%</b> on a year earlier in {_plab(pa)}"
                    + (f", {'up' if round(avg[pa], 1) > round(a6, 1) else 'down' if round(avg[pa], 1) < round(a6, 1) else 'the same as'} {'from ' if round(avg[pa], 1) != round(a6, 1) else ''}{a6:.1f}% six months before." if a6 is not None else "."))
    bits.append(f"{len(above)} of the {tgt_n} with an inflation target are running more than half a point above it"
                + (f" ({', '.join(NAMES[c] for c in above)})." if above else "."))
    bits.append(f"The highest rate is {NAMES[hi_c]}'s ({pct(M[hi_c]['h'])}); the lowest is {NAMES[lo_c]}'s ({pct(M[lo_c]['h'])}).")
    en = [c for c in TEN if M[c].get("e") is not None and M[c].get("c_") is not None]
    if en:
        gap = sorted(en, key=lambda c: M[c]["e"] - M[c]["c_"], reverse=True)
        if M[gap[0]]["e"] - M[gap[0]]["c_"] > 5:
            bits.append(f"Energy is the main gap between headline and core: energy prices are up {pct(M[gap[0]]['e'])} in {NAMES[gap[0]]} against core inflation of {pct(M[gap[0]]['c_'])}.")
    short = " ".join(bits)

    big = ""
    if pa:
        big += f'<div><span>Ten-economy average</span><b>{avg[pa]:.1f}%</b><small>{esc(_plab(pa))}, weighted by GDP</small></div>'
        big += f'<div><span>Median economy</span><b>{med[pa]:.1f}%</b><small>half above, half below</small></div>'
    big += f'<div><span>Above target</span><b>{len(above)} of {tgt_n}</b><small>by more than half a point</small></div>'
    ca = max(cavg) if cavg else None
    if ca: big += f'<div><span>Core, average</span><b>{cavg[ca]:.1f}%</b><small>{esc(_plab(ca))}, where published</small></div>'

    # ---------- table ----------
    cols = [("Economy", None), ("Headline, 12-mo", "h"), ("Last 3 months, annualised", "h3"), ("Core, 12-mo", "c_"),
            ("Core, 3-mo ann.", "c3"), ("Food", "f"), ("Energy", "e"), ("Target", "tg"), ("Policy rate", "pol"), ("Real policy rate", "real"), ("Last 2 years", None)]
    head = "".join(f'<th scope="col">{esc(t)}</th>' for t, _ in cols)
    rows = ""
    for c in DEEP:
        r = M[c]; link = "/japan/" if c == "JPN" else f"/g20/{c.lower()}/"
        tds = f'<td><a href="{link}">{FLAGS.get(c, "")} {esc(NAMES[c])}</a></td>'
        for _, k in cols[1:-1]:
            if k == "tg":
                t = r["tgt"]; tds += f'<td data-v="{t[0] if t else ""}">{(f"{t[0]:g}%" + (f" ({t[1]:g}–{t[2]:g})" if t[2] - t[1] > 0.5 else "")) if t else "none"}</td>'; continue
            v = r.get(k)
            if v is None: tds += '<td data-v="">–</td>'; continue
            hot = k in ("h", "c_") and r["tgt"] and v > (r["tgt"][2] if r["tgt"][2] - r["tgt"][1] > 0.5 else r["tgt"][0] + 0.5)
            txt = _sg(v) + "%" if k == "real" else (f"{v:.2f}%" if k == "pol" else pct(v))
            tds += f'<td data-v="{v:.4f}"{" class=hot" if hot else ""}>{txt}</td>'
        hs = r.get("head") or {}
        tds += f'<td>{spark([v for _, v in sorted(hs.items())][-24:], r["tgt"][0] if r["tgt"] else None)}</td>'
        rows += f'<tr{" class=agg" if c == "EU" else ""}>{tds}</tr>'
    periods = sorted({M[c]["hp"] for c in DEEP if M[c].get("hp")})
    table = (f'<div class="tw"><table class="gt"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
             f'<p class="gnote">Click a column to sort. Latest months: {esc(_plab(periods[0]))} to {esc(_plab(periods[-1]))}. '
             'Red marks a 12-month rate more than half a point above the target, or above the top of a formal band. '
             'Annualised 3-month rates use seasonally adjusted indexes (adjusted here where the source does not) and are noisy; they show the direction of travel. '
             'Real policy rate: the policy rate less core inflation where published, headline otherwise. – means not published.</p>')

    # ---------- charts ----------
    x0 = 2015
    avg_chart = chart([("Ten-economy average (GDP-weighted)", "var(--red)", [(_x(p), v) for p, v in avg.items()], False),
                       ("Median economy", "var(--g2)", [(_x(p), v) for p, v in med.items()], False)]
                      + ([("Core, average where published", "var(--ink)", [(_x(p), v) for p, v in cavg.items()], False)] if cavg else []),
                      lambda t: f"{t:g}%", "Inflation across ten major economies, % change on a year earlier", zero=0, x0=x0)
    br_chart = chart([("Economies more than half a point above target", "var(--red)", [(_x(p), n) for p, (n, _) in br.items()], True)],
                     lambda t: f"{t:g}", "How many of the nine with a target are well above it", zero=0, x0=x0)
    mult = ""
    for c in DEEP:
        r = M[c]; ser = []
        if r.get("head"): ser.append(("Headline", "var(--red)", [(_x(p), v) for p, v in r["head"].items() if p >= "2019"], False))
        if r.get("core"): ser.append(("Core", "var(--ink)", [(_x(p), v) for p, v in r["core"].items() if p >= "2019"], False))
        if not ser: continue
        t = r["tgt"]; link = "/japan/" if c == "JPN" else f"/g20/{c.lower()}/"
        fig = chart(ser, lambda v: f"{v:g}%", f"{NAMES[c]}", zero=0, band=(t[1], t[2]) if t else None, x0=2019)
        mult += fig.replace(f"<figcaption>{esc(NAMES[c])}</figcaption>", f'<figcaption><a href="{link}">{FLAGS.get(c, "")} {esc(NAMES[c])} →</a></figcaption>', 1)

    core_notes = "; ".join(f"{NAMES[c]}: {CORE_LAB[c]}" for c in DEEP if c in CORE_LAB and M[c].get("core"))
    sort_js = """<script>{const t=document.querySelector('.gt');t.querySelectorAll('th').forEach((th,i)=>{if(i===t.rows[0].cells.length-1)return;th.addEventListener('click',()=>{
const b=t.tBodies[0],rs=[...b.rows].filter(r=>!r.classList.contains('agg')),agg=[...b.rows].filter(r=>r.classList.contains('agg'));
const asc=th.getAttribute('aria-sort')==='descending';t.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));th.setAttribute('aria-sort',asc?'ascending':'descending');
const val=r=>{if(i===0)return r.cells[0].textContent;const v=r.cells[i].dataset.v;return v===''||v===undefined?null:+v};
rs.sort((x,y)=>{const a=val(x),c=val(y);if(i===0)return asc?c.localeCompare(a):a.localeCompare(c);if(a===null)return 1;if(c===null)return -1;return asc?a-c:c-a});
rs.concat(agg).forEach(r=>b.appendChild(r));})});}</script>"""
    body = g20.PICK_CSS + INF_CSS + f"""<main class="wrap jp g20 wx">
<header class="jh"><span class="k">Data · 世界のインフレ</span><h1>Global Inflation</h1>
<p class="lede">Consumer prices in ten major economies, side by side: headline and core, the last three months against the last twelve, each against its central bank's target. Refreshed every day from official sources.</p>
<p class="asof">Data fetched {esc(_plab(G['asOf']))} · <a href="#table">Table</a> · <a href="#trend">The trend</a> · <a href="#each">Each economy</a> · <a href="#sources">Sources</a></p></header>
{g20.picker(DEEP, G, "inflation")}
<p class="short"><b>The short version.</b> {short}</p>
<div class="big">{big}</div>
<section class="js" id="table"><h2>Where each economy stands <a class="pil" href="#table">¶</a></h2>{table}</section>
<section class="js" id="trend"><h2>The trend <a class="pil" href="#trend">¶</a></h2>
<div class="two">{avg_chart}{br_chart}</div>
<p class="tn">The average weights each economy by its 2026 GDP in dollars (IMF), so the United States and China count for most of it; the median gives each economy one vote. An economy that has not yet reported the latest month counts at its most recent reading.</p></section>
<section class="js" id="each"><h2>Each economy <a class="pil" href="#each">¶</a></h2>
<p class="lead">Headline and core inflation since 2019, against the target (shaded). Click through for each economy's full page.</p>
<div class="mult">{mult}</div></section>
<section class="js" id="sources"><h2>Sources and definitions <a class="pil" href="#sources">¶</a></h2><ul class="sources">
<li>Headline: each country's consumer price index; the harmonised index (HICP) for Germany, France, Italy and the EU, from Eurostat. Other sources include the OECD, BIS, U.S. Bureau of Labor Statistics via FRED, IBGE for Brazil, MoSPI for India (CPI base 2024), the National Bureau of Statistics for China, e-Stat for Japan.</li>
<li>Core: {esc(core_notes)}. An equivalent series for India is unavailable here.</li>
<li>Targets: the central bank's stated goal. The Federal Reserve targets the PCE price index, which usually runs a little below the CPI shown here. China has no formal inflation target.</li>
<li>BIS supplies policy rates, supplemented by the Reserve Bank of India. Weights use IMF World Economic Outlook, October 2026, GDP at market exchange rates.</li></ul></section>
<div class="credit">Part of <a href="/g20/">The Big Economies</a>. Built by Tyler Horn with Claude.</div>
</main>{sort_js}"""
    return ("/g20/inflation/", "Global Inflation · The Big Economies · Tyler Horn",
            "Inflation in ten major economies, side by side: headline and core, recent momentum, and each central bank's target. Refreshed daily from official sources.", body)


# ======================= fertility =======================
# Latest official national figures, newest first where a statistics office has published beyond the World Bank's series.
# (total fertility rate or None, its year, births or None, births year, where it comes from, link, note)
LATEST = {
    "CHN": (None, None, 7_920_000, 2025, "National Bureau of Statistics of China", "https://www.stats.gov.cn/english/PressRelease/",
            "China publishes births but no official fertility rate; the rate shown in charts is the UN's estimate."),
    "DEU": (1.32, 2025, 654_241, 2025, "Destatis", "https://www.destatis.de/EN/Press/2026/07/PE26_230_12.html", ""),
    "JPN": (1.14, 2025, 671_236, 2025, "Ministry of Health, Labour and Welfare", "https://www.mhlw.go.jp/toukei/saikin/hw/jinkou/geppo/nengai25/index.html",
            "Births to Japanese nationals in Japan."),
    "IND": (1.9, 2024, None, None, "Sample Registration System, Registrar General of India", "https://censusindia.gov.in/nada/index.php/catalog/47152", ""),
    "GBR": (1.39, 2025, 585_396, 2025, "Office for National Statistics (England and Wales)",
            "https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/bulletins/birthsummarytablesenglandandwales/2025finalrates",
            "England and Wales only; Scotland and Northern Ireland publish separately."),
    "FRA": (1.56, 2025, 643_905, 2025, "INSEE", "https://www.insee.fr/fr/statistiques/8719824", ""),
    "ITA": (1.14, 2025, 355_772, 2025, "ISTAT", "https://www.istat.it/en/press-release/births-and-fertility-of-the-resident-population-year-2026/",
            "ISTAT's provisional estimate for January to July 2026 is 1.13."),
    "CAN": (1.26, 2025, None, None, "Statistics Canada", "https://www150.statcan.gc.ca/n1/daily-quotidien/260923/dq260923e-eng.htm", ""),
    "BRA": (1.53, 2025, None, None, "IBGE (Síntese de Indicadores Sociais)", "https://www.ibge.gov.br/", ""),
    "USA": (None, None, 3_612_012, 2025, "CDC, National Center for Health Statistics", "https://www.cdc.gov/nchs/products/databriefs/db571.htm", ""),
}
REPLACE = 2.1


def _latest(c, W):
    """(tfr, period label, source, link, note, births, births year) from the newest official source"""
    tfr, yr, b, by, src, link, note = LATEST.get(c, (None, None, None, None, "", "", ""))
    lab = str(yr) if yr else None
    if c == "USA":
        cdc = (W.get("us_cdc") or {}).get("tfr") or {}
        if cdc:
            p = max(cdc); q = int(p[-1]); mon = ["March", "June", "September", "December"][q - 1]
            tfr, lab = cdc[p], f"12 months to {mon} {p[:4]}"
            src, link = "CDC, National Center for Health Statistics (provisional)", "https://www.cdc.gov/nchs/nvss/vsrr/natality-dashboard.htm"
            note = "Computed here from the CDC's provisional age-specific birth rates for the latest 12 months."
    eu = ((W.get("eu_tfr") or {}).get("data") or {}).get(c)
    if eu and (yr is None or int(max(eu)) > yr) and c != "USA":
        tfr, lab, yr = eu[max(eu)], max(eu), int(max(eu))
        src, link = "Eurostat", "https://ec.europa.eu/eurostat/databrowser/view/demo_find/default/table"
    wbc = ((W.get("wb") or {}).get("tfr") or {}).get(c) if c == "EU" else None
    if wbc and (yr is None or int(max(wbc)) > yr):
        tfr, lab = wbc[max(wbc)], max(wbc)
        src, link = "World Bank (Eurostat)", "https://data.worldbank.org/indicator/SP.DYN.TFRT.IN?locations=EU"
    return tfr, lab, src, link, note, b, by


FERT_CSS = """<style>
.fx .src{font-size:12.5px;color:var(--mut)}.fx .src a{color:var(--mut)}
.fx td.lo{color:var(--red);font-weight:600}
.fx #trend .jc{max-width:820px}
</style>"""


def render_fertility(W, chart, spark, today=None, G=None):
    today = today or date.today()
    _G = G or {"countries": {c: (NAMES[c],) for c in DEEP}}
    wb = (W.get("wb") or {}).get("tfr") or {}
    un = ((W.get("un_tfr") or {}).get("val") or {})
    un_est, un_proj = un.get("est") or {}, un.get("proj") or {}
    mab = ((W.get("un_mab") or {}).get("val") or {}).get("est") or {}
    order = TEN + ["EU"]
    L = {c: _latest(c, W) for c in order}

    def hist(c):
        s = {int(y): v for y, v in (wb.get(c) or {}).items()}
        if not s: s = {int(y): v for y, v in (un_est.get(c) or {}).items()}
        return dict(sorted(s.items()))

    # ---------- the short version ----------
    have = [c for c in TEN if L[c][0] is not None]
    below = [c for c in have if L[c][0] < REPLACE]
    lo = min(have, key=lambda c: L[c][0]); hi = max(have, key=lambda c: L[c][0])
    rec = []
    for c in have:
        h = hist(c)
        # only where the World Bank's history is the national series itself (it uses UN estimates for these four)
        if c in ("CHN", "IND", "BRA", "GBR"): continue
        if h and L[c][0] <= min(h.values()) + 1e-9: rec.append(c)
    wld = wb.get("WLD") or {}
    wy = max(wld) if wld else None
    bits = [f"{'All' if len(below) == len(have) else len(below)} of the {len(have)} with a recent official figure {'are' if len(below) != 1 else 'is'} below the replacement rate of about {REPLACE}, the number of children per woman that keeps a population stable without migration."]
    bits.append(f"The lowest are {NAMES[lo]} at {L[lo][0]:.2f}" + "".join(f" and {NAMES[c]} at {L[c][0]:.2f}" for c in have if c != lo and abs(L[c][0] - L[lo][0]) < 0.005) + f"; the highest is {NAMES[hi]} at {L[hi][0]:.2f}.")
    if rec: bits.append(f"{len(rec)} are at the lowest level in the World Bank's records, which go back to 1960: {', '.join(NAMES[c] for c in rec)}.")
    if wy: bits.append(f"The world as a whole was at {wld[wy]:.2f} in {wy}.")
    short = " ".join(bits)

    big = f'<div><span>Below replacement</span><b>{len(below)} of {len(have)}</b><small>under {REPLACE} children per woman</small></div>'
    big += f'<div><span>Lowest</span><b>{L[lo][0]:.2f}</b><small>{esc(NAMES[lo])}, {esc(str(L[lo][1]))}</small></div>'
    big += f'<div><span>Highest</span><b>{L[hi][0]:.2f}</b><small>{esc(NAMES[hi])}, {esc(str(L[hi][1]))}</small></div>'
    if wy: big += f'<div><span>World</span><b>{wld[wy]:.2f}</b><small>{wy}, World Bank</small></div>'

    # ---------- table ----------
    cols = ["Economy", "Children per woman, latest", "Period and source", "Five years earlier", "1990", "1960", "UN projection, 2050",
            "Mother's average age at birth", "Births, latest", "Since 1960"]
    head = "".join(f'<th scope="col">{esc(t)}</th>' for t in cols)
    rows = ""
    for c in order:
        tfr, lab, src, link, note, b, by = L[c]; h = hist(c)
        yr_ = int(str(lab)[-4:]) if lab else None
        # the World Bank series for these four is a UN estimate, not the national series, so a change against it would mislead
        five = h.get(yr_ - 5) if yr_ and c not in ("CHN", "IND", "BRA", "GBR") else None
        p50 = (un_proj.get(c) or {}).get("2050")
        ma = mab.get(c) or {}; mav = (ma[max(ma)], max(ma)) if ma else None
        cell = lambda v, d=2: f'<td data-v="{v:.4f}">{v:.{d}f}</td>' if v is not None else '<td data-v="">–</td>'
        lo_cls = ' class="lo"' if tfr is not None and tfr < 1.3 else ''
        rows += (f'<tr{" class=agg" if c == "EU" else ""}><td>{FLAGS.get(c, "")} {esc(NAMES[c])}</td>'
                 + (f'<td data-v="{tfr:.4f}"{lo_cls}>{tfr:.2f}</td>' if tfr is not None else '<td data-v="">–</td>')
                 + (f'<td class="src"><a href="{esc(link)}" title="{esc(src)}">{esc(str(lab))}</a></td>' if lab and link else f'<td class="src">{esc(str(lab)) if lab else "–"}</td>')
                 + cell(five) + cell(h.get(1990)) + cell(h.get(1960)) + cell(p50)
                 + (f'<td data-v="{mav[0]:.2f}">{mav[0]:.1f} <span class="per">· {mav[1]}</span></td>' if mav else '<td data-v="">–</td>')
                 + (f'<td data-v="{b}">{b / 1e6:.2f}m <span class="per">· {by}</span></td>' if b else '<td data-v="">–</td>')
                 + f'<td>{spark([v for _, v in sorted(h.items())], REPLACE)}</td></tr>')
    notes = " ".join(esc(L[c][4]) for c in order if L[c][4])
    table = (f'<div class="tw"><table class="gt"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
             f'<p class="gnote">Click a column to sort. Children per woman is the total fertility rate: the number of children a woman would have if she lived through '
             f'this year\'s birth rates at every age. Red marks rates below 1.3, which demographers call "lowest-low" fertility. "Latest" is the newest official national '
             f'figure; earlier years are the World Bank\'s series, which uses UN estimates where national figures are not available (so for China, India, Brazil and the '
             f'United Kingdom it can differ from the national number, and the five-year change is left out for those four). Average age at birth: UN estimates. {notes}</p>')

    # ---------- charts ----------
    lines = [(NAMES[c], COL[c], [(y, v) for y, v in hist(c).items() if y >= 1990], False) for c in TEN if hist(c)]
    all_chart = chart(lines, lambda t: f"{t:g}", "Children per woman since 1990 (World Bank)", band=(REPLACE - 0.02, REPLACE + 0.02), x0=1990)
    mult = ""
    for c in TEN:
        h = hist(c)
        if not h: continue
        ser = [("Recorded", "var(--red)", list(h.items()), False)]
        pj = {int(y): v for y, v in (un_proj.get(c) or {}).items() if int(y) <= 2060}
        if pj: ser.append(("UN projection (2024)", "var(--mut)", sorted(pj.items()), False))
        tfr, lab = L[c][0], L[c][1]
        if tfr is not None and lab:
            yr_ = int(str(lab)[-4:])
            if yr_ > max(h) or abs(h.get(yr_, tfr) - tfr) > 0.005: ser.append(("Latest national figure", "var(--ink)", [(yr_ + (0.5 if c == "USA" else 0), tfr)], False))
        mult += chart(ser, lambda t: f"{t:g}", f"{FLAGS.get(c, '')} {NAMES[c]}", band=(REPLACE - 0.02, REPLACE + 0.02), x0=1960)
    miss = []
    for c in TEN:
        tfr, lab = L[c][0], L[c][1]
        pj = un_proj.get(c) or {}
        if c in ("CHN", "IND", "BRA", "GBR"): continue
        if tfr is not None and lab and str(lab)[-4:] in pj and str(lab)[-4:] >= "2025":
            miss.append((c, pj[str(lab)[-4:]], tfr, str(lab)[-4:]))
    miss_txt = ""
    if miss:
        over = [m for m in miss if m[2] < m[1] - 0.03]
        miss_txt = (f'<p class="lead">The UN\'s 2024 projections, the grey lines, assumed fertility would level off or recover. So far it has kept falling: '
                    + "; ".join(f"{NAMES[c]} {y}: projected {p:.2f}, recorded {a:.2f}" for c, p, a, y in over) + ".</p>") if over else ""

    # latest signals: United States 12-month rate by quarter; France monthly births, 12-month total
    sig = ""
    cdc = (W.get("us_cdc") or {}).get("tfr") or {}
    if cdc:
        sig += chart([("United States, 12 months to each quarter", "var(--red)", [(int(p[:4]) + (int(p[-1]) - 1) / 4, v) for p, v in cdc.items()], False)],
                     lambda t: f"{t:.2f}", "United States: children per woman, latest 12 months (CDC, provisional)", fine=True)
    fr = W.get("fr_births_m") or {}
    if fr:
        ks = sorted(fr); roll = {}
        for i in range(11, len(ks)):
            win = ks[i - 11:i + 1]
            if _mshift(win[0], 11) == win[-1]: roll[win[-1]] = sum(fr[k] for k in win) / 1000
        if roll:
            p = max(roll); prev = roll.get(_mshift(p, -12))
            sig += chart([("France, births in the latest 12 months", "var(--red)", [(_x(k), v) for k, v in roll.items()], False)],
                         lambda t: f"{t:g}k", "France: births in the latest 12 months, thousands (INSEE)")
            if prev:
                sig_txt_fr = f"France recorded {roll[p] * 1000:,.0f} births in the 12 months to {_plab(p)}, {(roll[p] / prev - 1) * 100:+.1f}% on a year earlier."
            else: sig_txt_fr = ""
        else: sig_txt_fr = ""
    else: sig_txt_fr = ""
    us_txt = ""
    if cdc:
        p = max(cdc); pa = f"{int(p[:4]) - 1}-Q{p[-1]}"
        if pa in cdc: us_txt = f"In the United States the rate for the latest 12 months is {cdc[p]:.2f}, against {cdc[pa]:.2f} a year earlier."

    sort_js = """<script>{const t=document.querySelector('.gt');t.querySelectorAll('th').forEach((th,i)=>{if(i===2||i===t.rows[0].cells.length-1)return;th.addEventListener('click',()=>{
const b=t.tBodies[0],rs=[...b.rows].filter(r=>!r.classList.contains('agg')),agg=[...b.rows].filter(r=>r.classList.contains('agg'));
const asc=th.getAttribute('aria-sort')==='descending';t.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));th.setAttribute('aria-sort',asc?'ascending':'descending');
const val=r=>{if(i===0)return r.cells[0].textContent;const v=r.cells[i].dataset.v;return v===''||v===undefined?null:+v};
rs.sort((x,y)=>{const a=val(x),c=val(y);if(i===0)return asc?c.localeCompare(a):a.localeCompare(c);if(a===null)return 1;if(c===null)return -1;return asc?a-c:c-a});
rs.concat(agg).forEach(r=>b.appendChild(r));})});}</script>"""
    body = g20.PICK_CSS + INF_CSS + FERT_CSS + f"""<main class="wrap jp g20 wx fx">
<header class="jh"><span class="k">Data · 出生率</span><h1>Fertility</h1>
<p class="lede">How many children women are having in ten major economies: the latest official figures, the long decline since 1960, and the UN's projections. Refreshed every day from official sources.</p>
<p class="asof">Data fetched {esc(_plab(W.get('asOf', today.isoformat())[:7]))} · <a href="#table">Table</a> · <a href="#trend">The trend</a> · <a href="#each">Each economy</a> · <a href="#latest">Latest signals</a> · <a href="#sources">Sources</a></p></header>
{g20.picker(DEEP, _G, "fertility")}
<p class="short"><b>The short version.</b> {short}</p>
<div class="big">{big}</div>
<section class="js" id="table"><h2>Where each economy stands <a class="pil" href="#table">¶</a></h2>{table}</section>
<section class="js" id="trend"><h2>The trend <a class="pil" href="#trend">¶</a></h2>{all_chart}
<p class="tn">The shaded line marks replacement, about {REPLACE} children per woman.</p></section>
<section class="js" id="each"><h2>Each economy <a class="pil" href="#each">¶</a></h2>
<p class="lead">Recorded fertility since 1960 (World Bank), the latest national figure where it is newer, and the UN's 2024 projection to 2060.</p>{miss_txt}
<div class="mult">{mult}</div></section>
<section class="js" id="latest"><h2>Latest signals <a class="pil" href="#latest">¶</a></h2>
<p class="lead">Most countries publish fertility once a year. Two publish often enough to see this year's direction. {esc(us_txt)} {esc(sig_txt_fr)}</p>
<div class="two">{sig}</div></section>
<section class="js" id="sources"><h2>Sources and definitions <a class="pil" href="#sources">¶</a></h2><ul class="sources">
<li>History: World Bank, World Development Indicators (SP.DYN.TFRT.IN), compiled from national statistics and the UN Population Division; updated {esc(str((W.get('wb') or {}).get('updated', '')))}.</li>
<li>Latest national figures: {", ".join(f'<a href="{esc(L[c][3])}">{esc(L[c][2])}</a>' for c in order if L[c][2])}.</li>
<li>Projections and average age at birth: UN World Population Prospects 2024 (medium variant), via Our World in Data.</li>
<li>United States, latest 12 months: CDC/NCHS quarterly provisional estimates; the rate is five times the sum of the five-year age-specific birth rates, the CDC's own method, so it can differ slightly from the CDC's published annual figure. France, monthly births: INSEE.</li></ul></section>
<div class="credit">Part of <a href="/g20/">The Big Economies</a>. Built by Tyler Horn with Claude.</div>
</main>{sort_js}"""
    return ("/g20/fertility/", "Fertility · The Big Economies · Tyler Horn",
            "How many children women are having in ten major economies: latest official figures, the decline since 1960, and the UN's projections.", body)
