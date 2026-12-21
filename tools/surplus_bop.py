"""China SAFE BPM6 quarterly flows, USD billions. Python standard library only.

Prefer the revised quarterly workbook. Add only the following quarter, when
SAFE posts its preliminary table. Do not extend preliminary values into months.
"""
import html
import io
import json
import math
import re
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = 'https://www.safe.gov.cn'
SOURCE = BASE + '/en/2019/0329/1496.html'
INDEX = BASE + '/en/DataInterpretation/index.html'
LABELS = {
    'current': '1currentaccount', 'goods': '1aagoods', 'services': '1abservices',
    'travel': '1ab4travel', 'transport': '1ab3transport',
    'primary': '1bprimaryincome', 'secondary': '1csecondaryincome',
}
FLOWS = {
    'goods': ('exports', 'imports'),
    'services': ('service_exports', 'service_imports'),
    'travel': ('travel_receipts', 'travel_spending'),
}


def require(ok, msg):
    if not ok:
        raise ValueError('SAFE BOP: ' + msg)


def get(url):
    with urllib.request.urlopen(url, timeout=22) as r:
        data = r.read(5_000_001)
    require(0 < len(data) <= 5_000_000, 'invalid response length')
    return data


def norm(text):
    return re.sub('[^a-z0-9]', '', str(text).lower())


def clean(text):
    return ' '.join(html.unescape(re.sub('<[^>]*>', '', text)).split())


def pubdate(page):
    match = re.search(r'<meta name="PubDate" content="(\d{4}-\d{2}-\d{2})"', page, re.I)
    require(match, 'no release date')
    return match[1]


def next_period(key):
    y, q = map(int, key.split('-Q'))
    return f'{y+int(q == 4)}-Q{q%4+1}'


def validate(row):
    # USD 100 million tables round independently. Published line totals
    # remain authoritative even if the displayed components differ slightly.
    tol = .251 if row['preliminary'] else .00001
    for key, (credit, debit) in FLOWS.items():
        require(row[credit] > 0 and row[debit] > 0, 'unexpected credit/debit signs')
        require(abs(row[credit]-row[debit]-row[key]) <= tol, 'invalid ' + key)
    require(abs(row['current']-sum(row[k] for k in ('goods','services','primary','secondary'))) <= tol,
            'current account does not reconcile')
    require(5 < row['exports'] < 5000, 'check USD scale')


def extract(names, cells, preliminary=False):
    def amount(i):
        v = float(str(cells[i]).replace(',', '').replace('−', '-')) / 10
        require(math.isfinite(v), 'missing observation')
        return round(v, 6)
    row = {'preliminary':preliminary}
    for key, label in LABELS.items():
        i = names.index(label)
        row[key] = amount(i)
        if key in FLOWS:
            require(names[i+1:i+3] == ['credit','debit'], 'unexpected row ordering')
            credit, debit = FLOWS[key]
            row[credit], row[debit] = amount(i+1), -amount(i+2)
    validate(row)
    return row


