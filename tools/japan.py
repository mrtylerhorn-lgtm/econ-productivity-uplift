"""Japan vitals for theimbalance.net, laid out after Jason's Econvitals: key indicators, a coming-up line,
four questions, then GDP, labor, wages, inflation, BOJ and markets, activity and the current account,
straight from the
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
def chart(series, y_fmt, title, zero=None, band=None, x0=None, fine=False):
    """series: list of (label, color, [(x, y), ...], step) with x as a float year."""
    W, H, L, R, T, B = 640, 320, 64, 14, 16, 38
    xs = [x for _, _, pts, _ in series for x, _ in pts]; ys = [y for _, _, pts, _ in series for _, y in pts]
    if band: ys += list(band)
    lo_x, hi_x = (x0 if x0 is not None else min(xs)), max(xs)
    lo_y, hi_y = min(ys + ([zero] if zero is not None else [])), max(ys)
    pad = (hi_y - lo_y) * 0.1 or 1; lo_y -= pad; hi_y += pad
    sx = lambda x: L + (x - lo_x) / (hi_x - lo_x) * (W - L - R)
    sy = lambda y: T + (hi_y - y) / (hi_y - lo_y) * (H - T - B)
    STEPS = ([0.02, 0.05, 0.1] if fine else []) + [0.25, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000]
    step = next((s for s in STEPS if (hi_y - lo_y) / s <= 6), STEPS[-1])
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
        g += f'<path d="{d}" fill="none" style="stroke:{color}" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        lx, ly = pts[-1]
        g += f'<circle cx="{sx(lx):.1f}" cy="{sy(ly):.1f}" r="3.5" style="fill:{color}"/>'
    legend = ''.join(f'<span><i style="background:{c}"></i>{esc(l)}</span>' for l, c, _, _ in series)
    return (f'<figure class="jc"><figcaption>{esc(title)}</figcaption><div class="lg">{legend}</div>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">{g}</svg></figure>')


# ---------- extra sources, each optional: a missing file drops its row instead of breaking the page ----------
def _try(f, *a):
    try: return f(*a)
    except Exception: return None

def _esri(d):
    """Real, seasonally adjusted GDP by component from the newest ESRI release file (billions of chained 2020 yen)."""
    fs = [f for f in os.listdir(os.path.join(d, 'esri')) if f.startswith('gaku-jk')]
    f = max(fs, key=lambda x: re.search(r'gaku-jk(\d+)', x).group(1))
    cols = {'GDP': 1, 'Consumption': 2, 'Housing': 5, 'Business investment': 6, 'Government consumption': 8,
            'Public investment': 9, 'Exports': 12, 'Imports': 13, 'Domestic demand': 23, 'Private demand': 24}
    out, yr = {k: {} for k in cols}, None
    for row in csv.reader(open(os.path.join(d, 'esri', f), encoding='cp932', errors='replace')):
        if not row: continue
        m = re.match(r'^\s*(?:(\d{4})/)?\s*(\d{1,2})-\s*(\d{1,2})\.', row[0])
        if not m: continue
        if m.group(1): yr = m.group(1)
        q = f'{yr}Q{(int(m.group(2)) + 2) // 3}'
        for k, i in cols.items():
            v = row[i].replace(',', '').strip()
            if re.match(r'^-?[\d.]+$', v): out[k][q] = float(v)
    assert len(out['GDP']) > 100
    return out, ('second' if f.split('@')[0][-5] == '2' else 'first')

def _boj_q(d, name):
    """BOJ series coded YYYY0Q (Tankan) -> 'YYYYQn'."""
    out = {}
    for k, s in _boj(d, name).items():
        out[k] = {f'{p[:4]}Q{int(p[5:])}': v for p, v in s.items()}
    return out

def _ust(d):
    s = {}
    for line in open(os.path.join(d, 'ust', 'us10y')):
        c = line.strip().split(',')
        if len(c) == 2 and re.match(r'^\d{4}-\d\d-\d\d$', c[0]): s[c[0]] = float(c[1])
    assert len(s) > 100
    return s

CAL_KEYS = [('四半期別ＧＤＰ速報', 'GDP'), ('消費者物価指数', 'CPI'), ('労働力調査', 'Unemployment'), ('一般職業紹介', 'Jobs per applicant'),
            ('毎月勤労統計', 'Wages'), ('鉱工業指数', 'Industrial production'), ('家計調査 家計収支', 'Household spending'),
            ('景気動向指数', 'Leading index'), ('機械受注', 'Machinery orders'), ('商業動態統計', 'Retail sales'),
            ('第3次産業活動指数', 'Services activity'), ('国際収支', 'Current account')]

def _calendar(d, today):
    t = open(os.path.join(d, 'calendar', 'calendar'), encoding='utf-8', errors='replace').read()
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '|', t))
    t = re.sub(r'(\s*\|\s*)+', '|', t)
    seen, out = set(), []
    for m in re.finditer(r'(\d{4}-\d\d-\d\d) \d\d:\d\d\|[^|]*\|([^|]+)', t):
        day, title = m.group(1), m.group(2)
        if day < today: continue
        for key, lab in CAL_KEYS:
            if key in title and not (lab == 'CPI' and '東京' in title):
                if lab == 'GDP': lab = 'GDP, ' + ('second estimate' if '2次' in title else 'first estimate' if '1次' in title else 'revision')
                if lab not in seen: seen.add(lab); out.append((day, lab))
    return sorted(out)

def _mpm(d, today):
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', open(os.path.join(d, 'boj', 'mpm_schedule'), encoding='utf-8', errors='replace').read()))
    out = []
    for part in re.split(r'Table : (?=\d{4})', t)[1:]:
        y = part[:4]
        for m in re.finditer(r'(Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)\.? (\d{1,2}) \(\w+\.?\), (\d{1,2}) \(\w+\.?\)', part):
            mo = MON.index(m.group(1)[:3]) + 1
            day = f'{y}-{mo:02d}-{int(m.group(3)):02d}'
            if day >= today: out.append(day)
    return sorted(set(out))

def spark(vals, ref=None):
    """Tiny trend line: vals oldest first; ref draws a dotted reference level (e.g. the 2% target)."""
    v = [x for x in vals if x is not None]
    if len(v) < 3: return ''
    lo, hi = min(v + ([ref] if ref is not None else [])), max(v + ([ref] if ref is not None else []))
    hi = hi if hi > lo else lo + 1
    W, H, P = 100, 26, 3
    X = lambda i: P + i / (len(v) - 1) * (W - 2 * P)
    Y = lambda y: P + (hi - y) / (hi - lo) * (H - 2 * P)
    pts = ' '.join(f'{X(i):.1f},{Y(y):.1f}' for i, y in enumerate(v))
    r = f'<line x1="0" x2="{W}" y1="{Y(ref):.1f}" y2="{Y(ref):.1f}" class="sr"/>' if ref is not None else ''
    return (f'<svg class="spk" viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">{r}'
            f'<polyline points="{pts}" vector-effect="non-scaling-stroke"/><circle cx="{X(len(v) - 1):.1f}" cy="{Y(v[-1]):.1f}" r="2.2"/></svg>')

def render(d):
    S, FX, POL, JGB, NK, JOBS = load(d)
    E = lambda k: _try(_estat, d, k) or {}
    X = {k: E(k) for k in ['cpi_sa', 'cpi_core_sa', 'cpi_cc_sa', 'cpi_xfe_yy', 'hh_real_yy', 'emp', 'nonreg', 'tce_yy', 'sched_yy', 'sched_ft_yy',
                           'hours_ft_yy', 'ip', 'tert', 'mach', 'hstarts_saar', 'retail', 'hh_real_yy', 'ci_coin', 'ci_lead',
                           'bankrupt', 'gdp_defl', 'gdp_n_nsa', 'ca_q', 'goods_q', 'serv_q', 'prim_q', 'sec_q']}
    GDP = _try(_esri, d); TK = _try(_boj_q, d, 'tankan') or {}
    CG = _try(_boj, d, 'cgpi') or {}; SP = _try(_boj, d, 'sppi') or {}; RE = _try(_boj, d, 'reer') or {}
    US = _try(_ust, d) or {}
    today = str(date.today())
    CAL = _try(_calendar, d, today) or []; MPM = _try(_mpm, d, today) or []

    gq, gv = _last(S['gdp_r_ann']); um, uv = _last(S['ur']); wm, wv = _last(S['realw_yy'])
    cm, cv = _last(S['cpi_core_yy']); ccv = S['cpi_cc_yy'][cm]; hv = S['cpi_yy'][cm]
    jm, jv = _last(JOBS)
    jd = max(JGB); j = JGB[jd]; ystart = f'{int(jd[:4]) - 1}-12-31'; j_yb = _on_or_before(JGB, ystart)
    fd, fv = _last(FX); f_yb = _on_or_before(FX, ystart)
    nd, nv = _last(NK); n_yb = _on_or_before(NK, ystart)
    pd = max(POL); pv = POL[pd]
    steps = []
    for k in sorted(POL):
        if not steps or POL[k] != steps[-1][1]: steps.append((k, POL[k]))
    since = steps[-1][0]
    assert -20 < gv < 20 and 1 < uv < 8 and 0.5 < jv < 3 and -15 < wv < 15 and -5 < cv < 10
    assert 0 <= pv < 5 and 0 < j['10Y'] < 10 and 50 < fv < 300 and 1000 < nv < 1e6
    assert jd >= str(date.today() - timedelta(days=21)), f'JGB data stale ({jd})'

    # ---- helpers ----
    def m_ago(s, p, k): return s.get(_shift_m(p, -k))
    def q_shift(q, k): t = int(q[:4]) * 4 + int(q[-1]) - 1 - k; return f'{t // 4}Q{t % 4 + 1}'
    def ar(s, p, k):   # k-month change at an annual rate, from an index
        a = m_ago(s, p, k); return None if a is None else ((s[p] / a) ** (12 / k) - 1) * 100
    def yy(s, p, k=12):
        a = m_ago(s, p, k); return None if a is None else (s[p] / a - 1) * 100
    def n(x, dgt=1, sign=False, unit=''):
        if x is None: return '–'
        return (_sg(x, dgt) if sign else ('−' if x < 0 else '') + f'{abs(x):,.{dgt}f}') + unit
    def wk_ago(s, day):
        return _on_or_before(s, str(date.fromisoformat(day) - timedelta(days=7)))
    def j_on(day, k): v = _on_or_before({x: y[k] for x, y in JGB.items() if y[k] is not None}, day); return v
    def tbl(cols, rows, note=''):
        h = '<tr>' + ''.join(f'<th>{esc(c)}</th>' for c in cols) + '</tr>'
        for r in rows:
            if isinstance(r, str): h += f'<tr class="sh"><td colspan="{len(cols)}">{esc(r)}</td></tr>'; continue
            if r is None or all(v in ('–', None) for v in r[1:]): continue
            h += '<tr>' + ''.join(f'<td>{v}</td>' if i == 0 else f'<td>{esc(v)}</td>' for i, v in enumerate(r)) + '</tr>'
        return f'<div class="tw"><table class="vt">{h}</table></div>' + (f'<p class="tn">{note}</p>' if note else '')
    def tkq(q): return f'{["Mar", "Jun", "Sep", "Dec"][int(q[-1]) - 1]} {q[:4]}'

    # ---- key indicators ----
    pol_real = pv - ccv
    def lastn(sr, k): return [sr[x] for x in sorted(sr)][-k:]
    def weekly(sr, days=370):
        ks = [x for x in sorted(sr) if x >= str(date.fromisoformat(max(sr)) - timedelta(days=days))]
        return [sr[x] for x in ks[::5]] + [sr[ks[-1]]]
    J10 = {x: y['10Y'] for x, y in JGB.items() if y['10Y'] is not None}; J30 = {x: y['30Y'] for x, y in JGB.items() if y['30Y'] is not None}
    pol_m = [_on_or_before(POL, f'{_shift_m(pd[:7], -k)}-28') for k in range(23, -1, -1)]
    tiles = [
        ('Real GDP', f'{_sg(gv)}%', 'q/q ann.', _qlab(gq), '', '#gdp', spark(lastn(S['gdp_r_ann'], 12), 0)),
        ('Unemployment', f'{uv:.1f}%', '', _mlab(um), '', '#labor', spark(lastn(S['ur'], 24))),
        ('Jobs per applicant', f'{jv:.2f}', '', _mlab(jm), '', '#labor', spark(lastn(JOBS, 24))),
        ('Real wages', f'{_sg(wv)}%', 'y/y', _mlab(wm), '', '#wages', spark(lastn(S['realw_yy'], 24), 0)),
        ('Core CPI', f'{cv:.1f}%', 'y/y', _mlab(cm), 'less fresh food', '#inflation', spark(lastn(S['cpi_core_yy'], 24), 2)),
        ('Core-core CPI', f'{ccv:.1f}%', 'y/y', _mlab(cm), 'less fresh food & energy', '#inflation', spark(lastn(S['cpi_cc_yy'], 24), 2)),
        ('BOJ policy rate', f'{pv:.2f}%', '', f'since {_dlab(since, False)}', f'{len(steps) - 1} hikes since Aug 2024', '#boj', spark(pol_m)),
        ('10-year JGB', f'{j["10Y"]:.2f}%', '', _dlab(jd, False), f'{_sg((j["10Y"] - j_yb["10Y"]) * 100, 0)} bp YTD', '#boj', spark(weekly(J10))),
        ('30-year JGB', f'{j["30Y"]:.2f}%', '', _dlab(jd, False), f'{_sg((j["30Y"] - j_yb["30Y"]) * 100, 0)} bp YTD', '#boj', spark(weekly(J30))),
        ('USD/JPY', f'{fv:.1f}', '', _dlab(fd, False), f'{_sg((fv / f_yb - 1) * 100)}% YTD · up = weaker yen', '#boj', spark(weekly(FX))),
        ('Nikkei 225', f'{nv:,.0f}', '', _dlab(nd, False), f'{_sg((nv / n_yb - 1) * 100)}% YTD', '#boj', spark(weekly(NK))),
    ]
    tk_l = TK.get('TK99F1000601GCQ01000')
    if tk_l:
        tq, tv = _last(tk_l); tiles.append(('Tankan, large mfrs', f'{tv:+.0f}', '', f'{tkq(tq)} survey', 'business conditions', '#activity', spark(lastn(tk_l, 12), 0)))
    tile_html = ''.join(f'<a class="jt" href="{h}"><span class="l">{esc(a)}</span><span class="n">{esc(b)}{f"<small>{esc(c)}</small>" if c else ""}</span>'
                        f'{sp}<span class="p">{esc(p_)}</span>{f"<span class=c>{esc(e)}</span>" if e else ""}</a>' for a, b, c, p_, e, h, sp in tiles)

    # ---- coming up ----
    up = sorted(CAL[:7] + [(m, 'BOJ policy decision') for m in MPM[:1]])
    coming = ' · '.join(f'{esc(lab)} ({esc(_dlab(dd, False))})' for dd, lab in up)

    # ---- GDP ----
    gdp_rows, g4 = [], None
    if GDP:
        G, est = GDP; lq = max(G['GDP'])
        def qa(k): s = G[k]; p_ = q_shift(lq, 1); return ((s[lq] / s[p_]) ** 4 - 1) * 100 if p_ in s else None
        def q4(k): s = G[k]; p_ = q_shift(lq, 4); return (s[lq] / s[p_] - 1) * 100 if p_ in s else None
        g4 = q4('GDP'); pd4 = q4('Private demand'); pdq = qa('Private demand')
        gdp_rows = [[k if k != 'GDP' else '<b>Real GDP</b>', n(qa(k), sign=True), n(q4(k), sign=True)] for k in
                    ['GDP', 'Consumption', 'Business investment', 'Housing', 'Government consumption', 'Public investment', 'Exports', 'Imports']]
        gdp_rows += ['Other measures', ['Domestic demand', n(qa('Domestic demand'), sign=True), n(q4('Domestic demand'), sign=True)],
                     ['Private demand', n(pdq, sign=True), n(pd4, sign=True)]]
        dq, dv = _last(X['gdp_defl']) if X['gdp_defl'] else (None, None)
        if dq and q_shift(dq, 4) in X['gdp_defl']:
            gdp_rows.append(['GDP price deflator', '–', n((dv / X['gdp_defl'][q_shift(dq, 4)] - 1) * 100, sign=True)])
        gdp_note = f'Real, seasonally adjusted, through {_qlab(lq)} ({est} estimate). Cabinet Office (ESRI).'
    # ---- labor ----
    def lrow(lab, s, dgt=1, unit='', scale=1):
        if not s: return None
        p_, v = _last(s)
        f = lambda x: n(None if x is None else x * scale, dgt, unit=unit)
        return [lab + f' <span class="per">· {_mlab(p_)}</span>', f(v), f(m_ago(s, p_, 1)), f(m_ago(s, p_, 12))]
    lab_rows = [lrow('Unemployment rate', S['ur'], unit='%'), lrow('Jobs per applicant', JOBS, 2),
                lrow('Employed, millions', X['emp'], 2, scale=0.01), lrow('Non-regular share of employees', X['nonreg'], unit='%')]
    tke = TK.get('TK99F0000608GCQ00000')
    if tke:
        q_, v_ = _last(tke)
        lab_rows += ['Tankan employment conditions (negative = labor shortage)',
                     [f'All firms <span class="per">· {tkq(q_)}</span>', n(v_, 0), n(tke.get(q_shift(q_, 1)), 0), n(tke.get(q_shift(q_, 4)), 0)]]
    # ---- wages ----
    def wrow(lab, s):
        if not s: return None
        p_, v = _last(s); prev3 = [m_ago(s, p_, k) for k in (0, 1, 2)]
        avg3 = sum(prev3) / 3 if None not in prev3 else None
        return [lab + f' <span class="per">· {_mlab(p_)}</span>', n(v, sign=True), n(m_ago(s, p_, 1), sign=True), n(avg3, sign=True)]
    wage_rows = [wrow('Total cash earnings', X['tce_yy']), wrow('Base pay (scheduled earnings)', X['sched_yy']),
                 wrow('Base pay, full-time workers', X['sched_ft_yy']), wrow('<b>Real wages</b>', S['realw_yy']),
                 wrow('Hours worked, full-time', X['hours_ft_yy'])]
    # ---- inflation ----
    def irow(lab, sa, yyser):
        p_ = max(yyser)
        return [lab, n(ar(sa, p_, 3)) if sa and p_ in sa else '–', n(ar(sa, p_, 6)) if sa and p_ in sa else '–', n(yyser[p_])]
    inf_rows = [irow('CPI, all items', X['cpi_sa'], S['cpi_yy']), irow('Core CPI (less fresh food)', X['cpi_core_sa'], S['cpi_core_yy']),
                irow('<b>Core-core CPI</b> (less fresh food and energy)', X['cpi_cc_sa'], S['cpi_cc_yy'])]
    if X['cpi_xfe_yy']: inf_rows.append(['CPI less food and energy (U.S.-style)', '–', '–', n(X['cpi_xfe_yy'][max(X['cpi_xfe_yy'])])])
    pipe_rows = []
    def byy(lab, s):
        if not s: return None
        ks = sorted(s); p_ = ks[-1]; a = s.get(f'{int(p_[:4]) - 1}{p_[4:]}')
        return [lab + f' <span class="per">· {_mlab(p_)}</span>', n(None if a is None else (s[p_] / a - 1) * 100, 1, True, '%')]
    pipe_rows += [byy('Producer prices (CGPI)', CG.get('PRCG20_2200000000')), byy('Import prices, in yen', CG.get('PRCG20_2600000000')),
                  byy('Services producer prices', SP.get('PRCS20_5200000000'))]
    for code, lab in [('TK99F0000204HCQ00000', 'Firms expect, 1 year ahead'), ('TK99F0000205HCQ00000', 'Firms expect, 3 years ahead'),
                      ('TK99F0000206HCQ00000', 'Firms expect, 5 years ahead')]:
        if TK.get(code): q_, v_ = _last(TK[code]); pipe_rows.append([lab + f' <span class="per">· Tankan {tkq(q_)}</span>', n(v_) + '% a year'])
    # ---- BOJ & markets ----
    def mrow(lab, s, unit='%', dgt=2, pct=False):
        if not s: return None
        dd, v = _last(s); w, y0 = wk_ago(s, dd), _on_or_before(s, ystart)
        ch = (lambda a: n(None if a is None else (v / a - 1) * 100, 1, True, '%')) if pct else (lambda a: n(None if a is None else (v - a) * 100, 0, True, ' bp'))
        return [lab + f' <span class="per">· {_dlab(dd, False)}</span>', n(v, dgt) + unit, ch(w), ch(y0)]
    J = lambda k: {x: y[k] for x, y in JGB.items() if y[k] is not None}
    spread = {x: US[x] - J('10Y')[x] for x in US if x in J('10Y')}
    mk_rows = ['Rates', mrow('BOJ policy rate', POL), mrow('2-year JGB', J('2Y')), mrow('10-year JGB', J('10Y')), mrow('30-year JGB', J('30Y')),
               mrow('U.S. minus Japan, 10-year', spread, ' pt'),
               'Yen and stocks', mrow('USD/JPY (yen per dollar)', FX, '', 1, True), mrow('Nikkei 225', NK, '', 0, True)]
    reer = RE.get('FX180110002')
    if reer:
        rp, rv = _last(reer); ra = reer.get(f'{int(rp[:4]) - 1}{rp[4:]}')
        mk_rows.append([f'Real effective yen (2020 = 100) <span class="per">· {_mlab(rp)}</span>', f'{rv:.1f}', '–', n(None if ra is None else (rv / ra - 1) * 100, 1, True, '% y/y')])
    fed_line = (f'The policy rate is {pv:.2f}%, after {len(steps) - 1} hikes since August 2024. With core-core inflation at {ccv:.1f}%, the real policy rate is about {n(pol_real, 1)}%: '
                f'{"still below zero, so money is still cheap in real terms" if pol_real < 0 else "above zero, so borrowing now costs more than inflation"}.'
                + (f' Next decision: {_dlab(MPM[0])}.' if MPM else ''))
    # ---- activity ----
    def arow(lab, s, kind='idx', dgt=1, scale=1, unit=''):
        if not s: return None
        p_, v = _last(s); a1, a12 = m_ago(s, p_, 1), m_ago(s, p_, 12)
        chg = lambda a: n(None if a is None else (v / a - 1) * 100, 1, True, '%')
        return [lab + f' <span class="per">· {_mlab(p_)}</span>', n(v * scale, dgt, unit=unit), chg(a1) if kind != 'nsa' else '–', chg(a12)]
    act_rows = ['Output', arow('Industrial production (2020 = 100)', X['ip']), arow('Services activity (2021 = 100)', X['tert']),
                arow('Core machinery orders, ¥ billion', X['mach'], dgt=0, scale=0.001),
                arow('Housing starts, thousands at an annual rate', X['hstarts_saar'], dgt=0, scale=0.001),
                'Spending', arow('Retail sales, ¥ trillion', X['retail'], 'nsa', 2, 0.001),
                (None if not X['hh_real_yy'] else [f'Household spending, real <span class="per">· {_mlab(max(X["hh_real_yy"]))}</span>', '–', '–', n(X['hh_real_yy'][max(X['hh_real_yy'])], 1, True, '%')]),
                'Cycle', arow('Coincident index', X['ci_coin'], 'nsa'), arow('Leading index', X['ci_lead'], 'nsa'),
                arow('Bankruptcies', X['bankrupt'], 'nsa', 0)]
    tk_rows = []
    for code, fc, lab in [('TK99F1000601GCQ01000', 'TK99F1000601GCQ11000', 'Large manufacturers'), ('TK99F2000601GCQ01000', 'TK99F2000601GCQ11000', 'Large non-manufacturers'),
                          ('TK99F1000601GCQ03000', 'TK99F1000601GCQ13000', 'Small manufacturers'), ('TK99F2000601GCQ03000', 'TK99F2000601GCQ13000', 'Small non-manufacturers')]:
        if TK.get(code):
            q_, v_ = _last(TK[code]); f_ = (TK.get(fc) or {}).get(q_shift(q_, -1))
            tk_rows.append([lab, f'{v_:+.0f}', n(TK[code].get(q_shift(q_, 1)), 0, True), n(TK[code].get(q_shift(q_, 4)), 0, True), n(f_, 0, True)])
    tk_last = _last(TK['TK99F1000601GCQ01000'])[0] if TK.get('TK99F1000601GCQ01000') else None
    # ---- current account, % of GDP over four quarters ----
    ca_rows = []
    if X['ca_q'] and X['gdp_n_nsa']:
        lq = max(X['ca_q'])
        def share(k, q):
            s = X[k]; qs = [q_shift(q, i) for i in range(4)]
            if any(x not in s or x not in X['gdp_n_nsa'] for x in qs): return None
            return sum(s[x] for x in qs) * 0.1 / sum(X['gdp_n_nsa'][x] for x in qs) * 100   # 100 million yen -> billions
        for k, lab in [('goods_q', 'Goods trade'), ('serv_q', 'Services trade'), ('prim_q', 'Investment income'), ('sec_q', 'Transfers'), ('ca_q', '<b>Current account</b>')]:
            a, b = share(k, lq), share(k, q_shift(lq, 4))
            ca_rows.append([lab, n(a, 1, True, '%'), n(b, 1, True, '%')])
        ca_note = f'Four quarters to {_qlab(lq)}, as a share of nominal GDP. Ministry of Finance and Bank of Japan, via the Statistics Dashboard.'

    # ---- four questions ----
    cc3 = ar(X['cpi_cc_sa'], cm, 3) if X['cpi_cc_sa'] and cm in X['cpi_cc_sa'] else None
    sft = X['sched_ft_yy']; sfp = max(sft) if sft else None
    qs = [
        ('Is inflation settling at 2%?', [('Core-core CPI, past 12 months', f'{ccv:.1f}%'), ('Recent pace (3-month, annualized)', n(cc3, unit='%'))],
         'The BOJ wants 2% inflation that sustains itself. Core-core leaves out fresh food and energy, so it is the cleanest read on the trend. The two numbers say where it has been and where it is heading.', '#inflation', 'Inflation'),
        ('Are wages beating prices?', [('Real wages, past 12 months', f'{_sg(wv)}%'), ('Base pay, full-time workers', n(sft[sfp] if sft else None, sign=True, unit='%'))],
         'The BOJ needs pay to rise faster than prices so that households can keep spending. Base pay is the part of a raise that lasts; bonuses and overtime come and go.', '#wages', 'Wages'),
        ('Is the economy growing?', [('Real GDP, last quarter (annualized)', f'{_sg(gv)}%'), ('Past four quarters', n(g4, sign=True, unit='%'))],
         'One quarter is noisy and often revised. The four-quarter change is the steadier read on whether output is rising.', '#gdp', 'GDP'),
        ('Is money still cheap?', [('BOJ policy rate', f'{pv:.2f}%'), ('Less core-core inflation', f'{n(pol_real)}%'), ('10-year JGB, this year', f'{_sg((j["10Y"] - j_yb["10Y"]) * 100, 0)} bp')],
         'Subtract inflation from the policy rate to get the real rate. Below zero, borrowing is still cheap after inflation, even after the hikes.', '#boj', 'BOJ and markets'),
    ]
    q_html = ''.join(f'<div class="q"><h3>{esc(t)}</h3><dl>' + ''.join(f'<dt>{esc(a)}</dt><dd>{esc(b)}</dd>' for a, b in rows) +
                     f'</dl><p>{esc(txt)}</p><a href="{h}">{esc(lk)} →</a></div>' for t, rows, txt, h, lk in qs)

    # ---- charts ----
    def mx(p): return int(p[:4]) + (int(p[5:7]) - 1) / 12
    def dx(p): return int(p[:4]) + (date.fromisoformat(p).timetuple().tm_yday - 1) / 365
    c1 = chart([('Core CPI', 'var(--g2)', [(mx(p), v) for p, v in sorted(S['cpi_core_yy'].items()) if p >= '2019-01'], False),
                ('Core-core CPI', 'var(--red)', [(mx(p), v) for p, v in sorted(S['cpi_cc_yy'].items()) if p >= '2019-01'], False)],
               lambda t: f'{t:g}%', 'Inflation, % change on a year earlier (band: the 2% target)', zero=0, band=(1.9, 2.1))
    jkeys = [k for k in sorted(JGB) if k >= f'{int(jd[:4]) - 1}-01-01']
    c2 = chart([('30-year JGB', 'var(--g2)', [(dx(k), JGB[k]['30Y']) for k in jkeys if JGB[k]['30Y'] is not None], False),
                ('10-year JGB', 'var(--ink)', [(dx(k), JGB[k]['10Y']) for k in jkeys if JGB[k]['10Y'] is not None], False),
                ('BOJ policy rate', 'var(--red)', [(dx(jkeys[0]), _on_or_before(POL, jkeys[0]))] + [(dx(k), v) for k, v in steps if k > jkeys[0]], True)],
               lambda t: f'{t:g}%', 'Interest rates, %', x0=dx(jkeys[0]))
    gpts = [(int(q[:4]) + (int(q[-1]) - 1) / 4, v) for q, v in sorted(S['gdp_r_ann'].items()) if q >= '2022Q1']
    c3 = chart([('Real GDP growth, annualized', 'var(--red)', gpts, False)], lambda t: f'{t:g}%', 'Real GDP, % change on the previous quarter at an annual rate', zero=0)
    wpts = [(mx(p), v) for p, v in sorted(S['realw_yy'].items()) if p >= '2019-01']
    c4 = chart([('Real wages', 'var(--red)', wpts, False)] + ([('Base pay, full-time', 'var(--ink)', [(mx(p), v) for p, v in sorted(sft.items()) if p >= '2019-01'], False)] if sft else []),
               lambda t: f'{t:g}%', 'Wages, % change on a year earlier', zero=0)

    gw = 'shrank' if gv <= -1 else 'stalled' if gv < 1 else 'grew'
    gpart = f'Growth {gw} last quarter ({_sg(gv)}% annualized' + (f', {_sg(g4)}% over the year)' if g4 is not None else ')')
    ipart = (f'inflation is near the 2% target ({ccv:.1f}% core-core)' if abs(ccv - 2) <= 0.5 else
             f'inflation is above the 2% target ({ccv:.1f}% core-core)' if ccv > 2 else f'inflation is below the 2% target ({ccv:.1f}% core-core)')
    wpart = f'pay is beating prices (real wages {_sg(wv)}%)' if wv > 0 else f'pay is trailing prices (real wages {_sg(wv)}%)'
    bpart = (f'and money is still cheap after inflation (real policy rate {n(pol_real)}%).' if pol_real < 0 else
             f'and the BOJ has moved above inflation (real policy rate {_sg(pol_real)}%).')
    short = f'{gpart}, {ipart}, {wpart}, {bpart}'
    as_of = _dlab(today)
    try:
        stj = json.load(open(os.path.join(os.path.dirname(os.path.normpath(d)), 'status.json')))
        fetched = _dlab(stj['run_date_jst'])
        stale_note = (' Not updated in the latest fetch: ' + ', '.join(stj['stale_sources']) + '.') if stj.get('stale_sources') else ''
    except Exception:
        fetched, stale_note = as_of, ''
    nav = ' · '.join(f'<a href="#{a}">{b}</a>' for a, b in [('gdp', 'GDP'), ('labor', 'Labor'), ('wages', 'Wages'), ('inflation', 'Inflation'),
                                                              ('boj', 'BOJ & markets'), ('activity', 'Activity'), ('external', 'Current account')])
    sec = lambda i, t, inner: f'<section class="js" id="{i}"><h2>{esc(t)} <a class="pil" href="#{i}" aria-label="Link to this section">¶</a></h2>{inner}</section>'
    body = JP_CSS + f"""<main class="wrap jp">
