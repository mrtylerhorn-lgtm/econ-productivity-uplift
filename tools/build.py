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
CHART_START = "Q4 2007"  # the chart opens at the start of the comparison cycle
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
    rates=list(m['annualGrowth']['rates'].items())
    rows=rates[[q for q, _ in rates].index(CHART_START):]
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
    rows = [(name, v, 0) for name, v in r["cycles"]]
    rows += [("Since Q4 2019", r["cycle"], 1), ("Since Q4 2022", r["ai"], 1)]
    top = max(max(v for _, v, _ in rows), .1)
    bars = "".join(f'<tr{" class=now" if now else ""}><th scope="row">{name}</th><td><i style="width:{max(v,0)/top*100:.1f}%"></i></td>'
                   f'<td>{number(v)}%</td></tr>' for name, v, now in rows)
    def noise(clear):
        return "larger than" if clear else "within"
    gap = r["startGap"]
    start = (f'Output per hour was then {number(abs(gap))}% {"above" if gap >= 0 else "below"} its 2007–2019 trend, so growth is '
             + ('not being measured from an unusual low.' if gap > -1 else 'being measured from a low point.'))
    periods = [
        ("Since Q4 2019", "The current business cycle. Productivity swings with recessions and recoveries, so we measure from one peak to the next, "
         "as the BLS does. This cycle has no closing peak yet, so its average can still move."),
        ("Since Q4 2022", f"The generative AI period. ChatGPT came out on November 30, 2022, so this is the last quarter before it could affect output. {start}"),
        ("Q4 2007 – Q4 2019", "The comparison. It is the last complete cycle, and it ended before both the pandemic and generative AI."),
    ]
    reasons = "".join(f"<div><dt>{name}</dt><dd>{text}</dd></div>" for name, text in periods)
    checks = "".join(f'<tr><th scope="row">{name}</th><td>{number(v)}%</td><td>{signed(r["cycle"]-v)}</td><td>{signed(r["ai"]-v)}</td></tr>'
                     for name, v in r["baselines"])
    return (f'<div class="split"><table class="pace"><caption>Growth in output per hour, annual rate. Cycles run from peak to peak. Latest data {r["end"]}</caption>'
            f'<tbody>{bars}</tbody></table><div><h3>Why these periods</h3><dl class="reasons">{reasons}</dl></div></div>'
            '<div class="check"><h3>Does the answer depend on the comparison?</h3>'
            '<p>The 2007–2019 cycle was slow, which makes the present look better. '
            f'The gap from the 1948–2019 average is {signed(r["cycle"]-r["baselines"][-1][1])} points since Q4 2019 and {signed(r["ai"]-r["baselines"][-1][1])} since Q4 2022. '
            'The answer at the top is about the last cycle only.</p>'
            '<table class="baselines"><caption>Percentage points a year above or below each average</caption>'
            '<thead><tr><th scope="col">Compared with</th><th scope="col">Average</th><th scope="col">Since Q4 2019</th><th scope="col">Since Q4 2022</th></tr></thead>'
            f'<tbody>{checks}</tbody></table>'
            f'<p class="limit">Against 2007–2019, the change since Q4 2022 is {noise(r["aiClear"])} the margin of error for quarterly swings, '
            f'and the change since Q4 2019 is {noise(r["cycleClear"])} it. The margin is two standard errors, adjusted for correlation between quarters.</p></div>')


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
    lead, tfp = max(parts, key=lambda row: row[3]), parts[-1]
    text = (f'Since Q4 2022, business-sector productivity has grown {points(abs(total[3]))} a year {"faster" if total[3] >= 0 else "slower"} than in 2007–2019. ')
    text += 'Adjusted total factor productivity (TFP) is the growth that equipment, worker skills and harder use of both do not explain. '
    if lead is tfp and tfp[3] > 0:
        text += 'It made the largest contribution to the change. '
    elif lead[3] > 0:
        text += f'The largest contribution to the change was {lead[0].lower()}, at {points(lead[3])}. '
    text += (f'The change in adjusted TFP is {signed(tfp[3])}, {"larger than" if r["tfpClear"] else "within"} the margin of error. '
             f'Its 1948–2019 average was {number(r["tfpLong"])}%, compared with {number(tfp[2])}% since Q4 2022.')
    table = change_table(f'Percentage points a year · Since Q4 2022 (through {r["end"]}) compared with Q4 2007 – Q4 2019',
                         ["Source of growth", "2007–2019", "Since Q4 2022", "Change"],
                         [[n, number(a), number(b), c] for n, a, b, c in r["rows"]])
    best = max(r["years"], key=lambda y: y[1])
    def year(y):
        return y[0] if y[2] == 4 else f'{y[0]}, first {y[2]} quarter{"s" if y[2] > 1 else ""}'
    cells = "".join(f'<div><dt>{year(y)}</dt><dd>{number(y[1])}%</dd></div>' for y in r["years"])
    timing = 'If AI were behind the gain, it should build as more businesses adopt the technology. '
    timing += (f'The strongest year was {best[0]}' + (', the first after ChatGPT’s release.' if best[0] == "2023" else '.'))
    limit = ('A flat reading would not rule AI out. AI can also raise output through new equipment or stronger demand, and those gains land in the other rows. '
             f'Information equipment and software of every kind added {points(r["it"][1])} a year since Q4 2022, compared with {number(r["it"][0])} in 2007–2019.')
    return (f'<h3>Are businesses getting more from the same inputs?</h3><p>{text}</p>{table}'
            f'<h4>Adjusted TFP growth by calendar year, annual rate</h4><dl class="years">{cells}</dl><p>{timing}</p><p class="limit">{limit}</p>')


