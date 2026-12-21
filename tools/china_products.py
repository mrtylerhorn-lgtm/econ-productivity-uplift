"""GACC monthly trade by commodity. Published USD thousands, stored USD billions.
SITC sections 0–9 partition customs goods, divisions are nested within sections.
Manufactures is the analytical SITC 5–8 less 68 measure. Chips are a separate
memorandum item from Tables 13 and 14 and overlap SITC 7. No gap filling.
"""
import html
import re
import urllib.request
import urllib.parse

BASE = "http://english.customs.gov.cn"
INDEX = BASE + "/statics/report/monthly.html"
LABELS = {"total":"Customs goods", "0":"Food and live animals", "1":"Beverages and tobacco",
          "2":"Nonfood raw materials", "3":"Mineral fuels and lubricants", "4":"Animal and vegetable oils and fats",
          "5":"Chemicals", "6":"Manufactures by material", "7":"Machinery and transport equipment",
          "8":"Miscellaneous manufactures", "9":"Other goods and transactions",
          "28":"Metal ores and scrap", "32":"Coal, coke and briquettes", "33":"Petroleum and related products",
          "34":"Gas", "67":"Iron and steel", "68":"Non-ferrous metals", "75":"Office and data processing machines",
          "76":"Telecom and audiovisual equipment", "77":"Electrical equipment and parts", "78":"Road vehicles",
          "manufactures":"Manufactures (SITC 5–8 less 68)", "chips":"Electronic integrated circuits"}
TITLES = {"":"composition of imports and exports by section and division",
          "x":"major export commodities in quantity and value",
          "m":"major import commodities in quantity and value"}
SECTIONS = list("0123456789")

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def plain(s):
    return ' '.join(html.unescape(re.sub('<[^>]*>', '', s)).split())

