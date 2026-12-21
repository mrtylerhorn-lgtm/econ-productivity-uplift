"""Refresh the productivity snapshot using validated, independently recoverable sources.

Run python3 tools/fetch.py. A failed source retains its previous observations and
last successful fetch date. A complete outage cannot advance the snapshot date.
"""
import datetime as dt
import io
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

if __package__:
    from . import intake, bls_backup
else:
    import intake, bls_backup

DATA = Path(__file__).resolve().parents[1] / "data"
SFPAGE = "https://www.frbsf.org/research-and-insights/data-and-indicators/total-factor-productivity-tfp/"
UA = {"User-Agent": "econ-productivity-uplift/2.0 (+https://github.com/mrtylerhorn-lgtm/econ-productivity-uplift)"}

NEW = {
    "output_nfb": ("OUTNFB", "Real Value-Added Output"),
    "hours_nfb": ("HOANBS", "Hours Worked"),
    "pay_nfb": ("COMPRNFB", "Real Hourly Compensation"),
}
PRIORITY = ["oph", "ophnfc", *NEW, "ai_use_work", "ai_daily_work", "ai_timesave", "ipe_real", "software_real"]
for sector, industry in zip(("construction", "mfg", "wholesale", "retail", "transport", "info"), (3, 4, 5, 6, 7, 9)):
    PRIORITY.extend([f"va_{sector}", f"hrs_{sector}", f"ai_ind_{industry}"])

RELEASES = [
    (r"^(OPHNFB|PRS|OUTNFB|HOANBS|COMPRNFB)", "BLS productivity report"),
    (r"^MFP", "BLS total factor productivity"),
    (r"^(GDPC1|GDP$|A191|A261|Y034|B985|B852|COE)", "BEA GDP report"),
    (r"^RVA", "BEA GDP by industry"),
    (r"^(CES|AWH|USPRIV|USINFO|LNS|LNU|CGBD|UNRATE)", "BLS jobs report"),
    (r"^JTS", "BLS job openings (JOLTS)"),
    (r"^LEU", "BLS weekly earnings"),
    (r"^RPSGENAI", "St. Louis Fed AI-use survey"),
    (r"^BAHBA", "Census business applications"),
    (r"^dtfp_util$", "SF Fed productivity file"),
]


class Feeds:
    """Bound retries, pace FRED requests, and leave job time for other dashboards."""

    def __init__(self):
        self.deadline = time.monotonic() + 12 * 60
        self.api_key = os.environ.get("FRED_API_KEY", "").strip()
        self.api_failures = 0
        self.last_fred = 0

    def get(self, url, *, timeout=12, attempts=2, fred=False):
        for attempt in range(attempts):
            if fred:
                time.sleep(max(0, self.last_fred + 0.55 - time.monotonic()))
                self.last_fred = time.monotonic()
            left = self.deadline - time.monotonic()
            if left < 1:
                raise TimeoutError("collection budget exhausted")
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=min(left, timeout)) as response:
                    data = response.read(15_000_001)
                    intake.require(len(data) <= 15_000_000, "response too large")
                    return data
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt + 1 >= attempts:
                    raise
                if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                    raise
                time.sleep(5 if getattr(exc, "code", None) == 429 else 2)

    def fred(self, fid, today):
        if self.api_key and self.api_failures < 3:
            query = dict(series_id=fid, api_key=self.api_key, file_type="json")
            try:
                url = "https://api.stlouisfed.org/fred/series/observations?" + urllib.parse.urlencode(query)
                rows = intake.api_rows(json.loads(self.get(url, attempts=1, fred=True)), fid)
                self.api_failures = 0
                return rows
            except Exception:
                # Never include a keyed URL or API response in the public log.
                self.api_failures += 1
        # Table Data has a source ID and an explicit date range. In contrast,
        # the anonymous graph CSV export can be unavailable from hosted runners.
        if fid != "DFII10":
            return intake.table_rows(self.get("https://fred.stlouisfed.org/data/" + fid,
                                              timeout=24, attempts=2, fred=True), fid, verify_metadata=True)
        params = {"id": fid}
        if fid == "DFII10":
            params["cosd"] = str(today - dt.timedelta(days=45))
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?" + urllib.parse.urlencode(params)
        return intake.csv_rows(self.get(url, fred=True), fid)

    def sf_fed(self, old, today):
        import openpyxl
        page = self.get(SFPAGE, timeout=20).decode("utf-8", "replace")
        link = re.search(r'''href=["']([^"']*quarterly_tfp\.xlsx[^"']*)["']''', page, re.I)
        url = urllib.parse.urljoin(SFPAGE, link[1] if link else "/wp-content/uploads/quarterly_tfp.xlsx")
        parsed = urllib.parse.urlsplit(url)
        intake.require(parsed.scheme == "https" and parsed.hostname in ("www.frbsf.org", "frbsf.org"),
                       "unexpected SF Fed workbook location")
        raw = self.get(url, timeout=45)
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        try:
            return intake.sf_vintage(wb, old, today)
        finally:
            wb.close()