def industry_section(m):
    r = m["industries"]
    top, *others = r["rows"]
    word = "risen" if top[4] >= 0 else "fallen"
    text = (f'{top[0]} has the highest AI use of the six. Since Q4 2022 its growth has {word} by {points(abs(top[4]))} a year from its own 2007–2019 pace. '
            f'The changes in the other five ranged from {signed(min(o[4] for o in others))} to {signed(max(o[4] for o in others))}.')
    if top[2] >= max(o[2] for o in others):
        text += f' {top[0]} was also the fastest of the six in 2007–2019, so AI is only one possible reason for its lead.'
    rest = [v for name, v in r["cycle"].items() if name != top[0]]
    text += (f' Measured from Q4 2019 instead, to include the pandemic slump and rebound together, the change is {signed(r["cycle"][top[0]])} for '
             f'{top[0].lower()} and {signed(min(rest))} to {signed(max(rest))} for the others.')
    table = change_table(f'Real value added per paid hour, annual rate · Since Q4 2022 (through {r["end"]}) compared with Q4 2007 – Q4 2019',
                         ["Industry", "AI use", "2007–2019", "Since Q4 2022", "Change"],
                         [[n, f"{u:.0f}%", number(a)+"%", number(b)+"%", c] for n, u, a, b, c in r["rows"]])
    limit = (f'The matched industry data start in 2006, so 2007–2019 is the only complete cycle available. AI use is the average share of workers reporting it '
             f'for their jobs across four quarterly surveys, {r["waves"][0]} to {r["waves"][1]}, because one survey has few workers in each industry. '
             'Six industries are too few for a statistical test.')
    return f'<h3>Did the industries using AI most speed up most?</h3><p>{text}</p>{table}<p class="limit">{limit}</p>'


def study_section(a):
    rows = "".join(f'<tr><th scope="row"><a class="external" href="{escape(x["url"])}">{escape(x["who"])}</a><small>{escape(x["date"])}</small></th>'
                   f'<td>{escape(x["test"])}</td><td>{escape(x["finding"])}</td><td><b>{escape(x["reading"])}</b></td></tr>' for x in a["studies"])
    return ('<h3>What have economists found?</h3><p>These studies use national or industry data and ask about output. Worker surveys and single-company results are left out.</p>'
            '<table class="studies"><thead><tr><th scope="col">Study</th><th scope="col">Test</th><th scope="col">Finding</th><th scope="col">Our reading</th></tr></thead>'
            f'<tbody>{rows}</tbody></table><p class="limit">Studies reviewed {day(a["reviewed"])}. This list and the answer above are updated by hand. '
            'Anthropic makes Claude, the AI model that helps build this page.</p>')


def pace_answer(r):
    return (f'Output per hour has grown {number(r["cycle"])}% a year since the last business-cycle peak in Q4 2019, compared with {number(r["baseline"])}% in the '
            f'previous cycle. Since ChatGPT’s release in Q4 2022 it has grown {number(r["ai"])}%. The 1948–2019 average was {number(r["baselines"][-1][1])}%.')


def page_drivers(r):
    """The same two reasoned periods in the interactive accounting view."""
    result = {}
    for key, start in (("ai", "Q1 2023"), ("cycle", "Q1 2020")):
        total, *rows = r["periods"][key]
        result[key] = dict(start=start, end=r["end"], priorStart="Q1 2008", priorEnd="Q4 2019",
                           total=total[2], prior=total[1], rows=[[n, now, before, c] for n, before, now, c in rows])
    return result


def render(m, f):
    a = json.loads((SITE/"attribution.json").read_text())
    warnings = [x for key, x in m["sources"].items() if x["state"] and key not in UNSHOWN]
    page_data = {k: v for k, v in m.items() if k not in ("adoption", "pace", "accounting", "industries", "sectors", "horizons")}
    page_data["drivers"] = page_drivers(m["accounting"])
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
