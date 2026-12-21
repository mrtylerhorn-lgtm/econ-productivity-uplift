"""Collect China's partner trade from GACC monthly bulletin, table 2 (USD)."""
import copy
import html
import http.client
import json
from pathlib import Path
import re
import sys
import urllib.request

SOURCE = "http://english.customs.gov.cn/statics/report/monthly.html"
EU = ("Belgium Denmark Germany France Ireland Italy Luxembourg Netherlands Greece "
      "Portugal Spain Austria Finland Sweden Cyprus Hungary Malta Poland Estonia "
      "Latvia Lithuania Slovenia Czechia Slovakia Bulgaria Romania Croatia").split()
ASEAN = ("Brunei Myanmar Cambodia Indonesia Lao Malaysia Philippines Singapore "
         "Thailand Vietnam").split()
GROUPS = {
    "World": ["Total"], "United States": ["United States"], "EU-27": EU,
    "ASEAN-10": ASEAN, "Africa": ["Africa"], "Latin America": ["Latin America"],
    "Hong Kong": ["Hong Kong"], "China (reimports)": ["China"], "Japan": ["Japan"],
    "South Korea": ["South Korea"], "Taiwan": ["Taiwan"], "India": ["India"],
    "Russia": ["Russia"], "United Kingdom": ["United Kingdom"],
    "Australia": ["Australia"], "Canada": ["Canada"]
}
ALIASES = {
    "hongkongchina": "hongkong", "chinahongkong": "hongkong",
    "taiwanchina": "taiwan", "chinataiwan": "taiwan",
    "korearep": "southkorea", "republicofkorea": "southkorea",
    "russianfederation": "russia", "laopdr": "lao",
    "czechrepublic": "czechia", "czechiaczechrepublic": "czechia",
}
NOTES = ("GACC table 2. Monthly exports by destination and imports by origin, "
         "in nominal US$ billions. Table 2 can lag preliminary totals. "
         "EU-27 excludes the UK. ASEAN-10 excludes Timor-Leste. Africa and Latin "
         "America follow GACC. China (reimports) is the China-origin row. Other "
         "is World less every listed partner group. YTD uses the published "
         "cumulative columns unless derivedYtd names a later release, in which "
         "case subtract that release's month from its cumulative figure. "
         "Where the world YTD import cell is unreadable, we sum regional and "
         "residual rows. In December 2022 and September 2025 we also sum the "
         "Asian country rows and check the result against GACC table 3. "
         "Publication vintages may differ. Missing dates are unavailable.")


def name(label):
    key = re.sub("[^a-z]", "", label.lower())
    return ALIASES.get(key, key)


# These two releases have overflow in BOTH World and Asia. Check the reconstructed
# flows against the independently summed SITC sections in the same GACC issue.
# Values in US$ thousands. The benchmarks are checks, never substitutions.
ASIA_CHECKS = {
    # http://english.customs.gov.cn/Statics/ab38c9f3-a17a-454c-b17e-79c26719c613.html
    "2022-12": (49, 3_593_601_450, 2_715_998_754),
    # http://english.customs.gov.cn/Statics/23666c89-4d65-4d50-8094-d972e0dbdaca.html
    "2025-09": (52, 2_779_636_639, 1_904_552_566),
}


def asia_imports(fields, count):
    keys = list(fields)
    members = keys[keys.index("asia") + 1:keys.index("africa")]
    if len(members) != count:
        raise ValueError("Incomplete Asia detail")
    exports = imports = 0
    for member in members:
        total, x, m = [fields[member][i].replace(",", "") for i in (2, 4, 6)]
        if member == "china" and x == "-" and m == total:
            x = "0"
        if not x.isdigit() or not m.isdigit() or abs(int(total) - int(x) - int(m)) > 1:
            raise ValueError("Inconsistent Asia detail")
        exports += int(x)
        imports += int(m)
    if abs(int(fields["asia"][4].replace(",", "")) - exports) > count / 2:
        raise ValueError("Asian export subtotal failed")
    return imports


