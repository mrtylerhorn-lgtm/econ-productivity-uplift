"""Refresh each China surplus series independently, retaining its last good snapshot."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import date
from importlib import import_module
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DATA = Path(__file__).resolve().parents[1] / 'data'
TIMEOUT = 125
# Snapshot stem → module, entry point, whether it consumes the previous vintage.
FEEDS = {
    'surplus_customs': ('surplus_customs', 'update', True),
    'china_products': ('china_products', 'update', True),
    'partners': ('china_partners', 'refresh', True),
    'gold': ('surplus_gold', 'fetch', True),
    'bop': ('surplus_bop', 'fetch', False),
    'volume': ('surplus_volume', 'fetch', False),
}


def worker(name):
    """Child process. Keep collector output off the JSON channel."""
    module, method, incremental = FEEDS[name]
    with redirect_stdout(sys.stderr):
        collect = getattr(import_module(module), method)
        result = collect(json.load(sys.stdin)) if incremental else collect()
    json.dump(result, sys.stdout, allow_nan=False, separators=(',', ':'))


def warn(name, message):
    text = str(message).strip()[:650].replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
    print(f'::warning title=China surplus ({name})::{text}', flush=True)


def collect(name, raw):
    proc = subprocess.run(
        [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', name],
        input=raw, capture_output=True, timeout=TIMEOUT,
    )
    log = proc.stderr.decode('utf-8', errors='replace').strip()
    if proc.returncode:
        raise RuntimeError(log.splitlines()[-1] if log else f'worker exited {proc.returncode}')
    if log:
        warn(name, log.replace('::warning::', ''))
    return json.loads(proc.stdout)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def check_period(key, kind):
    today = date.today()
    formats = {
        'month': (r'\d{4}-(0[1-9]|1[0-2])', today.isoformat()[:7]),
        'quarter': (r'\d{4}-Q[1-4]', f'{today.year}-Q{(today.month-1)//3+1}'),
        'year': (r'\d{4}', str(today.year)),
    }
    pattern, limit = formats[kind]
    check(re.fullmatch(pattern, key) and '0001' <= key <= limit, f'bad or future {kind} {key}')


def numbers(values):
    return all(type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in values)


def check_volume(old, new):
    months = [row[0] for row in new['rows']]
    check(months and months == sorted(set(months)), 'missing, unordered or duplicate months')
    check(new['as_of'] == months[-1], 'as_of differs from last observation')
    check({row[0] for row in old['rows']} <= set(months), 'would lose volume history')
    check(new['columns'] == old['columns'], 'volume columns changed')
    for row in new['rows']:
        check_period(row[0], 'month')
        check(len(row) == len(new['columns']) and numbers(row[1:]), f'invalid indices at {row[0]}')
    for field in ('worldExports', 'worldImports'):
        check(len(new[field]) == len(months) and numbers(new[field]), f'misaligned {field}')


def validate(name, old, new):
    """Guard the published history as well as each collector's source-specific checks."""
    json.dumps(new, allow_nan=False)
    for field in ('checked', 'published', 'release', 'preliminary_release'):
        if field in new:
            when = date.fromisoformat(new[field])
            check(when.isoformat() == new[field] and when <= date.today(), f'invalid {field}')
            check(new[field] >= old.get(field, ''), f'rolled back {field}')
    if name == 'volume':
        check(new['published'] >= old['published'], 'older volume release')
        check_volume(old, new)
        return
    if name == 'bop':
        from surplus_bop import validate_snapshot
        validate_snapshot(new, old)
        for key in new['rows']:
            check_period(key, 'quarter')
        return

    if name == 'surplus_customs':
        from surplus_customs import validate as check_customs
        check_customs(new)
        check_period(new['through'], 'month')
        check(new['through'] in new['rows'] and new['through'] >= old['through'], 'older customs release')
        fields = ('rows', 'gdp')
    elif name == 'gold':
        fields = ('monthly', 'annual')
    else:
        fields = ('rows', 'ytd')  # Partner YTD coverage can exceed monthly coverage.

    for field in fields:
        rows = new[field]
        check(rows and old[field].keys() <= rows.keys(), f'would lose observations from {field}')
        for key, row in rows.items():
            check_period(key, 'year' if field in ('annual', 'gdp') else 'month')
            if name == 'surplus_customs':
                pairs = [row]
            elif name == 'gold':
                pairs = [[row['exports'], row['imports']]]
            else:
                required = old[field].get(key, {})
                check(row and required.keys() <= row.keys(), f'lost a {field} category at {key}')
                pairs = row.values()
            check(all(isinstance(pair, list) and len(pair) == 2 and numbers(pair)
                      for pair in pairs), f'invalid {field} values at {key}')


def replace(path, raw, new):
    """Match the checked-in format and replace only once a complete file is ready."""
    indent = re.match(rb'\{\r?\n([ \t]+)"', raw)
    style = {'indent': indent[1].decode()} if indent else {'separators': (',', ':')}
    data = json.dumps(new, allow_nan=False, ensure_ascii=raw.isascii(), **style).encode('utf-8')
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.stem, delete=False)
    temp = Path(tmp.name)
    try:
        with tmp:
            tmp.write(data + (b'\n' if raw.endswith(b'\n') else b''))
        temp.chmod(path.stat().st_mode & 0o777)
        check(path.read_bytes() == raw, 'snapshot changed during refresh')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def refresh(name):
    path = DATA / (name + '.json')
    try:
        raw = path.read_bytes()
        old = json.loads(raw)
        new = collect(name, raw)
        validate(name, old, new)
        for issue in new.get('warnings', []):
            warn(name, issue)
        if dict(new, checked=None) == dict(old, checked=None):
            print(f'China surplus {name} unchanged')
        else:
            replace(path, raw, new)
            print(f'China surplus {name} updated')
        return True
    except subprocess.TimeoutExpired:
        warn(name, f'Timed out after {TIMEOUT}s. Kept previous snapshot.')
    except Exception as exc:
        warn(name, f'No update. Kept previous snapshot. {type(exc).__name__} {exc}')
    return False


def main():
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(FEEDS, pool.map(refresh, FEEDS)))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        worker(sys.argv[2])
    else:
        main()
