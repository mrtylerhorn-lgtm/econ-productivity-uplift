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
# Collected for the daily readings file, but no longer shown on the page.
UNSHOWN = ("ai_use_work", "ai_daily_work", "ai_timesave")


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
                    ['Average growth, 2007–2019',f'{m["pace"]["baseline"]:.2f}%','Annual rate · Q4 2007 – Q4 2019'],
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
        if key in UNSHOWN:
            continue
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


def signed(v, digits=1):
    text = f"{abs(v):.{digits}f}"
    return text if float(text) == 0 else ("+" if v > 0 else "−") + text


def number(v, digits=1):
    return signed(v, digits).lstrip("+")


def points(v):
    text = number(v)
    return text + (" point" if text.lstrip("−") == "1.0" else " points")


def pace_section(m):
    r = m["pace"]
    rows = [("Last year", r["one"], 1), ("Last three years", r["three"], 1), ("Since 2019", r["since"], 1)]
    rows += [(name, v, 0) for name, v in r["eras"]]
    top = max(max(v for _, v, _ in rows), .1)
    bars = "".join(f'<tr{" class=now" if now else ""}><th scope="row">{name}</th><td><i style="width:{max(v,0)/top*100:.1f}%"></i></td>'
                   f'<td>{number(v)}%</td></tr>' for name, v, now in rows)
    count = "none" if r["faster"] == 0 else str(r["faster"])
    notes = [f'Of the {r["windows"]} three-year stretches inside 2007–2019, {count} matched the latest three years.']
    if r["aboveSince"]:
        notes.append(f'Growth over four quarters has been above the 2007–2019 average in every quarter since {r["aboveSince"]}.')
    gap = r["one"]-r["prior"]
    notes.append(f'The last year was {"faster" if gap > .05 else "slower" if gap < -.05 else "about as fast"} '
                 f'{"as" if abs(gap) <= .05 else "than"} the year before ({number(r["one"])}% and {number(r["prior"])}%).')
    return (f'<div class="split"><table class="pace"><caption>Growth in output per hour, annual rate, through {r["end"]}</caption>'
            f'<tbody>{bars}</tbody></table><div class="notes"><p>{" ".join(notes)}</p>'
            '<p>Three years is still a short window. Productivity data are noisy and get revised, and recessions and recoveries move them too.</p></div></div>')


def change_table(caption, heads, rows, first=1):
    """The last column is a change in percentage points, drawn from a shared zero line."""
    span = max(abs(row[-1]) for row in rows) or 1
    low = max(0, -min(row[-1] for row in rows))
    high = max(0, max(row[-1] for row in rows))
    zero = low/(low+high or 1)*100
    body = ""
    for row in rows:
        v = row[-1]
        width = abs(v)/(low+high or span)*100
        left = zero-width if v < 0 else zero
        cells = "".join(f"<td>{c}</td>" for c in row[1:-1])
        body += (f'<tr><th scope="row">{row[0]}</th>{cells}<td class="delta"><div><span>{signed(v)}</span>'
                 f'<i><b class="{"down" if v < 0 else "up"}" style="left:{left:.1f}%;width:{width:.1f}%"></b><u style="left:{zero:.1f}%"></u></i></div></td></tr>')
    head = "".join(f'<th scope="col">{h}</th>' for h in heads)
    return f'<table class="change"><caption>{caption}</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def accounting_section(m):
    r = m["accounting"]
    total, *parts = r["rows"]
    lead = max(parts, key=lambda row: row[3])
    tfp = parts[-1]
    direction = "faster" if total[3] >= 0 else "slower"
    text = f'Business-sector productivity grew {points(abs(total[3]))} a year {direction} than in 2007–2019. '
    if total[3] > 0 and lead[3] > 0:
        text += f'The largest contribution to that change is {lead[0].lower().replace("tfp", "TFP")}, at {points(lead[3])}. '
    one, two, three = r["tfp"]
    text += (f'Adjusted total factor productivity (TFP) measures output growth that capital, worker skills and harder use of both do not explain. It averaged {number(one)}% a year '
             f'over the last year, {number(two)}% over two years and {number(three)}% over three, compared with {number(tfp[1])}% in 2007–2019.')
    table = change_table(f'Percentage points a year · {r["start"]} – {r["end"]} compared with 2007–2019',
                         ["Source of growth", "2007–2019", "Last 3 years", "Change"],
                         [[n, number(a), number(b), c] for n, a, b, c in r["rows"]])
    limit = ('A flat reading would not rule AI out. AI can also raise output through new equipment or stronger demand, and those gains land in the other rows. '
             f'Information equipment and software of every kind added {points(r["it"][1])} a year, compared with {number(r["it"][0])} in 2007–2019.')
    return f'<h3>Are businesses getting more from the same inputs?</h3><p>{text}</p>{table}<p class="limit">{limit}</p>'


