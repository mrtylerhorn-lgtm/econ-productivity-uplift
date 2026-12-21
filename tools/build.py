"""Build a self-contained dashboard fragment and a small homepage summary."""
import argparse
import csv
from datetime import datetime, date
from html import escape
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from productivity import model

ROOT = Path(__file__).resolve().parents[1]
DATA, SITE = ROOT / "data", ROOT / "site"


def day(iso):
    return date.fromisoformat(iso).strftime("%d %b %Y").lstrip("0")


def summarize(m):
    years, tfp, survey=m['annualGrowth'],m['drivers']['1'],m['adoption']['use']
    headline=(f'Four-quarter growth in output per hour was {years["current"]:.2f}% in {years["end"]} '
              f'and {years["prior"]:.2f}% in {years["priorEnd"]}.')
    return dict(snapshot=m['snapshot'], headline=headline,
                latest=years['end'], fourQuarterGrowth=years['current'],
                priorFourQuarterGrowth=years['prior'], priorEnd=years['priorEnd'],
                surveyQuarter=survey['end'], use=survey['series'][0][-1], daily=survey['series'][1][-1],
                driverQuarter=tfp['end'], adjustedTFPContribution4Q=tfp['rows'][-1][1],
                industryQuarter=m['sectors']['end'],readings=[
                    ['Output per hour',f'{years["current"]:.2f}%',f'Four-quarter change through {years["end"]}'],
                    ['Reported generative AI use for work',f'{survey["series"][0][-1]:.1f}%',f'Employed adults aged 18–64 · {survey["end"]}'],
                    ['Utilization-adjusted TFP contribution',f'{tfp["rows"][-1][1]:.2f} pp',f'Annual rate · {tfp["start"]} – {tfp["end"]}'],
                ])


def history(f):
    # Keep the original fixed-period readings in productivity-history.csv unchanged.
    file = DATA / "productivity-readings.csv"
    cols = [k for k in f if k not in ("headline", "readings")]
    rows = {}
    if file.exists():
        with file.open() as fp:
            rows = {row["snapshot"]: row for row in csv.DictReader(fp)}
    rows[f["snapshot"]] = {k: round(f[k], 6) if isinstance(f[k], float) else f[k] for k in cols}
    with file.open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=cols, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows[t] for t in sorted(rows))


def register(m):
    rows = []
    for key, x in m["sources"].items():
        event = x["event"]
        if event:
            changes = [f'{event[k]} {name}' for k, name in [("added","new"),("revised","revised")] if event.get(k)]
            note = day(event["date"]) + " · " + ", ".join(changes)
        else:
            note = "—"
        src = (f'<a class="external" href="{escape(x["url"])}">{escape(x["name"])}</a>'
               f'<small>{escape(x["org"])} · {escape(x["id"])}</small>')
        fetched = day(x["fetched"]) if x["fetched"] else "See vintage"
        flag = f'<b class="late">{x["state"]}</b>' if x["state"] else ""
        if x.get("via"):
            fetched += "<small>Recent BLS data</small>"
        rows.append(f'<tr id="source-{key}"><th scope="row">{src}</th>'
                    f'<td>{x["period"]}</td><td>{fetched}{flag}</td><td>{note}</td></tr>')
    return "".join(rows)


def fallback(m):
    rows=list(m['annualGrowth']['rates'].items())[-(4*m['defaultYears']+1):]
    html = "".join(f"<tr><th>{q}</th><td>{v:.2f}%</td></tr>" for q,v in reversed(rows))
    return ("<h2>Output per hour</h2><table><caption>U.S. nonfarm businesses · BLS</caption>"
            "<thead><tr><th>Quarter</th><th>Change from one year earlier</th></tr></thead>"
            f"<tbody>{html}</tbody></table>")


def scheduled_releases(path, today):
    """Only the next relevant releases, with dates in US Eastern time."""
    try:
        cal = json.loads(path.read_text())
        if not 0 <= (today-date.fromisoformat(cal["asOf"])).days <= 4:
            return ""
        failures = {note[:3] for note in cal["notes"] if "not read" in note}
        rows = sorted(cal["rows"])
        dates = []
        for match, agency, label, url in (
                ("Productivity and Costs", "BLS", "Output per hour", "https://www.bls.gov/schedule/news_release/prod2.htm"),
                ("Employment Situation", "BLS", "Industry hours", "https://www.bls.gov/schedule/news_release/empsit.htm"),
                ("GDP by industry", "BEA", "Industry value added", "https://www.bea.gov/news/schedule")):
            if agency in failures:
                continue
            entry = next(((d, title) for d, title, _ in rows
                          if date.fromisoformat(d)>=today and match in title and f"({agency})" in title), None)
            if entry:
                d, title = entry
                dates.append((d, f'<li><time datetime="{d}">{day(d)}</time><span><a href="{url}">{label}</a>'
                                 f'<span>{escape(title)}</span></span></li>'))
        if dates:
            return ('<details id="releases"><summary>Scheduled U.S. releases</summary>'
                    '<p>Next scheduled dates in U.S. Eastern time. Figures appear here after the source updates.</p>'
                    '<ul>'+''.join(row for _,row in sorted(dates))+'</ul></details>')
    except (OSError, TypeError, KeyError, ValueError):
        pass
    return ""


def render(m, f):
    warnings = [x for x in m["sources"].values() if x["state"]]
    warning = ""
    if warnings:
        n = len(warnings)
        warning = (f'<p class="warning"><a href="#sources">{n} source{"s" if n!=1 else ""} '
                   f'{"have" if n!=1 else "has"} delayed checks or older data.</a> '
                   'Figures below use the last available observations.</p>')
    if not m["coherent"]:
        warning += '<p class="warning">The output and hours releases do not yet reconcile with the published index. The inputs view is paused.</p>'
    parts = {"css": (SITE/"productivity.css").read_text(), "script": (SITE/"productivity.js").read_text(),
             "fallback": fallback(m), "warning": warning, "checked": day(m["checked"]),
             "calendar": scheduled_releases(DATA/"calendar.json",datetime.now(ZoneInfo("America/New_York")).date()),
             "headline": escape(f["headline"]), "sources": register(m), "vintage": escape(m["vintage"]),
             "json": json.dumps(m, separators=(",",":"), allow_nan=False, ensure_ascii=False).replace("<","\\u003c")}
    page = (SITE/"template.html").read_text()
    for key, value in parts.items():
        page = page.replace("@@" + key + "@@", value)
    if "@@" in page:
        raise ValueError("Unresolved template field")
    return page


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-only", action="store_true")
    parser.add_argument("--log-history", action="store_true")
    args = parser.parse_args()
    m = model(json.loads((DATA/"data.json").read_text()), datetime.now(ZoneInfo("Asia/Tokyo")).date())
    f = summarize(m)
    (DATA/"facts.json").write_text(json.dumps(f, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    lines = [f["headline"]] + [" · ".join(t) for t in f["readings"]]
    (DATA/"facts.txt").write_text("\n".join(lines)+"\n")
    if args.log_history:
        history(f)
    if not args.data_only:
        (SITE/"index.html").write_text(render(m, f))
    print(*lines, sep="\n")


if __name__ == "__main__":
    main()
