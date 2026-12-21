"""GACC monthly goods trade. Values are [exports, imports] in USD billions, unadjusted.

The 1B bulletin revises both the current and previous year. Every observation
after "through" is preliminary. A February flash may be the year's first
release. Derive January only from its explicit Jan–Feb and February columns,
and retire that calculation as soon as the monthly bulletin reports January.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date
from decimal import Decimal
import html
import json
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = "http://english.customs.gov.cn/statics/report/"
BULLETIN = ROOT + "monthly.html"
FLASH = ROOT + "preliminary.html"
GDP = "https://www.imf.org/external/datamapper/api/v1/NGDPD"
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
JAN_METHOD = ("January equals the January–February total less February in the same "
              "preliminary USD release. Both flows are rounded to $10 million.")


def get(url):
    if urlsplit(url).hostname not in ("english.customs.gov.cn", "www.imf.org", "comtradeapi.un.org"):
        raise ValueError("Unexpected source")
    headers = {} if url == GDP else {"User-Agent": "Mozilla/5.0 (theimbalance.net; economic data)"}
    with urlopen(Request(url, headers=headers), timeout=22) as r:
        return r.read(3_000_000).decode("utf-8-sig")


def clean(cell):
    return ' '.join(html.unescape(re.sub('<.*?>', '', cell, flags=re.S)).split())


def tables(s):
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.I | re.S):
        yield [clean(v) for v in re.findall('<t[hd][^>]*>(.*?)</t[hd]>', r, re.S | re.I)]


def _releases(s, early):
    """Use the linked month names. Placeholders for unpublished months have no href."""
    output = {}
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S | re.I):
        title = clean(r).lower()
        matches = ('total export & import values (in usd)' in title if early else
                   'summary of imports and exports' in title and 'monthly' in title and 'usd' in title)
        if not matches:
            continue
        for url, label in re.findall(r'<a\b[^>]*\bhref\s*=\s*["\']?([^\s"\'>]+)[^>]*>(.*?)</a>', r, re.I | re.S):
            u = urljoin(ROOT, url)
            loc = urlsplit(u)
            if (loc.scheme not in ('http', 'https') or loc.hostname != "english.customs.gov.cn"
                    or not loc.path.lower().endswith(".html")):
                continue
            month = MONTHS.index(clean(label)[:3].lower()) + 1
            if month in output and output[month] != u:
                raise ValueError("Ambiguous USD release")
            output[month] = u
    return sorted(output.items())


def links(s, early):
    output = [u for _, u in _releases(s, early)]
    if not output:
        raise ValueError("No USD release")
    return output


def _values(cells, early):
    """Keep the publisher's units until all rounding checks and subtraction are done."""
    numbers = []
    for cell in cells:
        text = cell.replace('−', '-')
        if not re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?', text):
            raise ValueError("Unusable USD value")
        numbers.append(Decimal(text.replace(',', '')))
    total, exports, imports, balance = numbers
    tolerance = Decimal('0.1') if early else Decimal(1)
    if (abs(exports - imports - balance) > tolerance or
            abs(exports + imports - total) > tolerance):
        raise ValueError("Trade total or balance inconsistent")
    return exports, imports


def _pair(values, scale):
    pair = [float(v / scale) for v in values]
    if len(pair) != 2 or not all(10 < v < 2000 for v in pair):
        raise ValueError("Invalid monthly USD levels")
    return pair


def _flash(t, title):
    if len(t) < 3 or not re.search(r'\busd 100 million\b', title) or "total export" not in title:
        raise ValueError("Invalid preliminary release or unit")
    match = re.search(r'\b([a-z]{3})[a-z]*\.?\s+(20\d\d)\b', title)
    if not match:
        raise ValueError("Flash month not given")
    year = match[2]
    month = MONTHS.index(match[1]) + 1
    # Do not assign a combined holiday-period figure to a single month.
    headers = [v.lower().replace(' ', '') for v in t[2]]
    if headers[:2] != ['item', str(month)]:
        raise ValueError("Missing or inconsistent flash month column")
    labels = ('total export & import', 'total export', 'total import', 'export-import balance')
    rows = []
    for label in labels:
        found = [row for row in t if row and row[0].lower() == label]
        if len(found) != 1 or len(found[0]) < 2:
            raise ValueError("Missing or duplicate flash row: " + label)
        rows.append(found[0])
    current = _values([r[1] for r in rows], True)
    result = {}
    if month == 2 and headers[2:3] == ['1-to-2']:
        if any(len(row) < 3 for row in rows):
            raise ValueError("Incomplete January–February totals")
        combined = _values([r[2] for r in rows], True)
        result[year + '-01'] = _pair([a - b for a, b in zip(combined, current)], 10)
    result[f'{year}-{month:02}'] = _pair(current, 10)
    return result


