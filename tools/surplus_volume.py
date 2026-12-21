"""Read CPB's monthly World Trade Monitor workbook with the Python standard library.

Prices are USD prices / unit values. Volume measures trade in base-year dollars.
All seven series are seasonally adjusted. Keep CPB separate from unadjusted
customs flows. The lag and seasonal treatment differ. No interpolation.
"""
from datetime import date, datetime, timezone
from io import BytesIO
import json
import math
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

LATEST = 'https://www.cpb.nl/en/worldtrademonitor/latest'
SOURCE = 'CPB World Trade Monitor'
CODES = {
    'exportVolume': 'xgz_cn_qnmi_sn',
    'importVolume': 'mgz_cn_qnmi_sn',
    'worldVolume': 'tgz_w1_qnmi_sn',
    'exportPrice': 'xgz_cn_pdmi_sn',
    'importPrice': 'mgz_cn_pdmi_sn',
    'worldExports': 'xgz_w1_qnmi_sn',
    'worldImports': 'mgz_w1_qnmi_sn',
}
COLUMNS = ['month', *list(CODES)[:5]]


def check(ok, message):
    if not ok:
        raise ValueError('CPB: ' + message)


def download(url):
    target = urlsplit(url)
    check(target.scheme == 'https' and target.netloc in ('www.cpb.nl', 'cpb.nl'), 'unexpected host')
    req = Request(url, headers={'User-Agent': 'TheImbalance/1.0 (economic data, https://theimbalance.net/)'})
    with urlopen(req, timeout=25) as res:
        data = res.read(5_000_001)
        check(0 < len(data) <= 5_000_000, 'unexpected download size')
        return data, res.url


def worksheet(blob):
    # The workbook incorrectly declares a used range of A1 only. Use the cell
    # references and series codes rather than the sheet dimensions or row order.
    with ZipFile(BytesIO(blob)) as z:
        check(sum(f.file_size for f in z.infolist()) < 32_000_000, 'unexpected workbook size')
        sheets = ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet')
        check(sheets[0].get('name') == 'trade_out', 'trade sheet moved')
        strings = [''.join(item.itertext()) for item in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    for row in sheet.findall('.//{*}row'):
        vals = {}
        for cell in row.findall('{*}c'):
            col = cell.get('r').rstrip('0123456789')
            v = cell.findtext('{*}v')
            if v:
                vals[col] = strings[int(v)] if cell.get('t') == 's' else v
        if vals:
            yield vals


def parse(blob):
    dates, series, base, units, sa = {}, {}, None, False, False
    for row in worksheet(blob):
        label = row.get('B', '').strip()
        match = re.fullmatch(r'Merchandise world trade, fixed base (20\d\d)\s*=\s*100', label, re.I)
        if match:
            base = int(match[1])
        if label.lower() == 'volumes, seasonally adjusted':
            sa = row.get('D', '').lower() == f'values {base}, usd bln'
        if label.lower() == 'prices / unit values in usd':
            units = True
        code = row.get('C', '')
        if code in CODES.values():
            check(code not in series, 'duplicate series ' + code)
            check(label == ('China' if '_cn_' in code else {
                'tgz': 'World trade', 'xgz': 'World exports', 'mgz': 'World imports'
            }[code[:3]]), 'mismatched label for ' + code)
            series[code] = row
        if row.get('F') == '2000m01':
            check(not dates, 'duplicate dates row')
            dates = {v.replace('m', '-'): k for k, v in row.items() if re.fullmatch(r'20\d\dm(?:0[1-9]|1[0-2])', v)}
    check(base and units and sa, 'units, seasonal adjustment or base year changed')
    check(set(series) == set(CODES.values()), 'required series not found')
    check(len(dates) >= 12 * 25, 'missing historical dates')
    months = sorted(dates)
    for pos, month in enumerate(months):
        check(month == f'{2000 + pos//12}-{pos%12+1:02}', 'date gap before ' + month)
    cols = {}
    for name, code in CODES.items():
        values = [float(series[code][dates[m]]) for m in months]
        check(all(math.isfinite(x) and 0 < x < 10_000 for x in values), 'bad value in ' + code)
        annual = [x for m, x in zip(months, values) if int(m[:4]) == base]
        check(len(annual) == 12 and abs(sum(annual)/12 - 100) < 0.1, 'bad base in ' + code)
        cols[name] = [round(x, 6) for x in values]
    # CPB's world-trade index is the mean of its own world export and import indices.
    for i, m in enumerate(months):
        mean = (cols['worldExports'][i] + cols['worldImports'][i]) / 2
        check(abs(mean - cols['worldVolume'][i]) < .01, 'world total mismatch at ' + m)
    weights = {key:float(series[CODES[col]]['D']) for key, col in (
        ('x', 'exportVolume'), ('m', 'importVolume'), ('worldX', 'worldExports'), ('worldM', 'worldImports'))}
    check(0 < weights['x'] < weights['worldX'] and 0 < weights['m'] < weights['worldM'], 'bad base weights')
    return {
        'base':base, 'as_of':months[-1], 'columns':COLUMNS,
        'rows':[list(row) for row in zip(months, *(cols[c] for c in COLUMNS[1:]))],
        'worldExports':cols['worldExports'], 'worldImports':cols['worldImports'],
        'baseValuesBillion':weights
    }


def fetch():
    page, url = download(LATEST)
    text = page.decode('utf-8')
    books = {urljoin(url, path) for path in re.findall(r'href="([^"]+\.xlsx)"', text, re.I)
             if 'world-trade-monitor' in path.lower()}
    check(len(books) == 1, 'expected one World Trade Monitor workbook')
    meta = re.search(r'name="publicationdatetime" content="(\d{4}-\d{2}-\d{2})', text)
    check(meta is not None, 'missing publication date')
    published = date.fromisoformat(meta[1])
    blob, xlsx = download(books.pop())
    data = parse(blob)
    period = date.fromisoformat(data['as_of']+'-01')
    check(25 < (published - period).days < 135, 'workbook and publication date mismatch')
    check(period < datetime.now(timezone.utc).date(), 'future data')
    return {
        'source':SOURCE, 'url':url, 'file':xlsx, 'published':published.isoformat(),
        'unit':'Seasonally adjusted indices, USD prices / unit values and merchandise volumes',
        'series':CODES, **data
    }


if __name__ == '__main__':
    import sys
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else 'volume.json')
    now = fetch()
    if dest.exists():
        check(now['as_of'] >= json.loads(dest.read_text())['as_of'], 'update would roll back time')
    tmp = dest.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(now, separators=(',', ':'))+'\n', encoding='utf-8')
    tmp.replace(dest)
    print(SOURCE, len(now['rows']), 'months through', now['as_of'])
