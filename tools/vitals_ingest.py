"""Validation and atomic publication for the international macroeconomic snapshot."""
import calendar
import csv
import io
import json
import math
import os
import re
import tempfile
from datetime import date, timedelta
from pathlib import Path

BIS = {"policy_d", "policy_m", "fx", "fx_m", "bis_cpi_yy", "bis_cpi_ix",
       "reer", "house_real_yy", "credit_gdp", "gov_debt", "dsr"}
RATES = {"unemp", "youth", "emp_rate", "part_rate"}
LEVELS = {"fx", "fx_m", "stocks", "ip_ix", "retail_ix", "core_ix", "cpi_ix",
          "bis_cpi_ix", "reer", "emp_q", "gdp_nom", "gdp_defl", "exports", "imports"}
QUARTERLY = {"ca_gdp", "goods_bal", "credit_gdp", "gov_debt", "dsr", "house_real_yy", "ulc_yy",
             "emp_q", "gdp_nom", "gdp_defl", "emp_rate", "part_rate"}
DAILY = {"policy_d", "fx"}
# Rows in early snapshots merged output, manufacturing and construction by date.
# Those two keys can only be seeded from a validated industry-only download.
RESET = {"ip_ix", "ip_yy"}


def read_rows(raw, url):
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    if not rows.fieldnames or not {"FREQ", "OBS_VALUE", "TIME_PERIOD"} <= set(rows.fieldnames):
        raise ValueError("missing SDMX headers")
    if len(set(rows.fieldnames)) != len(rows.fieldnames):
        raise ValueError("duplicate SDMX headers")
    flow = None
    if "sdmx.oecd.org/" in url:
        agency, dataset, _ = url.split("/data/", 1)[1].split("/", 1)[0].split(",")
        flow = f"{agency}:{dataset}("
    result = []
    for r in rows:
        if None in r or None in r.values():
            raise ValueError("truncated or malformed SDMX row")
        if flow and not r.get("DATAFLOW", "").startswith(flow):
            raise ValueError("incorrect OECD dataflow")
        result.append(r)
    if not result:
        raise ValueError("empty SDMX response")
    return result


def finite(raw):
    if raw in (None, ""):
        return None
    x = float(raw)
    if not math.isfinite(x):
        raise ValueError("non-finite numeric observation")
    return round(x, 4)


def collect(rows, area_key, want, keep_areas):
    """One explicit variant per area and period. Never use the last row as a tie-breaker."""
    out = {}
    for row in rows:
        area = row.get(area_key)
        if area not in keep_areas or any(row.get(k) != v for k, v in want.items()):
            continue
        if row.get("OBS_STATUS") == "M":
            # BIS uses NaN with a missing observation flag, e.g. holidays.
            continue
        v = finite(row["OBS_VALUE"])
        if v is None:
            continue
        period = row["TIME_PERIOD"]
        bucket = out.setdefault(area, {})
        if period in bucket:
            raise ValueError(f"ambiguous observations for {area}, {period}, {want}")
        bucket[period] = v
    return {a: dict(sorted(s.items())) for a, s in out.items()}


def period_info(p):
    if re.fullmatch(r"\d{4}-Q[1-4]", p):
        freq, y, m = "Q", int(p[:4]), int(p[-1]) * 3
    elif re.fullmatch(r"\d{4}-\d\d", p):
        freq, y, m = "M", int(p[:4]), int(p[5:])
    elif re.fullmatch(r"\d{4}-\d\d-\d\d", p):
        return "D", date.fromisoformat(p)
    else:
        raise ValueError("invalid period")
    return freq, date(y, m, calendar.monthrange(y, m)[1])


def unpack(leaf):
    return leaf.get("data", leaf)