def parse(s, early=False):
    t = list(tables(s))
    title = ' '.join(' '.join(row) for row in t[:3]).lower()
    if early:
        return _flash(t, title)
    if len(t) < 3 or not re.search(r'us\$\s*million\b', title) or 'monthly' not in title:
        raise ValueError("Invalid monthly unit")
    if [v.lower() for v in t[2][:5]] != ['year&month', 'total', 'export', 'import', 'balance']:
        raise ValueError("Unexpected monthly columns")
    result = {}
    for row in t:
        if not row or not re.fullmatch(r'20\d\d\.(?:0[1-9]|1[012])', row[0]):
            continue
        if len(row) >= 5 and all(v in ('', '-') for v in row[1:5]):
            continue
        period = row[0].replace('.', '-')
        if period in result:
            raise ValueError("Duplicate month " + period)
        result[period] = _pair(_values(row[1:5], False), 1000)
    if len(result) < 12:
        raise ValueError("No usable customs history")
    # Release 1B covers last January through the issue month. Never silently
    # fill a missing revision with the earlier vintage from the cache.
    latest = max(result)
    year, month = map(int, latest.split('-'))
    expected = {f'{year-1+i//12}-{1+i%12:02}' for i in range(12+month)}
    if result.keys() != expected:
        raise ValueError("Incomplete two-year monthly bulletin")
    return result


def validate(out):
    keys = sorted(out['rows'])
    if out['unit'] != 'USD billions' or not keys or keys[0] != '2017-01':
        raise ValueError("Invalid units or incomplete customs history")
    today = date.today().isoformat()[:7]
    for i, k in enumerate(keys):
        if k != f"{2017+i//12}-{1+i%12:02}" or k >= today:
            raise ValueError("Gap or unfinished month in customs series " + k)
        row = out['rows'][k]
        if len(row) != 2 or not all(10 < v < 2000 for v in row):
            raise ValueError("Invalid USD levels")
    through = out['through']
    if through not in out['rows']:
        raise ValueError("Bulletin cutoff missing from history")
    interim = [key for key in keys if key > through]
    if out['preliminary'] != (interim[-1] if interim else None):
        raise ValueError("Inconsistent preliminary release")
    derived = out.get('derived', {})
    if len(interim) == 2 and interim[0].endswith('-01'):
        if set(derived) != {interim[0]} or not derived[interim[0]]:
            raise ValueError("Missing January derivation")
    elif len(interim) > 1 or derived:
        raise ValueError("Unexpected preliminary history")
    return out


def gdp(s):
    data = json.loads(s)["values"]["NGDPD"]
    result = {k: [v, data['WEOWORLD'][k]] for k, v in data['CHN'].items()
              if '1992' <= k <= str(date.today().year) and k in data['WEOWORLD']}
    if '2019' not in result or not all(300 < a < b < 1_000_000 for a, b in result.values()):
        raise ValueError("Invalid IMF GDP levels")
    return result


def merge(out, rows, url, early=False):
    latest = max(rows)
    if early:
        if latest <= out['through'] or latest < max(out['rows']):
            return
        rows = {k: v for k, v in rows.items() if k > out['through']}
        if len(rows) == 2 and latest.endswith('-02'):
            jan = min(rows)
            out['derived'] = {jan: JAN_METHOD}
            out['sources'][jan] = url
        out['preliminary'] = latest
    else:
        if latest < out['through']:
            return
        if out.get('preliminary') and latest >= out['preliminary']:
            # A later 1B may leapfrog the preliminary December release.
            # Its URL must not masquerade as a reviewed December bulletin.
            out['sources'].pop(out['preliminary'], None)
            out['preliminary'] = None
        for key in out.get('derived', {}):
            if key in rows:
                out['sources'][key] = url
                out.pop('derived')
        out['through'] = latest
    out['rows'].update(rows)
    out['sources'][latest] = url


def _read_release(index, early):
    releases = _releases(get(index), early)
    # During the January rollover the new year's index may have no links.
    year = date.today().year - 1
    if not releases and date.today().month <= 3:
        releases = _releases(get(index.removesuffix('.html') + str(year) + '.html'), early)
    if not releases:
        raise ValueError("No USD release")
    month, url = releases[-1]
    rows = parse(get(url), early)
    if int(max(rows)[-2:]) != month:
        raise ValueError("Index month differs from the release")
    return rows, url