def failure(exc):
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, (TimeoutError, urllib.error.URLError)):
        return "network failure or timeout"
    if type(exc) is ValueError and re.fullmatch(r"[\w .%–:,\-\[\]']{1,110}", str(exc)):
        return str(exc)
    return f"invalid response ({type(exc).__name__})"


def quarantine(keys, new, before, checks, today, reason):
    for key in keys:
        prior = before.get("intake", {}).get("sources", {}).get(key, {})
        old = before["series"].get(key)
        points = intake.series_points(old) if old else {}
        checks[key] = intake.status(new[key]["id"], new[key]["freq"], points, points, today,
                                    (old or {}).get("fetched"), prior, reason)
        if old:
            new[key] = old
        else:
            del new[key]


def reconcile(new, before, checks, today):
    """Cross-check linked sources before allowing a partial update."""
    survey = ("ai_use_work", "ai_daily_work")
    total, daily = [intake.series_points(new[key]) for key in survey]
    if any(daily[p] > total[p] for p in total.keys() & daily.keys()):
        quarantine(survey, new, before, checks, today, "daily AI use exceeds total use")

    # Reject inconsistent auxiliary BLS series, preserving independent OPHNFB.
    keys = ("output_nfb", "hours_nfb")
    if any(checks[k]["status"] != "ok" for k in ("oph", *keys)):
        return
    productivity, output, hours = [intake.series_points(new[k]) for k in ("oph", *keys)]
    common = sorted(productivity.keys() & output.keys() & hours.keys())
    if len(common) >= 5:
        # Compare growth, not index levels. Allow 0.1 pp for published rounding.
        reference = common[0]
        def growth(values, period):
            return values[period] / values[reference]
        if all(abs(growth(productivity, p) - growth(output, p) / growth(hours, p)) < .001 for p in common):
            return
    quarantine(keys, new, before, checks, today, "output and hours inconsistent with OPHNFB")