def industry_section(m):
    r = m["industries"]
    top, *others = r["rows"]
    word = "rose" if top[4] >= 0 else "fell"
    text = (f'{top[0]} has the highest AI use of the six. Its growth {word} by {points(abs(top[4]))} a year from its own 2007–2019 pace. '
            f'The changes in the other five ranged from {signed(min(o[4] for o in others))} to {signed(max(o[4] for o in others))} points.')
    if top[2] >= max(o[2] for o in others):
        text += f' {top[0]} was also the fastest of the six before the pandemic, so AI is only one possible reason for its lead.'
    table = change_table(f'Real value added per paid hour, annual rate · {r["start"]} – {r["end"]} compared with 2007–2019',
                         ["Industry", "AI use", "2007–2019", "Last 3 years", "Change"],
                         [[n, f"{u:.0f}%", number(a)+"%", number(b)+"%", c] for n, u, a, b, c in r["rows"]])
    limit = (f'AI use is the average share of workers reporting it for their jobs from {r["waves"][0]} to {r["waves"][1]}. '
             'Six industries are too few for a statistical test. They are the ones with matching categories in all three sources.')
    return f'<h3>Did the industries using AI most speed up most?</h3><p>{text}</p>{table}<p class="limit">{limit}</p>'


def study_section(a):
    rows = "".join(f'<tr><th scope="row"><a class="external" href="{escape(x["url"])}">{escape(x["who"])}</a><small>{escape(x["date"])}</small></th>'
                   f'<td>{escape(x["test"])}</td><td>{escape(x["finding"])}</td><td><b>{escape(x["reading"])}</b></td></tr>' for x in a["studies"])
    return ('<h3>What have economists found?</h3><p>These studies use national or industry data and ask about output. Worker surveys and single-company results are left out.</p>'
            '<table class="studies"><thead><tr><th scope="col">Study</th><th scope="col">Test</th><th scope="col">Finding</th><th scope="col">Our reading</th></tr></thead>'
            f'<tbody>{rows}</tbody></table><p class="limit">Studies reviewed {day(a["reviewed"])}. This list and the answer above are updated by hand. '
            'Anthropic makes Claude, the AI model that helps build this page.</p>')


def pace_answer(r):
    return (f'Output per hour grew {number(r["three"])}% a year over the last three years and {number(r["one"])}% over the last year. '
            f'It averaged {number(r["baseline"])}% from 2007 to 2019.')


def render(m, f):
    a = json.loads((SITE/"attribution.json").read_text())
    warnings = [x for key, x in m["sources"].items() if x["state"] and key not in UNSHOWN]
    page_data = {k: v for k, v in m.items() if k not in ("adoption", "pace", "accounting", "industries")}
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
             "pace_answer": m["pace"]["answer"], "pace_text": pace_answer(m["pace"]), "pace": pace_section(m),
             "ai_answer": escape(a["answer"]), "ai_text": escape(a["summary"]), "reviewed": day(a["reviewed"]),
             "accounting": accounting_section(m), "industries": industry_section(m), "studies": study_section(a),
             "json": json.dumps(page_data, separators=(",",":"), allow_nan=False, ensure_ascii=False).replace("<","\\u003c")}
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