def history(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as book:
        def xml(name):
            return ET.fromstring(book.read(name))
        sheets = xml('xl/workbook.xml').find('{*}sheets')
        sheet = next(s for s in sheets if norm(s.get('name')) == 'quarterlyusd')
        rid = next(v for k,v in sheet.attrib.items() if k.endswith('}id'))
        target = next(r.get('Target') for r in xml('xl/_rels/workbook.xml.rels') if r.get('Id') == rid)
        strings = [''.join(s.itertext()) for s in xml('xl/sharedStrings.xml')]
        matrix = []
        for line in xml(target.lstrip('/') if target.startswith('/') else 'xl/'+target).find('{*}sheetData'):
            cells = {}
            for c in line.findall('{*}c'):
                col = re.match('[A-Z]+', c.get('r'))[0]
                v = c.findtext('{*}v')
                if c.get('t') == 's':
                    v = strings[int(v)]
                elif c.get('t') == 'inlineStr':
                    v = ''.join(c.itertext())
                cells[col] = v
            matrix.append(cells)
            if any(norm(v) == '1csecondaryincome' for v in cells.values()):
                break
    require(any('100millionofusdollars' in norm(v) for row in matrix[:6] for v in row.values()),
            'unknown unit in workbook')
    header = next(r for r in matrix if any(norm(v) == 'item' for v in r.values()))
    first = next(k for k,v in header.items() if norm(v) == 'item')
    names = [norm(row.get(first)) for row in matrix]
    out = {}
    for col, date in header.items():
        if not re.fullmatch(r'\d{4}Q[1-4]', str(date)):
            continue
        key = date[:4] + '-' + date[4:]
        require(key not in out, 'duplicate ' + key)
        out[key] = extract(names,[row.get(col) for row in matrix])
    return out


def parse_preliminary(page):
    # Only table one covers the quarter. The next table is cumulative YTD.
    table = re.search('<table\\b.*?</table>',page,re.I|re.S)
    require(table, 'no quarterly table')
    caption = norm(clean(page[:table.start()])[-140:])
    match = re.search(r'balanceofpaymentsq([1-4])(20\d\d)preliminarydata$',caption)
    require(match, 'unrecognized quarterly caption')
    key = match[2]+'-Q'+match[1]
    rows = [[clean(c) for c in re.findall(r'<t[dh]\b.*?</t[dh]>',r,re.I|re.S)]
            for r in re.findall(r'<tr\b.*?</tr>',table[0],re.I|re.S)]
    usd = [norm(v) for v in rows[0]].index('usd100million')
    values = [r for r in rows[1:] if len(r)>usd]
    return key, extract([norm(r[0]) for r in values],[r[usd] for r in values],True)


def validate_snapshot(snapshot, old=None):
    rows = snapshot['rows']
    keys = sorted(rows)
    require(keys and keys[0] <= '2014-Q1' and keys[-1]>='2026-Q2', 'incomplete history')
    for i,k in enumerate(keys):
        require(i == 0 or next_period(keys[i-1]) == k, 'non-consecutive dates')
        require(k == keys[-1] or not rows[k]['preliminary'], 'stale preliminary')
        validate(rows[k])
    if old:
        require(set(old['rows']) <= set(keys), 'would remove data')
        require(snapshot['release'] >= old['release'], 'older workbook')
        for k,v in old['rows'].items():
            require(v['preliminary'] or not rows[k]['preliminary'], 'would revert revised data')


def fetch(read=get):
    page = read(SOURCE).decode('utf-8')
    link = re.search(r'href="(/en/file/file/\d{8}/[a-f0-9]+\.xlsx)"',page,re.I)
    require(link, 'workbook missing')
    url = BASE+link[1]
    rows = history(read(url))
    release = pubdate(page)
    result = {'source':SOURCE,'workbook':url,'unit':'USD billions','release':release,
              'checked':datetime.now(timezone.utc).date().isoformat(),'rows':rows}
    listing = read(INDEX).decode('utf-8')
    links = re.findall(r'href="(/en/(\d{4})/(\d{4})/\d+\.html)"[^>]*>([^<]*)</a>',listing,re.I)
    require(any('balanceofpayments' in norm(title) for _,_,_,title in links), 'unrecognized release index')
    for path,year,mmdd,title in sorted(links,reverse=True):
        if year+mmdd <= release.replace('-','') or 'preliminary' not in title.lower() or 'balanceofpayments' not in norm(title):
            continue
        article = read(BASE+path).decode('utf-8')
        key, row = parse_preliminary(article)
        if key > max(rows):
            require(next_period(max(rows)) == key, 'missing final workbook')
            rows[key] = row
            result.update(preliminary_source=BASE+path, preliminary_release=pubdate(article))
        break
    validate_snapshot(result)
    return result


def refresh(path):
    path = Path(path)
    result = fetch()
    validate_snapshot(result,json.loads(path.read_text()) if path.is_file() else None)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    tmp.replace(path)
    return result


if __name__ == '__main__':
    snapshot = refresh(sys.argv[1] if len(sys.argv)>1 else 'bop.json')
    print('SAFE BOP through', max(snapshot['rows']))
