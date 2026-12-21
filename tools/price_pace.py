"""Annualized three-month price changes, keeping each profile's price basket."""
import json
import math
import re
from pathlib import Path
from statistics import median


def _month(p):
    return int(p[:4]) * 12 + int(p[5:])


def _pace(index, annual, today, adjusted=False):
    """Only use information available through each observation month."""
    ix = {}
    for p, value in index.items():
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", p):
            continue
        try:
            x = float(value)
        except (ValueError, TypeError):
            continue
        if not isinstance(value, bool) and math.isfinite(x) and x > 0:
            ix[_month(p)] = math.log(x)

    def complete(m):
        return all(m-j in ix for j in range(4))

    def pace(m):
        return 4 * (ix[m] - ix[m-3])

    out = {}
    for p, yoy in sorted(annual.items()):
        if p < "2015" or p >= today.strftime("%Y-%m"):
            continue
        m = _month(p)
        if not complete(m):
            continue
        rate = pace(m)
        if not adjusted:
            # Guard against a basket change or a break at a rebase.
            if m-12 not in ix or abs(100 * math.expm1(ix[m]-ix[m-12]) - yoy) > .13:
                continue
            premiums = [pace(s) - (ix[s]-ix[s-12])
                        for s in range(m-12, m-73, -12) if complete(s) and s-12 in ix]
            if len(premiums) < 5:
                continue
            rate -= median(premiums)
        out[p] = round(100 * math.expm1(rate), 4)
    return out


def _read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def augment(G, jp, code, today, items):
    """Add compatible pace series only. Direct U.S. BLS measures stay intact."""
    from vitals import URL
    for key in ("cpi", "core"):
        ref = items.get(key)
        if not ref or key+"3" in items:
            continue
        core = key == "core"
        area = code
        if code == "JPN":
            file = "cpi_core_sa" if core else "cpi_sa"
            rows = _read(Path(jp)/"estat"/file)
            if not isinstance(rows, list):
                continue
            ix = {t[:4]+"-"+t[4:6]: v for t, v in rows
                  if re.fullmatch(r"\d{4}(0[1-9]|1[0-2])00", t)}
            status = _read(Path(jp).parent/"status.json")
            ok = status.get("ok") and "estat" not in status.get("stale_sources", [])
            meta = dict(status="ok" if ok else "cached", verified=status.get("run_date_jst") if ok else None)
            source, feed = "e-Stat Japan", "JPN"
            label = "CPI ex fresh food" if core else "CPI"
            note = "Annualized three-month change in the officially seasonally adjusted index."
        else:
            if code in {"EU", "DEU", "FRA", "ITA"} and ref["source"] == "Eurostat":
                area = "EU27_2020" if code == "EU" else code
                raw = "eu_ix_core" if core else "eu_ix_all"
                label = "Core HICP" if core else "HICP"
                source, feed = "Eurostat", "euro"
            elif code in {"CHN", "CAN", "BRA"} and not core:
                raw, label, source, feed = "cpi_ix", "CPI", "OECD", "prices"
            elif code == "GBR" and not core and "CPIH" not in ref["label"]:
                raw, label, source, feed, area = "bis_cpi_ix", "CPI", "BIS", "bis_cpi", "GB"
            elif code == "GBR" and core and "CPIH" in ref["label"]:
                raw, label, source, feed = "core_ix", "Core CPIH", "OECD", "prices"
            else:
                continue
            ix = G["series"].get(raw, {}).get(area, {})
            meta = G.get("provenance", {}).get(raw+"."+area, {})
            note = ("Estimated seasonal adjustment. From the annualized three-month change, "
                    "we subtract the median gap between the same three months and the annual "
                    "rate in the previous six years (at least five observations, in log terms).")
        data = _pace(ix, ref["data"], today, code == "JPN")
        if not data:
            continue
        age = today.year*12 + today.month - _month(max(data))
        if age > 8:
            continue
        items[key+"3"] = dict(label=label+", 3-month pace", section="prices", note=note,
                              data=data, unit="%", digits=1, freq="M", source=source,
                              url=URL[feed], status=meta.get("status","snapshot"),
                              verified=meta.get("verified"), late=bool(meta.get("stale")) or age > 3)