def recover_world_imports(fields, period=None):
    """GACC occasionally displays #### in the cumulative imports column."""
    regions = ("asia", "africa", "europe", "latinamerica", "northamerica", "oceania",
               "antarctica", "countriesterritoriesunknown")
    if period == "2022-12":
        regions = regions[:-2] + ("countriesregunknown",)
    if not all(key in fields for key in regions):
        return False
    check = ASIA_CHECKS.get(period)
    values = []
    for index in (4, 6):
        total = 0
        for key in regions:
            row = fields[key]
            cell = row[index].replace(",", "")
            if check and key == "asia" and index == 6 and "#" in cell:
                total += asia_imports(fields, check[0])
                continue
            if cell == "-" and key == "antarctica" and row[2] == "0":
                continue
            if not cell.isdigit():
                return False
            total += int(cell)
        values.append(total)
    # Require independent reconciliation against reported YTD exports. The
    # published component figures are rounded to the nearest US$1,000.
    reported = fields["total"][4].replace(",", "")
    if not reported.isdigit():
        return False
    if check:
        if int(reported) != check[1] or abs(values[1] - check[2]) > 6:
            raise ValueError("Partner reconstruction failed the SITC check")
    elif abs(values[0] - int(reported)) > 5:
        return False
    fields["total"][6] = str(values[1])
    return True


def parse(text, period):
    table = []
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", text, re.S | re.I):
        cells = re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S | re.I)
        if cells:
            table.append([" ".join(html.unescape(re.sub("<[^>]*>", "", x)).split())
                          for x in cells])
    year, month = map(int, period.split("-"))
    while table and not any(table[0]):
        table.pop(0)
    # Some releases include an empty first spreadsheet column across the table.
    if table and not table[0][0] and all(not row[0] for row in table[:5]):
        table = [row[1:] for row in table]
    if (len(table) < 200 or "origin/destination" not in table[0][0].lower()
            or not re.search(rf"\b0?{month}\.\s*{year}\b", table[0][0])
            or "US$1,000" not in "".join(table[1]).replace(" ", "")
            or table[2][1:4] != ["Total", "Exports", "Imports"]):
        raise ValueError(f"{period}: unrecognized GACC title, unit, date or column layout")
    fields = {name(r[0]): r for r in table[4:] if len(r) in (7, 10)}
    if fields["total"][0].upper() != "TOTAL":
        raise ValueError("Ambiguous world row")
    january = month == 1 and len(fields["total"]) == 7
    expected = [str(month)] if january else [str(month), f"1to{month}"]
    if [s.replace(" ", "") for s in table[3][:-3]] != expected * 3:
        raise ValueError(f"{period}: unexpected monthly or cumulative columns")

    def aggregate(columns):
        def amounts(member):
            row = fields[name(member)]
            total, exports, imports = [row[i].replace(",", "") for i in columns]
            if member == "China" and exports == "-" and total == imports:
                exports = "0"
            pair = (int(exports), int(imports))
            # Some older tables print spreadsheet overflow as # in the total.
            if min(pair) < 0 or (total.strip("#") and abs(int(total) - sum(pair)) > 1):
                raise ValueError(f"{period}: invalid flow for {member}")
            return pair

        data = {}
        for group, members in GROUPS.items():
            data[group] = list(map(sum, zip(*(amounts(member) for member in members))))
        if year >= 2021 and any(abs(x-y) > 14 for x, y in zip(data["EU-27"], amounts("EU"))):
            raise ValueError(f"{period}: EU membership check failed")
        data["Other"] = [data["World"][i] - sum(p[i] for k, p in data.items() if k != "World")
                         for i in (0, 1)]
        if min(data["Other"]) < 0:
            raise ValueError(f"{period}: negative remainder")
        return {key: [v / 1_000_000 for v in vals] for key, vals in data.items()}

    monthly = aggregate((1, 2, 3) if january else (1, 3, 5))
    if january:
        return monthly, monthly
    if "#" in fields["total"][4]:
        return monthly, None
    if "#" in fields["total"][6] and not recover_world_imports(fields, period):
        return monthly, None
    return monthly, aggregate((2, 4, 6))


