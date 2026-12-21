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
    p, t, a = m["trends"]["2023-base"], m["drivers"]["2023-base"], m["adoption"]["use"]
    verdict = ("Growth has picked up" if p["gap"] > .005 else
               "Growth has slowed" if p["gap"] < -.005 else "Growth is close to trend")
    headline = (f'Output per hour grew {p["rate"]:.2f}% a year from Q4 2023 to {p["end"]}, '
                f'compared with {p["trend"]:.2f}% in 2004–19. These figures can’t tell us how much AI contributed.')
    return dict(snapshot=m["snapshot"], verdict=verdict, headline=headline,
                latest=p["end"], pace=p["rate"], baseline=p["trend"], gap=p["gap"],
                surveyQuarter=a["end"], use=a["series"][0][-1], daily=a["series"][1][-1],
                driverQuarter=t["end"], adjustedTFP=t["rows"][-1][1], industryQuarter=m["sectors"]["end"],
                readings=[
                    ["Output per hour", f'{p["rate"]:.2f}%', f'Annual growth from Q4 2023 to {p["end"]}'],
                    ["Generative AI at work", f'{a["series"][0][-1]:.1f}%', f'Employed adults aged 18–64 · {a["end"]}'],
                    ["Adjusted productivity (TFP)", f'{t["rows"][-1][1]:.2f}%', f'Annual growth from Q4 2023 to {t["end"]}'],
                ])


def history(f):
    # The discontinued probability scores have their own frozen history.csv.
    file = DATA / "productivity-history.csv"
    cols = [k for k in f if k not in ("headline", "verdict", "readings")]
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
    rows = m["trends"]["2023-base"]
    html = "".join(f"<tr><th>{q}</th><td>{a:.2f}%</td><td>{b:.2f}%</td></tr>"
                   for q, a, b in zip(rows["labels"], *rows["series"]))
    return ("<h2>Output per hour</h2><table><caption>Cumulative change since Q4 2023</caption>"
            "<thead><tr><th>Quarter</th><th>Actual</th><th>2004–19 trend</th></tr></thead>"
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
