"""Japan vitals for theimbalance.net: key indicators and three charts, straight from the
official files that mrtylerhorn-lgtm/econ-vitals-japan-data fetches every Saturday.

render(data_dir) -> (body_html, as_of_label). Nothing is typed by hand; it fails loudly
if a source looks wrong, so a bad week keeps last week's page (the deploy stops).
"""
import csv, json, os, re
from datetime import date, timedelta
from html import escape as esc

MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

def _estat(d, k):
    s = {}
    for t, v in json.load(open(os.path.join(d, 'estat', k))):
        if v in ('', None): continue
        if 'Q' in t: s[f'{t[:4]}Q{t[4]}'] = float(v)
        elif t[4:6] not in ('CY', 'FY'): s[f'{t[:4]}-{t[4:6]}'] = float(v)
    assert s, k
    return s

def _boj(d, name):
    j = json.load(open(os.path.join(d, 'bojapi', name)))
    assert j.get('STATUS') == 200, name
    out = {}
    for r in j['RESULTSET']:
        v = r['VALUES']; s = {}
        for dt, x in zip(v['SURVEY_DATES'], v['VALUES']):
            if x is None: continue
            dt = str(dt)
            s[f'{dt[:4]}-{dt[4:6]}-{dt[6:]}' if r['FREQUENCY'] == 'DAILY' else f'{dt[:4]}-{dt[4:6]}'] = float(x)
        out[r['SERIES_CODE']] = s
    return out

def _mlab(p): return f'{MON[int(p[5:7]) - 1]} {p[:4]}'
def _qlab(p): return f'Q{p[-1]} {p[:4]}'
def _dlab(p, year=True): return f'{MON[int(p[5:7]) - 1]} {int(p[8:])}' + (f', {p[:4]}' if year else '')
def _shift_m(p, k):
    y, m = int(p[:4]), int(p[5:7]); t = y * 12 + m - 1 + k
    return f'{t // 12}-{t % 12 + 1:02d}'
def _last(s): k = max(s); return k, s[k]
def _on_or_before(s, day):
    c = [x for x in s if x <= day]; return s[max(c)] if c else None
def _sg(x, d=1): return ('+' if x > 0 else '−' if x < 0 else '') + f'{abs(x):.{d}f}'

