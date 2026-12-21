"""Fetch the data behind /inflation/ and /fertility/ into data/world.json.

Fail-soft: each source is fetched on its own; a failure keeps the previous copy of that source
and is recorded under "problems", so one broken source never blanks a page.

Sources
  Canada core CPI   Statistics Canada WDS: CPI-trim (v108785715) and CPI-median (v108785714), 12-month % change
  Fertility, annual World Bank WDI SP.DYN.TFRT.IN (UN Population Division and national offices), 1960 on
  UN projections    UN World Population Prospects 2024 via Our World in Data: fertility, births, mean age at birth
  Europe            Eurostat demo_find (total fertility) and demo_gind (live births)
  United States     CDC/NCHS quarterly provisional estimates (data.cdc.gov 76vv-a7x8): 12-month-ending
                    age-specific birth rates, summed into a total fertility rate, plus the general fertility rate
  France            INSEE monthly live births (BDM series 000436391)
"""
import csv, io, json, math, os, re, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "world.json")
UA = {"User-Agent": "theimbalance.net data fetch (tyler@theimbalance.net)"}
TEN = ["USA", "CHN", "DEU", "JPN", "IND", "GBR", "FRA", "ITA", "CAN", "BRA"]
OWID_NAME = {"United States": "USA", "China": "CHN", "Germany": "DEU", "Japan": "JPN", "India": "IND", "United Kingdom": "GBR",
             "France": "FRA", "Italy": "ITA", "Canada": "CAN", "Brazil": "BRA", "European Union (27)": "EU", "World": "WLD"}


def get(url, data=None, headers=None, timeout=90):
    h = dict(UA); h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout).read().decode("utf-8", "replace")


# https://www.bankofcanada.ca/stats/cpi lists the vector IDs. V108785713 is
# CPI-common, not CPI-trim. Keep a fixed start and fetch all revisions.
CAN_VECTORS = {"trim": 108785715, "median": 108785714}
CAN_PRODUCT = 18100256
CAN_TABLE = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810025601"
CAN_QUERY = ("https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorByReferencePeriodRange"
             "?vectorIds=" + ",".join(map(str, CAN_VECTORS.values())) +
             "&startRefPeriod=2011-12-01&endReferencePeriod=")


def parse_core(rows, vector, today):
    # WDS does not preserve request order.
    matches = [r for r in rows if (r.get("object") or {}).get("vectorId") == vector]
    if len(matches) != 1 or matches[0].get("status") != "SUCCESS":
        raise ValueError("missing, duplicate or failed vector")
    obj = matches[0]["object"]
    if obj["productId"] != CAN_PRODUCT or obj["responseStatusCode"] != 0:
        raise ValueError("unexpected Statistics Canada table or status")
    values = {}
    for i, point in enumerate(obj["vectorDataPoint"]):
        year, month = divmod(2011 * 12 + 11 + i, 12)
        p = f"{year:04d}-{month + 1:02d}"
        if point["refPer"] != p + "-01" or p >= today.isoformat()[:7]:
            raise ValueError("missing, duplicate or incomplete month")
        if point["frequencyCode"] != 6 or point["scalarFactorCode"] != 0 or point["statusCode"] != 0:
            raise ValueError("unexpected frequency, scale or observation status")
        x = point["value"]
        if type(x) not in (float, int) or not math.isfinite(x) or not -100 < x < 100:
            raise ValueError("invalid annual inflation rate")
        values[p] = x
    if len(values) < 180:
        raise ValueError("truncated Canada core inflation history")
    return values


def refresh_can_core(world, today, reader=get):
    """Update each measure independently. A cache must identify the vector it came from."""
    try:
        rows = json.loads(reader(CAN_QUERY + today.isoformat(), timeout=30))
        failure = None
    except Exception as err:
        rows, failure = [], type(err).__name__
    data, meta = {}, {}
    for name, vector in CAN_VECTORS.items():
        before = world.get("can_core", {}).get(name, {})
        prior = world.get("can_core_meta", {}).get(name, {})
        identity = dict(vectorId=vector, productId=CAN_PRODUCT, url=CAN_TABLE)
        if (not before or prior.get("vectorId") != vector or prior.get("productId") != CAN_PRODUCT
                or not prior.get("verified") or prior.get("latest") != max(before)):
            before = {}
        try:
            if failure:
                raise ValueError(failure)
            series = parse_core(rows, vector, today)
            if not before.keys() <= series.keys():
                raise ValueError("lost previously published months")
            data[name] = series
            meta[name] = dict(identity, status="ok", latest=max(series), verified=today.isoformat())
        except (ValueError, TypeError, KeyError, AttributeError) as err:
            if before:
                data[name] = before
                meta[name] = dict(identity, status="cached", latest=max(before), verified=prior["verified"])
            else:
                meta[name] = dict(identity, status="missing", latest=None, verified=None)
            message = f"can_core.{name}: {str(err)[:120]} ({meta[name]['status']})"
            world.setdefault("problems", []).append(message)
            print("::warning::world fetch", message)
    world["can_core"], world["can_core_meta"] = data, meta