def refresh(snapshot, feeds, today, *, include_legacy=False):
    """Return a new snapshot without mutating the one read from disk."""
    old_checks = snapshot.get("intake", {}).get("sources", {})
    series = snapshot["series"].copy()
    checks = {}
    result = {**snapshot, "series": series, "intake": {"checked": str(today), "sources": checks}}

    old_tfp = snapshot["tfp"]
    error = None
    try:
        result["tfp"] = feeds.sf_fed(old_tfp, today)
    except Exception as exc:
        error = failure(exc)
    def components(source):
        return {q: values for q, *values in source["components"]}
    checks["tfp"] = intake.status("dtfp_util", "Q", components(old_tfp), components(result["tfp"]), today,
                                  old_tfp.get("fetched"), old_checks.get("tfp", {}), error)

    # Existing aliases for the same survey series must always use one response.
    cache = {}
    for key in dict.fromkeys([*PRIORITY, *(series if include_legacy else [])]):
        if key in series:
            old = series[key]
        elif key in NEW:
            fid, title = NEW[key]
            old = dict(id=fid, freq="Q", start="2003Q4", values=[],
                       units="Index 2017=100, Seasonally Adjusted",
                       title=f"Nonfarm Business Sector: {title} for All Workers")
        else:
            continue
        fid = old["id"]
        if fid not in cache:
            try:
                cache[fid] = (feeds.fred(fid, today), None)
            except Exception as exc:
                cache[fid] = (None, failure(exc))
        rows, error = cache[fid]
        if not error:
            try:
                series[key] = intake.validate_series(key, old, rows, today)
            except Exception as exc:
                error = failure(exc)
        backup = False
        if error and key in PRIORITY and bls_backup.supports(fid) and old["values"]:
            try:
                series[key] = bls_backup.update(key, old, today, feeds.get)
                backup, error = True, None
            except Exception as exc:
                error += " / BLS: " + failure(exc)
        checks[key] = intake.status(fid, old["freq"], intake.series_points(old),
                                    intake.series_points(series.get(key, old)), today, old.get("fetched"),
                                    old_checks.get(key, {}), error)
        if backup:
            checks[key]["via"] = "BLS recent history"
    reconcile(series, snapshot, checks, today)

    if include_legacy:
        daily = snapshot["tipsLatestDaily"]
        error = None
        try:
            result["tipsLatestDaily"] = intake.daily_point(feeds.fred("DFII10", today), daily, today)
        except Exception as exc:
            error = failure(exc)
        new = result["tipsLatestDaily"]
        prev = old_checks.get("tipsLatestDaily", {})
        checks["tipsLatestDaily"] = intake.status("DFII10", "D", {daily["date"]: daily["value"]},
                                                 {new["date"]: new["value"]}, today, prev.get("fetched"), prev, error)
    if any(row["status"] == "ok" for row in checks.values()):
        result["asOf"] = str(today)
    return result


def report(snapshot, previous_news):
    """Track actual release detections in a rolling seven-day window."""
    today = dt.date.fromisoformat(snapshot["intake"]["checked"])
    since = str(today - dt.timedelta(days=6))
    releases = previous_news.get("detected", {r: previous_news.get("since", "") for r in previous_news.get("new", [])})
    releases = {k: v for k, v in releases.items() if since <= v <= str(today)}
    changes, problems, stale = [], [], []
    for key, row in snapshot["intake"]["sources"].items():
        title = f"{key} ({row['id']})"
        if row.get("error"):
            problems.append(f"{title}: {row['error']}. Retaining prior data.")
        if row["stale"]:
            stale.append(f"{title}: {row['period'] or 'no observations'}")
        if row["added"] or row["revised"]:
            changes.append(f"{title}: {row['added']} added, {row['revised']} revised. Latest {row['period']} = {row['value']}.")
        if row["added"] and row["previousPeriod"] and row["period"] > row["previousPeriod"]:
            release = next((name for pat, name in RELEASES if re.match(pat, row["id"])), None)
            if release:
                releases[release] = str(today)
    news = dict(asOf=str(today), since=since, new=list(releases), detected=releases, problems=problems)
    log = [f"# Fetch log, {today} (Tokyo)"]
    # health.py reads everything after the Problems heading.
    for section, items in [("Changes", changes), ("Older observations", stale), ("Problems", problems)]:
        log.extend(["", f"## {section}", *[f"- {item}" for item in items or ["None."]]])
    return news, "\n".join(log) + "\n"


def save(path, content):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def main(data=DATA, feeds=None, today=None, *, include_legacy=False):
    today = today or dt.datetime.now(ZoneInfo("Asia/Tokyo")).date()
    snapshot = refresh(json.loads((data / "data.json").read_text()), feeds or Feeds(), today, include_legacy=include_legacy)
    try:
        previous = json.loads((data / "news.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        previous = {}
    news, log = report(snapshot, previous)
    for name, obj in [("news.json", news), ("data.json", snapshot)]:
        save(data / name, json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False))
    save(data / "fetch-log.md", log)
    print(log)
    if news["problems"]:
        print(f"::warning::{len(news['problems'])} sources unavailable. See data/fetch-log.md.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--include-legacy", action="store_true", help="also check feeds retained for the retired tracker")
    main(include_legacy=parser.parse_args().include_legacy)