<header class="jh"><span class="k">The Big Economies · <a href="/g20/" style="color:inherit">overview</a> · 日本経済</span><h1>Japan in depth</h1>
<p class="lede">A running read on the health of Japan's economy, on one page, refreshed every day from the official sources.</p>
<p class="short"><b>The short version.</b> {esc(short)}</p>
<p class="asof">Data fetched {esc(fetched)}{esc(stale_note)} · <span class="jnav">{nav}</span></p></header>
<section class="js" id="key"><h2>Key indicators <a class="pil" href="#key">¶</a></h2><div class="jgrid">{tile_html}</div>
{f'<p class="up"><b>Coming up:</b> {coming}</p>' if coming else ''}</section>
<section class="js" id="four"><h2>Japan's economy in four questions <a class="pil" href="#four">¶</a></h2><div class="qs">{q_html}</div></section>
{sec('gdp', 'GDP', f'<div class="two">{c3}<div>{tbl(["Component", "Last quarter (ann.)", "Four quarters"], gdp_rows, gdp_note) if gdp_rows else ""}</div></div>')}
{sec('labor', 'Labor market', tbl(['Measure', 'Latest', 'Month before', 'Year before'], lab_rows, 'Statistics Bureau (Labour Force Survey); MHLW via JILPT (jobs per applicant); Bank of Japan (Tankan, quarterly: the columns are the latest survey, the one before and a year before).'))}
{sec('wages', 'Wages', f'<div class="two">{c4}<div>{tbl(["% change on a year earlier", "Latest", "Month before", "3-month average"], wage_rows, "MHLW Monthly Labour Survey, firms with 5 or more employees. Real wages deflate total cash earnings by consumer prices.")}</div></div>')}
{sec('inflation', 'Inflation', f'<div class="two">{c1}<div>{tbl(["Consumer prices, %", "3-mo ann.", "6-mo ann.", "12-mo"], inf_rows, "Statistics Bureau. Short-run rates come from the seasonally adjusted indexes, which are published to one decimal, so a one-month rate would mostly be rounding and is left out.")}'
             f'{tbl(["Pipeline and expectations", "Latest"], pipe_rows, "Bank of Japan: producer, import and services prices (12-month change); firms&#39; expected inflation from the Tankan.")}</div></div>')}
{sec('boj', 'Bank of Japan and markets', f'<p class="lead">{esc(fed_line)}</p><div class="two">{c2}<div>{tbl(["Market", "Latest", "1 week", "This year"], mk_rows, "Policy rate read from the BOJ basic loan rate less 0.25 point. JGB yields: Ministry of Finance. U.S. 10-year: U.S. Treasury. USD/JPY: BOJ, Tokyo 5 pm. Nikkei 225: Nikkei Inc. Real effective yen: BOJ; lower means a cheaper yen.")}</div></div>')}
{sec('activity', 'Activity and business mood', tbl(['Measure', 'Latest', '1 month', '12 months'], act_rows, 'Changes are percent. Statistics Dashboard: METI (production, services, retail), Cabinet Office (machinery orders, business-cycle indexes), MLIT (housing), MIC (household spending), Tokyo Shoko Research (bankruptcies). Retail sales, the cycle indexes and bankruptcies are not seasonally adjusted, so only the 12-month change is shown.')
                + (tbl(['Tankan business conditions (good minus bad, % of firms)', 'Latest', 'Survey before', 'Year before', 'Next quarter, expected'], tk_rows, f'Bank of Japan Tankan, {tkq(tk_last)} survey. Positive means more firms say conditions are good than bad.') if tk_rows else ''))}
{sec('external', 'Current account', tbl(['% of GDP', 'Latest', 'A year before'], ca_rows, ca_note) if ca_rows else '')}
<div class="credit"><b>Credit where it's due.</b> This page is a Japan version of Jason's <a href="https://econvitals.org/">Econvitals</a>, the U.S. original; its structure, from the key indicators to the four questions and the section tables, follows his. Built by Tyler Horn with Claude.<br>
<span class="src">Every number comes straight from the official files, fetched every morning; nothing is typed by hand, and if a source looks wrong the page keeps last week's numbers. Sources: Statistics Bureau, Cabinet Office (ESRI), MHLW, METI, MLIT and the Ministry of Finance via the Statistics Dashboard and their own sites; Bank of Japan; JILPT; Nikkei Inc.; U.S. Treasury.</span></div>
</main>"""
    return body, as_of

JP_CSS = """<style>
.jp{padding-top:clamp(34px,6vw,72px);padding-bottom:64px;--g2:#9b958a;--g3:#cfc9bd}
@media (prefers-color-scheme:dark){.jp{--g2:#7d776d;--g3:#45413a}}
.jh h1{font-size:clamp(2.4rem,6.4vw,3.6rem);line-height:1.02;margin:8px 0 10px;font-weight:600}
.jh .lede{color:var(--mut);font-style:italic;max-width:60ch;margin:0 0 8px}
.jh .asof{font-size:15px;color:var(--mut);margin:0}
.jnav a{color:var(--ink);text-decoration:none;font-variant-caps:all-small-caps;letter-spacing:.06em;font-size:16px}.jnav a:hover{color:var(--red)}
.js{margin-top:clamp(36px,5vw,52px)}
.js>h2{font:600 1.35rem/1.2 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.06em;border-bottom:1px solid var(--ink);padding-bottom:6px;margin:0 0 16px}
.pil{color:var(--line);text-decoration:none;font-size:.8em;margin-left:4px}.js>h2:hover .pil{color:var(--red)}
.jgrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--line);border-left:1px solid var(--line)}
.jt{display:grid;gap:1px;align-content:start;padding:12px 14px 14px;border-bottom:1px solid var(--line);border-right:1px solid var(--line);text-decoration:none;color:var(--ink)}
a.jt:hover{background:var(--soft);color:var(--ink)}
.spk{display:block;width:100%;height:26px;margin:4px 0 2px}.spk polyline{fill:none;stroke:var(--red);stroke-width:1.6}.spk circle{fill:var(--red)}.spk .sr{stroke:var(--mut);stroke-width:1;stroke-dasharray:2 3;vector-effect:non-scaling-stroke}
.short{font-size:clamp(1.05rem,2.4vw,1.2rem);line-height:1.55;max-width:62ch;margin:14px 0 12px;padding:12px 16px;border-left:3px solid var(--red);background:var(--soft)}
.short b{font-weight:600}
.jt .l{font:600 13px/1.3 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.09em;color:var(--mut)}
.jt .n{font:600 clamp(1.5rem,3.4vw,1.9rem)/1.15 var(--serif);font-variant-numeric:lining-nums;white-space:nowrap}
.jt .n small{font-size:.5em;font-weight:400;margin-left:4px;color:var(--mut)}
.jt .p{font:400 12.5px/1.4 var(--mono);color:var(--mut)}.jt .c{font-size:14px;font-style:italic;color:var(--mut)}
@media (max-width:820px){.jgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.up{font-size:15.5px;margin:12px 0 0;color:var(--mut)}.up b{color:var(--ink);font-weight:600}
.qs{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media (max-width:720px){.qs{grid-template-columns:1fr}}
.q{border:1px solid var(--line);padding:16px 18px;background:var(--bg)}
.q h3{font:600 1.15rem/1.25 var(--serif);margin:0 0 10px}
.q dl{margin:0 0 10px;display:grid;grid-template-columns:1fr auto;gap:2px 12px}
.q dt{color:var(--mut);font-size:15.5px}.q dd{margin:0;font:600 17px/1.5 var(--serif);font-variant-numeric:lining-nums tabular-nums;text-align:right}
.q p{font-size:15px;color:var(--mut);margin:0 0 8px;font-style:italic}
.q a{font-size:15px;color:var(--red);text-decoration:none}
.two{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:28px;align-items:start}
@media (max-width:860px){.two{grid-template-columns:1fr}}
.lead{margin:0 0 16px;max-width:68ch}
.tw{overflow-x:auto}
.vt{width:100%;border-collapse:collapse;font-size:15.5px;margin:0}
.vt th{font:600 13.5px/1.3 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.07em;color:var(--mut);text-align:right;padding:6px 0 6px 12px;border-bottom:1px solid var(--ink);vertical-align:bottom}
.vt th:first-child,.vt td:first-child{text-align:left;padding-left:0}
.vt td{padding:6px 0 6px 12px;border-bottom:1px dotted var(--line);text-align:right;font-variant-numeric:lining-nums tabular-nums;white-space:nowrap}
.vt td:first-child{white-space:normal}
.vt .per{color:var(--mut);font:400 12px var(--mono);white-space:nowrap}
.vt tr.sh td{font:600 13.5px/1.3 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.08em;color:var(--red);padding-top:14px;border-bottom:0;text-align:left}
.tn{font-size:13.5px;color:var(--mut);font-style:italic;margin:8px 0 18px;line-height:1.5}
.jc{margin:0;border-top:1px solid var(--ink);padding-top:10px}
.jc figcaption{font:600 1.02rem/1.3 var(--serif)}
.jc .lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:14px;color:var(--mut);margin:6px 0 4px}
.jc .lg i{display:inline-block;width:14px;height:3px;margin-right:6px;vertical-align:middle}
.jc svg{display:block;width:100%;height:auto}
.jc text{font:22px var(--mono);fill:var(--mut)}
.jc .gl{stroke:var(--line)}.jc .zl{stroke:var(--mut);stroke-width:1}.jc .band{fill:var(--red);opacity:.12}
.credit{margin-top:44px;padding:18px 20px;background:var(--soft);border:1px solid var(--line);font-size:16px;line-height:1.6}
.credit a{color:var(--red)}.credit .src{display:block;color:var(--mut);font-size:14px;margin-top:6px}
</style>"""