def worldbank():
    codes = ";".join(TEN + ["EUU", "WLD"])
    j = json.loads(get(f"https://api.worldbank.org/v2/country/{codes}/indicator/SP.DYN.TFRT.IN?format=json&per_page=20000&date=1960:2030"))
    out = {}
    for r in j[1]:
        if r["value"] is None: continue
        c = {"EUU": "EU"}.get(r["countryiso3code"], r["countryiso3code"])
        out.setdefault(c, {})[r["date"]] = round(float(r["value"]), 3)
    assert len(out.get("JPN", {})) > 50
    return {"updated": j[0].get("lastupdated"), "tfr": out}


def owid(slug):
    t = get(f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true")
    rows = list(csv.reader(io.StringIO(t))); head = rows[0]
    out = {}
    for r in rows[1:]:
        c = OWID_NAME.get(r[0])
        if not c: continue
        for i, col in enumerate(head[3:], 3):
            if r[i] == "": continue
            kind = "proj" if "projected" in col else "est"
            key = "deaths" if col.startswith("deaths") else "val"
            out.setdefault(key, {}).setdefault(kind, {}).setdefault(c, {})[r[2]] = float(r[i])
    return out


def eurostat(ds, q):
    j = json.loads(get(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{ds}?format=JSON&lang=EN&{q}"))
    dims = j["id"]; size = j["size"]; cats = {d: {v: k for k, v in j["dimension"][d]["category"]["index"].items()} for d in dims}
    out = {}
    for flat, v in j["value"].items():
        idx, rest = {}, int(flat)
        for d, s in zip(reversed(dims), reversed(size)):
            idx[d] = cats[d][rest % s]; rest //= s
        geo = {"EU27_2020": "EU", "DE": "DEU", "FR": "FRA", "IT": "ITA"}.get(idx["geo"], idx["geo"])
        out.setdefault(geo, {})[idx["time"]] = v
    return {"updated": j.get("updated"), "data": out}


def cdc():
    q = ("https://data.cdc.gov/resource/76vv-a7x8.json?$limit=5000&race_ethnicity=All%20races%20and%20origins"
         "&topic=Birth%20Rates&$where=topic_subgroup%20in(%27Age-specific%20Birth%20Rates%27,%27General%20Fertility%20Rates%27)")
    rows = json.loads(get(q))
    asfr, gfr = {}, {}
    for r in rows:
        p = r["year_and_quarter"].replace(" ", "-")      # 2026-Q2
        if r.get("rate") in (None, ""): continue
        if r["topic_subgroup"] == "General Fertility Rates": gfr[p] = float(r["rate"])
        else: asfr.setdefault(p, {})[r["indicator"]] = float(r["rate"])
    bands = ["10-14 years", "15-19 years", "20-24 years", "25-29 years", "30-34 years", "35-39 years", "40-44 years", "45+ years"]
    # total fertility rate = 5 x the sum of five-year age-specific rates per woman (NCHS's own method)
    tfr = {p: round(5 * sum(a[b] for b in bands) / 1000, 3) for p, a in asfr.items() if all(b in a for b in bands)}
    assert len(tfr) > 8
    return {"tfr": dict(sorted(tfr.items())), "gfr": dict(sorted(gfr.items()))}


def insee_births():
    t = get("https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/000436391?lastNObservations=120")
    obs = {m.group(1): float(m.group(2)) for m in re.finditer(r'TIME_PERIOD="(\d{4}-\d{2})"\s+OBS_VALUE="([\d.]+)"', t)}
    if not obs:
        obs = {m.group(2): float(m.group(1)) for m in re.finditer(r'OBS_VALUE="([\d.]+)"[^>]*TIME_PERIOD="(\d{4}-\d{2})"', t)}
    assert len(obs) > 24, "no INSEE observations parsed"
    return dict(sorted(obs.items()))


def main():
    try: W = json.load(open(OUT))
    except Exception: W = {}
    W["problems"] = []
    refresh_can_core(W, date.today())
    jobs = {
        "wb": worldbank,
        "un_tfr": lambda: owid("fertility-rate-with-projections"),
        "un_births": lambda: owid("births-and-deaths-projected-to-2100"),
        "un_mab": lambda: owid("period-average-age-of-mothers"),
        "eu_tfr": lambda: eurostat("demo_find", "indic_de=TOTFERRT&geo=EU27_2020&geo=DE&geo=FR&geo=IT&sinceTimePeriod=1990"),
        "eu_births": lambda: eurostat("demo_gind", "indic_de=LBIRTH&geo=EU27_2020&geo=DE&geo=FR&geo=IT&sinceTimePeriod=1990"),
        "us_cdc": cdc,
        "fr_births_m": insee_births,
    }
    for k, f in jobs.items():
        try:
            W[k] = f(); print("ok", k)
        except Exception as e:
            W["problems"].append(f"{k}: {repr(e)[:200]}"); print("::warning::world fetch", k, repr(e)[:200])
    W["asOf"] = date.today().isoformat()
    json.dump(W, open(OUT, "w"), separators=(",", ":"))


if __name__ == "__main__":
    # The daily global data job also collects the independent China trade feeds.
    try:
        main()
    finally:
        import surplus_update
        surplus_update.main()