def validate(key, leaf, old, today):
    s = unpack(leaf)
    if not s:
        raise ValueError("no observations")
    freq = period_info(max(s))[0]
    if key in DAILY:
        expected = "D"
    elif key in QUARTERLY or key.startswith(("gdp.", "bop_")):
        expected = "Q"
    elif key.startswith("bts_") or key in ("earn_yy", "permits_yy", "unemp", "youth", "cpi_yy"):
        expected = leaf.get("freq", freq)
        if expected not in ("M", "Q"):
            raise ValueError("invalid cadence")
    else:
        expected = "M"
    for p, x in s.items():
        f, end = period_info(p)
        partial_survey = (key.startswith("bts_") and end.year == today.year
                          and (end.month - 1) // 3 == (today.month - 1) // 3 and f == "Q")
        if f != expected or (end > today and not partial_survey):
            raise ValueError("unexpected frequency or unfinished period")
        if type(x) not in (float, int) or not math.isfinite(x):
            raise ValueError("invalid value")
        if key in RATES and not 0 <= x <= 100:
            raise ValueError("share outside 0–100%")
        if (key in LEVELS or key.startswith("eu_ix_")) and x <= 0:
            raise ValueError("non-positive level")
        if key in ("policy_d", "policy_m", "r3m", "y10", "call") and not -15 < x < 1000:
            raise ValueError("unexpected rate units")
        if key.startswith("gdp.") and not -100 < x < 500:
            raise ValueError("unexpected real growth")
    if not old:
        if len(s) < 4:
            raise ValueError("insufficient new history")
        return
    if old.get("method") != leaf.get("method") or old.get("freq") != leaf.get("freq"):
        raise ValueError("method or cadence changed")
    before = unpack(old)
    # Daily queries use moving start dates. Only those dates may roll off.
    cutoff = ((today - timedelta(days=400)).isoformat() if key == "policy_d" else
              f"{today.year - 1}-01-01" if key == "fx" else "")
    if max(s) < max(before) or any(p not in s for p in before if p >= cutoff):
        raise ValueError("missing previously published observations")
    if key in LEVELS:
        prior = max(before)
        if prior in s and before[prior] > 0 and not .02 < s[prior] / before[prior] < 50:
            raise ValueError("possible unit change")


def freshness(key, p, today):
    freq, end = period_info(p)
    days = {"D": 21, "M": 100, "Q": 180}[freq]
    if key in {"credit_gdp", "gov_debt", "dsr", "house_real_yy"}:
        days = 240
    return (today - end).days > days


def atomic_write(path, document):
    path = Path(path)
    text = json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(text)
            f.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


class Snapshot:
    def __init__(self, old, today):
        self.today = today
        self.prev = old
        self.data = old.get("series", {})
        self.failures = []
        self.gaps = []
        self.verified = set()
        # The legacy industrial outputs have no reliable activity identity.
        if not old.get("provenance"):
            for key in RESET:
                self.data.pop(key, None)

    def accept(self, key, incoming):
        if key == "gdp":
            for group, block in incoming.items():
                self.accept("gdp." + group, block)
            return
        if not incoming:
            self.gaps.append(key + ": no matching series")
            return
        if key == "gdp_nom_mult":
            # The QNA selector only admits millions of domestic currency.
            if any(v != 6 for v in incoming.values()):
                raise ValueError("unexpected GDP units")
            self.data.setdefault(key, {}).update(incoming)
            return
        target = (self.data.setdefault("gdp", {}).setdefault(key[4:], {}) if key.startswith("gdp.")
                  else self.data.setdefault(key, {}))
        for a, leaf in incoming.items():
            name = key + "." + a
            try:
                validate(key, leaf, target.get(a), self.today)
            except (ValueError, TypeError) as err:
                self.gaps.append(f"{name}: {err}")
                continue
            target[a] = leaf
            self.verified.add(name)

    def finish(self, countries):
        metadata = {}
        cached = []
        for base, mapping in self.data.items():
            if base == "gdp_nom_mult":
                continue
            blocks = (("gdp." + k, block) for k, block in mapping.items()) if base == "gdp" else [(base, mapping)]
            for key, block in blocks:
                source = "BIS" if key in BIS else "Eurostat" if key.startswith("eu_") else "OECD"
                for a, leaf in block.items():
                    name = key + "." + a
                    ok = name in self.verified
                    last = max(unpack(leaf))
                    verified = (self.today.isoformat() if ok else
                                self.prev.get("provenance", {}).get(name, {}).get("verified"))
                    if not ok:
                        cached.append(name)
                    metadata[name] = dict(source=source, latest=last, verified=verified,
                                          status="ok" if ok else "cached",
                                          stale=freshness(key, last, self.today))
        if not self.verified or not self.data.get("gdp", {}).get("yy"):
            raise ValueError("no usable refresh, leaving prior file in place")
        if cached:
            self.failures.append(f"{len(cached)} series kept from cache: " + ", ".join(cached[:8]))
        return dict(asOf=self.today.isoformat(), countries=countries, series=self.data,
                    problems=self.failures, gaps=self.gaps, checked=self.today.isoformat(),
                    provenance=metadata)