def load(d):
    S = {k: _estat(d, k) for k in ['gdp_r_ann', 'ur', 'realw_yy', 'cpi_core_yy', 'cpi_cc_yy', 'cpi_yy']}
    FX = _boj(d, 'usdjpy')['FXERD04']
    LOAN = _boj(d, 'basic_loan')['MADR1Z@D']
    JGB = {}
    for f in ('jgb_hist', 'jgb_month'):
        for line in open(os.path.join(d, 'mof', f), encoding='utf-8', errors='replace'):
            c = line.strip().split(',')
            if not re.match(r'^\d{4}/\d+/\d+$', c[0]): continue
            y, mo, dd = c[0].split('/')
            def num(v): return float(v) if re.match(r'^-?[\d.]+$', v or '') else None
            JGB[f'{y}-{int(mo):02d}-{int(dd):02d}'] = {'2Y': num(c[2]), '10Y': num(c[10]), '30Y': num(c[14])}
    NK = {}
    for row in csv.reader(open(os.path.join(d, 'nikkei', 'nikkei'), encoding='utf-8', errors='replace')):
        if row and re.match(r'^\d{4}/\d\d/\d\d$', row[0]): NK[row[0].replace('/', '-')] = float(row[1])
    # jobs-to-applicants ratio (MHLW, via JILPT's indicator table)
    jil = open(os.path.join(d, 'jil', 'jobs_ratio'), encoding='utf-8', errors='replace').read()
    JOBS, yr = {}, None
    for tr in re.findall(r'<tr.*?</tr>', jil, re.S):
        cells = [re.sub(r'<[^>]+>|\s+|&nbsp;', ' ', c).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
        if len(cells) < 3: continue
        if re.match(r'^\d{4}$', cells[0]) and cells[1][:3] in MON: yr = cells[0]; cells = cells[1:]
        elif cells[0] == '' and cells[1][:3] in MON: cells = cells[1:]
        elif cells[0][:3] in MON: pass
        else: continue
        if yr and re.match(r'^\d+\.\d+$', cells[1]): JOBS[f'{yr}-{MON.index(cells[0][:3]) + 1:02d}'] = float(cells[1])
    # policy rate: basic loan rate less 0.25 point (the spread the BOJ has kept since mid-2024)
    POL = {k: round(v - 0.25, 2) for k, v in LOAN.items() if k >= '2024-08-01'}
    for name, s, n in [('JGB', JGB, 200), ('Nikkei', NK, 100), ('USD/JPY', FX, 100), ('jobs ratio', JOBS, 13), ('policy', POL, 10)]:
        assert len(s) >= n, f'{name} looks short ({len(s)})'
    return S, FX, POL, JGB, NK, JOBS

# ---------- small SVG line chart, drawn at a fixed viewBox that scales to any width ----------
def chart(series, y_fmt, title, zero=None, band=None, x0=None):
    """series: list of (label, color, [(x, y), ...], step) with x as a float year."""
    W, H, L, R, T, B = 640, 320, 64, 14, 16, 38
    xs = [x for _, _, pts, _ in series for x, _ in pts]; ys = [y for _, _, pts, _ in series for _, y in pts]
    if band: ys += list(band)
    lo_x, hi_x = (x0 if x0 is not None else min(xs)), max(xs)
    lo_y, hi_y = min(ys + ([zero] if zero is not None else [])), max(ys)
    pad = (hi_y - lo_y) * 0.1 or 1; lo_y -= pad; hi_y += pad
    sx = lambda x: L + (x - lo_x) / (hi_x - lo_x) * (W - L - R)
    sy = lambda y: T + (hi_y - y) / (hi_y - lo_y) * (H - T - B)
    step = [0.25, 0.5, 1, 2, 5, 10, 20, 50][next(i for i, s in enumerate([0.25, 0.5, 1, 2, 5, 10, 20, 50]) if (hi_y - lo_y) / s <= 6)]
    g = ''
    t = (int(lo_y / step) - 1) * step
    while t <= hi_y:
        if t >= lo_y:
            g += f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" class="gl"/><text x="{L - 6}" y="{sy(t) + 7:.1f}" text-anchor="end">{esc(y_fmt(t))}</text>'
        t += step
    if band:
        g += f'<rect x="{L}" width="{W - L - R}" y="{sy(band[1]):.1f}" height="{sy(band[0]) - sy(band[1]):.1f}" class="band"/>'
    if zero is not None and lo_y < zero < hi_y:
        g += f'<line x1="{L}" x2="{W - R}" y1="{sy(zero):.1f}" y2="{sy(zero):.1f}" class="zl"/>'
    last_right = -1e9  # skip a year label that would run into the one before it (labels are about 48 units wide)
    for yr in range(int(lo_x), int(hi_x) + 1):
        if yr < lo_x - 0.08: continue
        yr = max(yr, lo_x)
        left = sx(yr) if yr == lo_x else sx(yr) - 24
        if left < last_right + 10: continue
        last_right = left + 48
        g += f'<text x="{sx(yr):.1f}" y="{H - 8}" text-anchor="{"start" if yr == lo_x else "middle"}">{int(yr)}</text><line x1="{sx(yr):.1f}" x2="{sx(yr):.1f}" y1="{H - B}" y2="{H - B + 4}" class="gl"/>'
    for label, color, pts, is_step in series:
        pts = [(x, y) for x, y in pts if x >= lo_x]
        if not pts: continue
        if is_step:
            d = f'M{sx(pts[0][0]):.1f},{sy(pts[0][1]):.1f}'
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + [(hi_x, pts[-1][1])]):
                d += f'H{sx(xb):.1f}V{sy(yb):.1f}'
        else:
            d = 'M' + 'L'.join(f'{sx(x):.1f},{sy(y):.1f}' for x, y in pts)
        g += f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        lx, ly = pts[-1]
        g += f'<circle cx="{sx(lx):.1f}" cy="{sy(ly):.1f}" r="3.5" fill="{color}"/>'
    legend = ''.join(f'<span><i style="background:{c}"></i>{esc(l)}</span>' for l, c, _, _ in series)
    return (f'<figure class="jc"><figcaption>{esc(title)}</figcaption><div class="lg">{legend}</div>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">{g}</svg></figure>')