def _december(year):
    index = ROOT + f'monthly{year}.html'
    releases = dict(_releases(get(index), False))
    if 12 not in releases:
        raise ValueError(f"No December bulletin for {year}")
    url = releases[12]
    rows = parse(get(url))
    if max(rows) != f'{year}-12':
        raise ValueError(f"Incorrect December bulletin for {year}")
    return year, url, rows


def revise_history(old, *, full=False):
    """Apply the last published 1B revision of each completed historical year.

    December Y includes revised monthly figures for Y−1. Use only those
    twelve months, since the Y observations have since been revised elsewhere.
    Supply full=True to recheck even the December releases already on file.
    """
    out = deepcopy(old)
    active_year = int(out['through'][:4])
    needed = [y for y in range(2018, active_year)
              if full or f'{y}-12' not in out['sources']]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for year, url, rows in pool.map(_december, needed):
            for key, pair in rows.items():
                if key.startswith(f'{year - 1}-'):
                    out['rows'][key] = pair
            out['sources'][f'{year}-12'] = url
    out['sources'] = {key: url for key, url in sorted(out['sources'].items())
                      if key.endswith('-12') or int(key[:4]) >= active_year}
    return validate(out)


def annual_url(year):
    revision='S3' if int(year)<2007 else 'S4'
    return (f'https://comtradeapi.un.org/public/v1/preview/C/A/{revision}?period={year}'
            '&reporterCode=156&cmdCode=5,6,7,8,9,68,TOTAL&flowCode=X,M&partnerCode=0')


def annual_values(text, year):
    """UN Comtrade, China as reporter. Keep totals and every component for replication."""
    query=json.loads(text)
    if query.get('error') or query.get('count')!=len(query['data']):
        raise ValueError('Invalid UN Comtrade response')
    if not query['data']:return None
    expected='S3' if int(year)<2007 else 'S4'
    output={k:[None,None] for k in ('5','6','7','8','9','68','TOTAL')}
    for observation in query['data']:
        r=observation
        if not (r['reporterCode']==156 and r['freqCode']=='A' and r['period']==str(year)
                and r['partnerCode']==r['partner2Code']==r['motCode']==0 and r['customsCode']=='C00'
                and r['classificationSearchCode']==expected and r['flowCode'] in ('X','M')):
            raise ValueError('Unexpected Comtrade coverage')
        t=output[r['cmdCode']]
        index=0 if r['flowCode']=='X' else 1
        if t[index] is not None or not 0<=r['primaryValue']<20e12:raise ValueError('Bad merchandise value')
        t[index]=r['primaryValue']/1e9
    if not all(None not in r for r in output.values()):raise ValueError('Incomplete Comtrade sections')
    for j in (0,1):
        if output['68'][j]>output['6'][j] or sum(output[k][j] for k in '56789')>output['TOTAL'][j]+.001:
            raise ValueError('Annual trade sections exceed total')
    return output


def annual_update(out):
    if not out.get('structural'):return
    # Never extrapolate from an incomplete year. Collect new calendar years in sequence.
    year=str(int(max(out['structural']))+1)
    if int(year)>=date.today().year or year not in out['gdp']:return
    try:
        obs=annual_values(get(annual_url(year)),year)
        if obs:
            out['structural'][year]=obs
    except Exception as exc:
        print('::warning::UN Comtrade calendar year', year, str(exc)[:130])



def update(old):
    out = deepcopy(old)
    successes = 0
    for flag, index in [(False, BULLETIN), (True, FLASH)]:
        try:
            # GACC can revise a release in place. The URL is not a vintage ID.
            rows, url = _read_release(index, flag)
            candidate = deepcopy(out)
            merge(candidate, rows, url, flag)
            out = validate(candidate)
            successes += 1
        except Exception as exc:
            print("::warning::China Customs", index, str(exc)[:160])
    if not successes:
        raise ValueError("Both customs releases unavailable")
    # If a scheduled run missed the December bulletin before rollover, the
    # next year's releases cannot recover the older half of that two-year window.
    previous_december = f"{int(out['through'][:4])-1}-12"
    if previous_december not in out['sources']:
        try:
            out = revise_history(out)
        except Exception as exc:
            print("::warning::China Customs historical revisions", str(exc)[:150])
    try:
        out['gdp'].update(gdp(get(GDP)))
    except Exception as exc:
        print("::warning::IMF nominal GDP", str(exc)[:150])
    annual_update(out)
    out['checked'] = date.today().isoformat()
    return validate(out)