def index_links(text, year=None):
    if year is None:
        year = max(re.findall(r'<option\s+value="(20\d\d)"', text))
    row = next(x for x in re.findall(r"<tr\b[^>]*>(.*?)</tr>", text, re.I | re.S)
               if 'origin/destination' in x.lower())
    links = {}
    for url, label in re.findall(r"""<a\s+href\s*=\s*["']?([^\s"'>]+)["']?>(.*?)</a>""",
                                 row, re.I | re.S):
        if re.fullmatch(r"https?://english\.customs\.gov\.cn/Statics/[0-9a-f-]+\.html", url, re.I):
            month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(
                label.strip()[:3].title()) + 1
            links[f"{year}-{month:02}"] = url
    return links


def snapshot(old=None):
    data = copy.deepcopy(old or {})
    data.update(source=SOURCE, units="USD billions [exports, imports]", notes=NOTES,
                members={"EU-27": EU, "ASEAN-10": ASEAN})
    for field in ("rows", "ytd", "urls", "derivedYtd"):
        data.setdefault(field, {})
    return data


def ingest(data, period, url, text):
    monthly, ytd = parse(text, period)
    data["rows"][period] = monthly
    data["urls"][period] = url
    if ytd:
        data["ytd"][period] = ytd
        data["derivedYtd"].pop(period, None)


def fill_comparison(data):
    for period in sorted(data["rows"]):
        year, month = map(int, period.split("-"))
        prev = f"{year}-{month - 1:02}"
        if (month == 1 or period not in data["ytd"] or period in data["derivedYtd"]
                or (prev in data["ytd"] and prev not in data["derivedYtd"])):
            continue
        derived = {key: [round(a-b, 6) for a, b in zip(pair, data["rows"][period][key])]
                   for key, pair in data["ytd"][period].items()}
        if all(min(pair) >= 0 for pair in derived.values()):
            data["ytd"][prev] = derived
            data["derivedYtd"][prev] = period
            if prev not in data["rows"]:
                data["urls"][prev] = data["urls"][period]
    for field in ("rows", "ytd", "urls", "derivedYtd"):
        data[field] = dict(sorted(data[field].items()))
    return data


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return response.read(5_000_000).decode("utf-8")


def archive_links(year):
    archive = SOURCE.replace("monthly.", f"monthly{year}.")
    return index_links(fetch(archive), year)


def refresh(old=None):
    """Update from current and comparison releases. Preserve earlier good rows on errors."""
    data = snapshot(old)
    try:
        index = fetch(SOURCE)
        year = max(re.findall(r'<option\s+value="(20\d\d)"', index))
        links = index_links(index, year)
        # The archive can hold the December release after the index rolls over.
        previous = str(int(year) - 1)
        if not links:
            links = archive_links(previous)
            if not links:
                return data
        elif f"{previous}-12" not in data["rows"] and len(links) < 3:
            try:
                links.update(archive_links(previous))
            except (ValueError, OSError, StopIteration, http.client.HTTPException) as exc:
                print(f"GACC partner archive: {exc}", file=sys.stderr)
        latest = max(links)
        prior = str(int(latest[:4]) - 1)
        compare = prior + latest[4:]
        candidates = [key for key in sorted(links, reverse=True)
                      if key not in data["rows"] or data["urls"].get(key) != links[key]]
        for key in candidates[:3]:
            try:
                ingest(data, key, links[key], fetch(links[key]))
            except (ValueError, KeyError, IndexError, OSError, http.client.HTTPException) as exc:
                print(f"GACC partners {key}: {exc}", file=sys.stderr)
        if compare not in data["ytd"]:
            old_links = archive_links(prior)
            for key in [compare, f"{prior}-{int(compare[-2:])+1:02}"]:
                if key in old_links:
                    try:
                        ingest(data, key, old_links[key], fetch(old_links[key]))
                        if key in data["ytd"]:
                            break
                    except (ValueError, KeyError, IndexError, OSError, http.client.HTTPException) as exc:
                        print(f"GACC partners {key}: {exc}", file=sys.stderr)
    except (ValueError, OSError, StopIteration, http.client.HTTPException) as exc:
        print(f"GACC partner index: {exc}", file=sys.stderr)
    return fill_comparison(data)


if __name__ == "__main__":
    path = Path(__file__).resolve().parent.parent / "data" / "partners.json"
    if not path.parent.is_dir():
        path = Path(__file__).with_name("partners.json")
    result = refresh(json.loads(path.read_text()) if path.exists() else {})
    if not result["rows"]:
        sys.exit("No GACC partner data available")
    path.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