def render(d):
    S, FX, POL, JGB, NK, JOBS = load(d)
    gq, gv = _last(S['gdp_r_ann']); gprev = S['gdp_r_ann'].get(f'{gq[:4]}Q{int(gq[-1]) - 1}' if gq[-1] != '1' else f'{int(gq[:4]) - 1}Q4')
    um, uv = _last(S['ur']); wm, wv = _last(S['realw_yy']); cm, cv = _last(S['cpi_core_yy']); ccv = S['cpi_cc_yy'][cm]
    jm, jv = _last(JOBS)
    jd = max(JGB); j = JGB[jd]
    ystart = f'{int(jd[:4]) - 1}-12-31'
    j_yb = _on_or_before(JGB, ystart)
    fd, fv = _last(FX); f_yb = _on_or_before(FX, ystart)
    nd, nv = _last(NK); n_yb = _on_or_before(NK, ystart)
    pd = max(POL); pv = POL[pd]
    steps = []
    for k in sorted(POL):
        if not steps or POL[k] != steps[-1][1]: steps.append((k, POL[k]))
    since = steps[-1][0]
    # sanity checks: refuse to publish nonsense
    assert -20 < gv < 20 and 1 < uv < 8 and 0.5 < jv < 3 and -15 < wv < 15 and -5 < cv < 10
    assert 0 <= pv < 5 and 0 < j['10Y'] < 10 and 50 < fv < 300 and 1000 < nv < 1e6
    assert jd >= str(date.today() - timedelta(days=21)), f'JGB data stale ({jd})'

    hv = S['cpi_yy'][cm]
    tiles = [
        ('Real GDP', f'{_sg(gv)}%', 'q/q ann.', _qlab(gq), f'{_sg(gprev)}% the quarter before' if gprev is not None else ''),
        ('Unemployment', f'{uv:.1f}%', '', _mlab(um), f'{S["ur"].get(_shift_m(um, -12), float("nan")):.1f}% a year ago'),
        ('Jobs per applicant', f'{jv:.2f}', '', _mlab(jm), f'{JOBS.get(_shift_m(jm, -12), float("nan")):.2f} a year ago'),
        ('Real wages', f'{_sg(wv)}%', 'y/y', _mlab(wm), 'pay after inflation'),
        ('CPI, all items', f'{hv:.1f}%', 'y/y', _mlab(cm), f'{S["cpi_yy"].get(_shift_m(cm, -12), float("nan")):.1f}% a year ago'),
        ('Core CPI', f'{cv:.1f}%', 'y/y', _mlab(cm), 'less fresh food'),
        ('Core-core CPI', f'{ccv:.1f}%', 'y/y', _mlab(cm), 'less fresh food and energy'),
        ('BOJ policy rate', f'{pv:.2f}%', '', f'since {_dlab(since)}', f'{len(steps) - 1} hikes since Aug 2024' if len(steps) > 1 and all(b[1] > a[1] for a, b in zip(steps, steps[1:])) else ''),
        ('10-year JGB', f'{j["10Y"]:.2f}%', '', _dlab(jd, False), f'{_sg((j["10Y"] - j_yb["10Y"]) * 100, 0)} bp this year'),
        ('30-year JGB', f'{j["30Y"]:.2f}%', '', _dlab(jd, False), f'{_sg((j["30Y"] - j_yb["30Y"]) * 100, 0)} bp this year'),
        ('USD/JPY', f'{fv:.1f}', '', _dlab(fd, False), f'yen {abs((fv / f_yb - 1) * 100):.1f}% {"weaker" if fv > f_yb else "stronger"} this year'),
        ('Nikkei 225', f'{nv:,.0f}', '', _dlab(nd, False), f'{_sg((nv / n_yb - 1) * 100)}% this year'),
    ]
    tile_html = ''
    for lab, val, unit, per, note in tiles:
        tile_html += (f'<div class="jt"><span class="l">{esc(lab)}</span><span class="n">{esc(val)}'
                      f'{f"<small>{esc(unit)}</small>" if unit else ""}</span><span class="p">{esc(per)}</span>'
                      f'<span class="c">{esc(note)}</span></div>')

    def mx(p): return int(p[:4]) + (int(p[5:7]) - 1) / 12
    def dx(p): return int(p[:4]) + (date.fromisoformat(p).timetuple().tm_yday - 1) / 365
    c1 = chart([('Core CPI', '#d7140c', [(mx(p), v) for p, v in sorted(S['cpi_core_yy'].items()) if p >= '2019-01'], False),
                ('Core-core CPI', '#111418', [(mx(p), v) for p, v in sorted(S['cpi_cc_yy'].items()) if p >= '2019-01'], False)],
               lambda t: f'{t:g}%', 'Inflation, % change on a year earlier', zero=0, band=(1.9, 2.1))
    jkeys = [k for k in sorted(JGB) if k >= f'{int(jd[:4]) - 1}-01-01']
    c2 = chart([('30-year JGB', '#9aa0a6', [(dx(k), JGB[k]['30Y']) for k in jkeys if JGB[k]['30Y'] is not None], False),
                ('10-year JGB', '#111418', [(dx(k), JGB[k]['10Y']) for k in jkeys if JGB[k]['10Y'] is not None], False),
                ('BOJ policy rate', '#d7140c', [(dx(jkeys[0]), _on_or_before(POL, jkeys[0]))] + [(dx(k), v) for k, v in steps if k > jkeys[0]], True)],
               lambda t: f'{t:g}%', 'Interest rates, %', x0=dx(jkeys[0]))
    gpts = [(int(q[:4]) + (int(q[-1]) - 1) / 4, v) for q, v in sorted(S['gdp_r_ann'].items()) if q >= '2022Q1']
    c3 = chart([('Real GDP growth, annualized', '#d7140c', gpts, False)], lambda t: f'{t:g}%', 'Real GDP, % change on the previous quarter at an annual rate', zero=0)

    as_of = _dlab(str(date.today()))
    body = f"""<style>
.jp{{padding-top:clamp(36px,7vw,80px);padding-bottom:64px}}
.jp h1{{font-size:clamp(2.6rem,7vw,4rem);line-height:1;margin:12px 0 12px}}
.jp .lede{{color:var(--mut);max-width:64ch;margin:0 0 6px}}
.jp .asof{{font:600 13px/1.4 Inter,system-ui,sans-serif;color:var(--mut);margin:0 0 26px}}
.jgrid{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:2px solid var(--ink);border-left:1px solid var(--line)}}
.jg-h{{grid-column:1/-1;padding:10px 16px;font:600 12px/1.2 Inter,system-ui,sans-serif;letter-spacing:.02em;color:var(--red);background:var(--soft);border-top:1px solid var(--line)}}
.jg-h:first-child{{border-top:0}}
.jt{{display:grid;gap:2px;align-content:start;padding:14px 16px 16px;border-bottom:1px solid var(--line);border-right:1px solid var(--line)}}
.jt .l{{font:600 11px/1.3 Inter,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}}
.jt .n{{font:700 clamp(1.6rem,3.6vw,2.05rem)/1.15 "Source Serif 4",Georgia,serif;white-space:nowrap}}
.jt .n small{{font-size:.5em;font-weight:600;margin-left:4px;color:var(--mut)}}
.jt .p{{font-size:14px;color:var(--mut)}}.jt .c{{font-size:13px}}
@media (max-width:820px){{.jgrid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
.jcs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:26px;margin-top:38px}}
.jc{{margin:0;border-top:2px solid var(--ink);padding-top:12px}}
.jc figcaption{{font:700 1.15rem/1.25 "Source Serif 4",Georgia,serif}}
.jc .lg{{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--mut);margin:6px 0 4px}}
.jc .lg i{{display:inline-block;width:14px;height:3px;margin-right:6px;vertical-align:middle}}
.jc svg{{display:block;width:100%;height:auto}}
.jc text{{font:21px Inter,system-ui,sans-serif;fill:var(--mut)}}
.jc .gl{{stroke:var(--line)}}.jc .zl{{stroke:var(--mut);stroke-width:1}}.jc .band{{fill:var(--red);opacity:.12}}

.credit{{margin-top:36px;padding:20px 22px;background:var(--soft);font-size:15px;line-height:1.6}}
.credit a{{color:var(--red);font-weight:600}}
</style>
<main class="wrap jp">
<span class="k">Data · Japan</span>
<h1>Japan's economic vitals</h1>
<p class="lede">The numbers that matter for Japan's economy on one page: growth, jobs, wages, prices, the Bank of Japan and markets. Refreshed every Saturday from the official sources.</p>
<p class="asof">Updated {esc(as_of)}</p>
<div class="jgrid">{tile_html}</div>
<div class="jcs">{c1}{c2}{c3}</div>
<div class="credit"><b>Credit where it's due.</b> This page is a Japan version of Jason's <a href="https://econvitals.org/">Econvitals</a>, the US original, which inspired the idea and the layout. Built by Tyler Horn with Claude.<br>
<span style="color:var(--mut)">Sources: Statistics Bureau and Cabinet Office via the Statistics Dashboard (GDP, unemployment, wages, CPI); MHLW via JILPT (jobs per applicant); Bank of Japan (policy rate, read from the basic loan rate less 0.25 point; USD/JPY, Tokyo 5 pm); Ministry of Finance (JGB yields); Nikkei Inc. (Nikkei 225). Core-core CPI excludes fresh food and energy; the shaded band marks the BOJ's 2% target.</span></div>
</main>"""
    return body, as_of