def cells(s):
    for r in re.findall(r'<tr\b[^>]*>(.*?)</tr>', s, re.S|re.I):
        c = [plain(v) for v in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', r, re.S|re.I)]
        while c and not c[0]:
            c.pop(0)
        if c:
            yield c

def page(s, period, flow=""):
    year, month = map(int, period.split('-'))
    rr = list(cells(s))
    title = rr[0][0].lower().replace('，',',')
    require(TITLES[flow] in title and re.search(r"(?<!\d)0?"+str(month)+r"\.\s*"+str(year)+r"\b",title), title)
    require(re.search(r"US\$\s*1,000", ' '.join(rr[1]), re.I), "Unexpected GACC units")
    if flow:
        require(rr[3][:2] == ["Quantity","Value"], "Chip column order changed")
        target = [r for r in rr if r[0].lower() == "electronic integrated circuits"]
        require(len(target)==1,"Missing integrated circuits")
        r = target[0]
        require(len(r)==8 or (month==1 and len(r)==6),"Unknown chip table width")
        return tuple(int(r[i].replace(",",""))/1e6 for i in (3,5 if len(r)==8 else 3))
    require("SITC" in rr[2][0] and rr[2][1:3] == ["Exports","Imports"], "SITC header changed")
    names = {}
    for r in rr[4:]:
        # An extra leading Excel cell appears on some SITC 76 rows.
        if r[0] == "i" and len(r) > 1 and r[1].startswith("76 Telecommunications"):
            r = r[1:]
        m = re.match(r"^(\d{1,2})\s+", r[0])
        name = m[1] if m else "total" if r[0].lower()=="total" else None
        if name not in LABELS:
            continue
        require(len(r)==7 or (month==1 and len(r)==5), "Unknown table width")
        require(name not in names, "Duplicate "+name)
        names[name] = r[1:5] if len(r)==7 else [r[1],r[1],r[2],r[2]]
    require(all(k in names for k in SECTIONS+["total","68"]), "Missing section or 68")
    output = []
    for i in (0,1):
        out = {}
        for k,row in names.items():
            value = [row[i], row[i+2]]
            if any("#" in v for v in value):
                continue
            out[k] = [int(v.replace(',','')) for v in value]
            require(all(v>=0 for v in out[k]), "Negative trade")
        if not all(k in out for k in SECTIONS+["68"]):
            require(i==1,"Missing monthly sections")
            output.append(None)
            continue
        require(all(k in out for k in ("28", "32", "33", "34", "67", "75", "76", "77", "78")),
                "Missing required product breakdown")
        total = [sum(out[k][direction] for k in SECTIONS) for direction in (0,1)]
        if 'total' in out:
            require(all(abs(a-b)<=6 for a,b in zip(total,out['total'])), "SITC checksum failed")
        else:
            # On some pages the Excel to HTML export prints ######## for the
            # cumulative imports cell. The valid sections still sum to the total.
            out["total"] = total
        out["manufactures"] = [sum(out[k][direction] for k in '5678')-out['68'][direction] for direction in (0,1)]
        output.append({k:[x/1e6 for x in pair] for k,pair in out.items()})
    return tuple(output)

def discover(s, year=None):
    """Identify the period from the link text, never from the link order."""
    if year is None:
        year = max(re.findall(r'<option[^>]*value=["\'](20\d\d)["\']', s, re.I))
    months = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    result = {}
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', s, re.S|re.I):
        for flow, name in TITLES.items():
            if name not in plain(row).lower():
                continue
            for url, label in re.findall(r'<a\b[^>]*href\s*=\s*["\']?([^\s"\'>]+)[^>]*>(.*?)</a>', row, re.I|re.S):
                month = plain(label).lower()[:3]
                if month not in months:
                    continue
                if not re.fullmatch(r'https?://english\.customs\.gov\.cn/Statics/[0-9a-f\-]{36}\.html', url, re.I):
                    continue
                period = f'{year}-{months.index(month)+1:02d}'
                result.setdefault(period, {})[flow] = url
    require(any("" in release for release in result.values()), "No GACC SITC links")
    return result


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent":"TheImbalance.net trade data"})
    with urllib.request.urlopen(req, timeout=12) as response:
        require(urllib.parse.urlparse(response.url).hostname == "english.customs.gov.cn", "Unexpected redirect")
        return response.read(4_000_000).decode("utf-8", errors="replace")


def update(old: dict) -> dict:
    """Refresh recent releases, retaining earlier valid data on publication gaps."""
    from copy import deepcopy
    import logging
    log = logging.getLogger(__name__)
    data = deepcopy(old)
    for name in ("rows", "ytd", "urls", "chipUrls"):
        data.setdefault(name, {})
    data.update(units="USD billions [exports, imports]", labels=LABELS, source=INDEX)
    try:
        releases = discover(get(INDEX))
    except (OSError, ValueError) as exc:
        if not data["rows"]:
            raise
        log.warning("GACC products index unavailable, retained prior data (%s)", exc)
        return data
    periods = sorted((k for k in releases if "" in releases[k]), reverse=True)
    for period in periods:
        refs = releases[period]
        if data["urls"].get(period) != refs[""] or period not in data["ytd"]:
            try:
                monthly, cumulative = page(get(refs[""]), period)
                require(cumulative is not None, "Incomplete YTD")
                for name, values in (("rows",monthly), ("ytd",cumulative)):
                    previous = data[name].get(period, {})
                    if "chips" in previous:
                        values["chips"] = previous["chips"]
                    data[name][period] = values
                data["urls"][period] = refs[""]
            except (OSError, ValueError, IndexError) as exc:
                log.warning("GACC SITC %s unchanged (%s)", period, exc)
                continue
        # Avoid retrying inaccessible historical tables on each daily run.
        if period not in periods[:3] and period in old.get("rows", {}):
            continue
        if not all(k in refs for k in ("x", "m")):
            continue
        pair = [refs["x"], refs["m"]]
        if data["chipUrls"].get(period) == pair and "chips" in data["ytd"][period]:
            continue
        try:
            values = [page(get(refs[k]), period, k) for k in ("x","m")]
            for i, name in enumerate(("rows","ytd")):
                bounds = data[name][period]["77"]
                require(all(0 <= v[i] <= limit for v, limit in zip(values, bounds)), "Chip value outside SITC 77")
            for i, name in enumerate(("rows","ytd")):
                data[name][period]["chips"] = [v[i] for v in values]
            data["chipUrls"][period] = pair
        except (OSError, ValueError, IndexError, KeyError) as exc:
            log.warning("GACC chips %s unchanged (%s)", period, exc)
    require(data["rows"], "No complete GACC observations")
    return data
