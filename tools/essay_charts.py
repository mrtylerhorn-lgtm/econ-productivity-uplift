"""Build self-contained editorial figures from <!-- chart:slug --> markers.
See docs/essay-charts.md. The site builder calls expand on each reading page.
"""
import hashlib
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "site" / "imbalance"
MARKER = re.compile(r"<!--\s*chart:([a-z0-9-]+)\s*-->")


def esc(text):
    return html.escape(str(text), quote=True)


def pct(n):
    return f"{n:.6f}".rstrip("0").rstrip(".") + "%"


def money(n):
    return f"${n:,}"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def table(summary, headings, rows):
    head = "".join(f'<th scope="col">{esc(v)}</th>' for v in headings)
    body = ""
    for key, *cells in rows:
        values = "".join(f"<td>{esc(v)}</td>" for v in cells)
        body += f'<tr><th scope="row">{esc(key)}</th>{values}</tr>'
    return (f'<details class="ec-data"><summary>{esc(summary)}</summary>'
            f'<div tabindex="0" role="region" aria-label="{esc(summary)}">'
            f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></details>')


def grid(ticks, bottom, top, label, base=0):
    lines = ""
    for tick in ticks:
        y = pct((top - tick) * 100 / (top - bottom))
        extra = " ec-base" if tick == base else ""
        lines += f'<div class="ec-rule{extra}" style="top:{y}"><span>{esc(label(tick))}</span></div>'
    return lines


def years_axis(years):
    axis = ""
    for i, year in enumerate(years):
        x = pct((year - years[0]) * 100 / (years[-1] - years[0]))
        thin = " ec-skip" if i % 2 and i != len(years)-1 else ""
        if len(years) > 5 and i == len(years)-2:
            thin = " ec-skip"
        axis += f'<span class="ec-year{thin}" style="left:{x}">{year}</span>'
    return axis


def income_paths(d):
    # This original exists as SVG only. Keep both polylines in the exact
    # native coordinate system, with no inversion into spurious observations.
    series = d["series"]
    drawing, labels, paths, endpoints = "", "", [], []
    for i, name in enumerate(("Japan", "Poland")):
        item = series[name]
        points = item["points"]
        check(re.fullmatch(r"[\d., ]+", points) and len(points.split()) == 37, "Invalid original path")
        paths.append(points)
        drawing += f'<polyline class="ec-line s{i}" points="{points}" vector-effect="non-scaling-stroke"/>'
        start, end = money(item["start1990"]), money(item["end2026"])
        endpoints.append([name, start, end])
        y1, y2 = [float(pt.split(",")[1]) for pt in (points.split()[0], points.split()[-1])]
        labels += (f'<span class="ec-start s{i}" style="top:{pct((y1-53)/2.97)}">{name} <b>{start}</b></span>'
                   f'<span class="ec-pin s{i}" style="left:0;top:{pct((y1-53)/2.97)}"></span>'
                   f'<span class="ec-pin s{i}" style="left:100%;top:{pct((y2-53)/2.97)}"></span>'
                   f'<span class="ec-end s{i}" style="top:{pct((y2-53)/2.97)}">{name} <b>{end}</b></span>')
    gap = paths[0]+" "+" ".join(reversed(paths[1].split()))
    axes = grid(range(0, 60001, 10000), 0, 66000, lambda t: f"${t//1000}k" if t else "$0")
    years = years_axis([1990,1995,2000,2005,2010,2015,2020,2026])
    plot = f"""<div class="ec-plane ec-paths" role="img" aria-label="{esc(d['alt'])}">
      {axes}<svg class="ec-lines" viewBox="68 53 540 297" preserveAspectRatio="none" aria-hidden="true">
      <polygon class="ec-gap" points="{gap}"/>{drawing}</svg>{labels}{years}</div>"""
    rows = "".join(f'<tr class="s{i}"><th scope="row">{a}</th><td>{b}</td><td>{c}</td></tr>'
                   for i,(a,b,c) in enumerate(endpoints))
    plot += ('<table class="ec-mobile" aria-label="GDP per person at each endpoint"><thead>'
             '<tr><th>GDP per person</th><th>1990</th><th>2026 est.</th></tr></thead>'
             f'<tbody>{rows}</tbody></table>')
    return plot, ""


def relative_gdp(d):
    """Show two countries against a common, contemporaneous PPP benchmark."""
    rows = d["rows"]
    check(d["columns"] == ["Year", "United States", "Japan", "Poland"],
          "Unexpected PPPPC column order")
    check(len(rows) == 37 and all(len(row) == 4 and row[0] == 1990+i
          and all(number(v) and v > 0 for v in row[1:]) for i,row in enumerate(rows)),
          "Expected complete 1990–2026 GDP per capita levels")
    shares = [(100*jp/us, 100*pl/us) for _,us,jp,pl in rows]
    check(all(0 < v < 100 for pair in shares for v in pair), "Out of range for a 100% reference")
    axes = grid(range(0,101,20),0,100,lambda t:f"{t}%",base=100)
    years = years_axis([1990,1995,2000,2005,2010,2015,2020,2026])
    shapes, labels, mobile = "", "", ""
    for i, name in enumerate(d["columns"][2:]):
        points = " ".join(f"{j},{100-pair[i]:.6f}" for j,pair in enumerate(shares))
        if i==0:
            shapes += f'<polygon class="ec-shortfall" points="0,0 {points} 36,0"/>'
        shapes += f'<polyline class="ec-line s{i}" points="{points}" vector-effect="non-scaling-stroke"/>'
        start, end = shares[0][i], shares[-1][i]
        labels += (f'<span class="ec-pin s{i}" style="left:0;top:{pct(100-start)}"></span>'
                   f'<span class="ec-start s{i}">{name} <b>{start:.1f}%</b></span>'
                   f'<span class="ec-pin s{i}" style="left:100%;top:{pct(100-end)}"></span>'
                   f'<span class="ec-end s{i}" style="top:{pct(100-end)}">{name} <b>{end:.1f}%</b></span>')
        mobile += (f'<tr class="s{i}"><th scope="row">{name}</th>'
                   f'<td>{start:.1f}%</td><td>{end:.1f}%</td></tr>')
    plot = f"""<div class="ec-plane ec-relative" role="img" aria-label="{esc(d['alt'])}">
      {axes}<span class="ec-us">United States</span>
      <svg class="ec-lines" viewBox="0 0 36 100" preserveAspectRatio="none" aria-hidden="true">{shapes}</svg>
      {labels}{years}</div>
      <table class="ec-mobile" aria-label="GDP per person relative to the United States">
      <thead><tr><th>U.S. = 100%</th><th>1990</th><th>2026 est.</th></tr></thead>
      <tbody>{mobile}</tbody></table>"""
    # Show all three sources at the precision used in the essay. The level
    # comparison uses unrounded, same-year amounts, never the display strings.
    body = ""
    for (year,us,jp,pl), (jp_share,pl_share) in zip(rows,shares):
        cells = ""
        for value,ratio in ((jp,jp_share),(pl,pl_share),(us,100)):
            level = money(round(value/10)*10)
            percent = f"{ratio:.1f}%" if ratio != 100 else "100%"
            cells += (f'<td data-reading="{percent}"><b>{level}</b>'
                      f'<span>{percent}</span></td>')
        stamp = str(year) + (" est." if year==2026 else "")
        body = f'<tr><th scope="row">{stamp}</th>{cells}</tr>' + body
    data = f"""<details class="ec-data ec-ppp"><summary>View annual figures, 1990–2026</summary>
      <div tabindex="0" role="region" aria-label="Annual GDP per person, most recent first">
      <table><caption>Current international dollars, rounded to the nearest $10. Percentages use the unrounded figures.</caption>
      <thead><tr><th scope="col">Year</th><th scope="col">Japan</th><th scope="col">Poland</th>
      <th scope="col">U.S.</th></tr></thead><tbody>{body}</tbody></table></div></details>"""
    return plot, data



def ranking(d):
    rows, ref = d["rows"], d["baseline"]
    check(rows and all(len(r)==3 and number(r[1]) and r[1]>=0 for r in rows), "Invalid bar")
    check(len(set(r[0] for r in rows)) == len(rows), "Duplicate bar")
    values = {r[0]:r[1] for r in rows}
    peak = max(values.values())
    check(peak>0 and ref in values and values[ref]>0, "No baseline or scale")
    check(all(a[1]>=b[1] for a,b in zip(rows, rows[1:])), "Keep ranking descending")
    check(all((r[0]==ref)==(r[2]=="baseline") for r in rows), "Wrong comparison row")
    axis = pct(100*values[ref]/peak)
    bars = ""
    for name, value, delta in rows:
        css = "ec-ref" if name == ref else "ec-est" if name == d.get("estimate") else ""
        gap = "Base" if name==ref else delta
        bars += (f'<tr class="{css}"><th scope="row">{esc(name)}</th>'
                 f'<td aria-hidden="true"><i style="width:{pct(100*value/peak)}"></i></td>'
                 f'<td>{money(value)}</td><td>{esc(gap)}</td></tr>')
    return (f'<table class="ec-rank" style="--ref:{axis}" aria-label="{esc(d["measure"])}">'
            f'<thead><tr><th>Place</th><th aria-hidden="true"></th><th>{esc(d["unit"])}</th>'
            f'<th>vs. {esc(ref)}</th></tr></thead><tbody>{bars}</tbody></table>', "")


def paired_bars(d):
    rows, labels, changes = d["rows"], d["labels"], d["changes"]
    check(len(labels)==2 and 1<=len(rows)<=3 and len(changes)==3, "Invalid paired bars")
    check(all(len(r)==3 and all(number(n) and n>=0 for n in r[1:]) for r in rows), "Invalid value")
    maximum, step = d["maximum"], d["step"]
    check(0<step<=maximum and maximum/step<=8 and max(max(r[1:]) for r in rows)<=maximum,
          "Invalid paired scale")
    check(len({r[0] for r in rows})==len(rows), "Duplicate period")
    axes = grid(range(0, maximum+1, step), 0, maximum, str)
    key = f'<div class="ec-key"><span>{esc(changes[0])}</span>'
    for i, label in enumerate(labels):
        delta = changes[i+1].split(":")[-1].strip()
        key += f'<div class="s{i}"><i></i>{esc(label)} <b>{esc(delta)}</b></div>'
    groups = ""
    for year, *pair in rows:
        bars = "".join(f'<div class="ec-bar s{i}" style="height:{pct(100*v/maximum)}">'
                       f'<b>{v:.1f}</b></div>' for i,v in enumerate(pair))
        groups += f'<div class="ec-pair">{bars}<span>{esc(year)}</span></div>'
    return (key + '</div>' + f'<div class="ec-plane ec-columns" role="img" aria-label="{esc(d["alt"])}">'
            f'{axes}{groups}</div>', "")


def line_label(i, name, value, position, adjustment=0):
    label = "Domestic demand" if name=="Chinese domestic demand" else name
    return (f'<div class="ec-tag s{i}" style="--pos:{pct(position)};--adjust:{adjustment:.2f}px">'
            f'<i></i><span>{esc(label)}</span> <b>{esc(value)}</b></div>')


def lines(d):
    years, series = d["years"], d["series"]
    lo, hi, step = d["low"], d["high"], d["step"]
    unit, digits = d["unit"], d["decimals"]
    check(all(type(n) is int for n in [lo,hi,step,digits]) and 0<=digits<=3 and
          hi>lo and step>0 and (hi-lo)/step<=9, "Invalid scale")
    check(2<=len(years)<=10 and all(type(x) is int for x in years) and
          all(b-a==1 for a,b in zip(years,years[1:])), "Use consecutive years")
    check(1<=len(series)<=4 and all(len(v)==len(years) for v in series.values()), "Misaligned series")
    check(all(number(v) and lo<=v<=hi for row in series.values() for v in row), "Unplottable observation")
    def fmt(v):
        return (f"{v:+.{digits}f}" if v else f"{v:.{digits}f}").replace("-","−") + unit
    axes = grid(range(lo,hi+1,step),lo,hi,lambda t:str(t).replace("-","−")+unit)
    # Reserve at least one row for each endpoint. Offset the labels, never the points.
    ends = [(hi-row[-1])*100/(hi-lo) for row in series.values()]
    shifts = [0.0]*len(ends)
    last = -100
    for j in sorted(range(len(ends)), key=ends.__getitem__):
        nominal = ends[j]*2.96  # the shortest plot with labels in the margin
        last = max(last + 25, nominal)
        shifts[j] = last - nominal
    paths, labels, dots = "", "", ""
    for i,(name, values) in enumerate(series.items()):
        coords = " ".join(f"{j},{hi-v:g}" for j,v in enumerate(values))
        paths += f'<polyline class="ec-line s{i}" points="{coords}" vector-effect="non-scaling-stroke"/>'
        pos = (hi-values[-1])*100/(hi-lo)
        dots += f'<span class="ec-pin s{i}" style="top:{pct(pos)};left:100%"></span>'
        labels += line_label(i,name,fmt(values[-1]),pos,shifts[i])
    data = [[year]+[fmt(v[j]) for v in series.values()] for j,year in enumerate(years)]
    table_label = "Approximate annual values" if d.get("approximate") else "Annual values"
    values = table(table_label, ["Year",*series], data)
    plot = f"""<div class="ec-plane ec-trends" role="img" aria-label="{esc(d['alt'])}">
      {axes}<svg class="ec-lines" viewBox="0 0 {len(years)-1} {hi-lo}" preserveAspectRatio="none"
      aria-hidden="true">{paths}</svg>{dots}{years_axis(years)}
      <div class="ec-tags">{labels}</div></div>"""
    return plot, values


def facsimile(d):
    # Original artwork only. The nearby essay uses separately hand-read values.
    src = d["asset"]
    check(src=="assets/china-trade-volumes-setser.png" and
          hashlib.sha256((ROOT/src).read_bytes()).hexdigest()==d["sha256"], "Setser image changed")
    labels = "".join(line_label(i,name,f"+{v}%",0) for i,(name,v) in enumerate(d["endpoints"]))
    axes = grid(range(-10,61,10),-10,60,lambda t:str(t).replace("-","−")+"%")
    years = years_axis(list(range(2019,2027)))
    return (f'<div class="ec-scan"><div class="ec-frame">'
            f'<img src="/{src}" alt="{esc(d["alt"])}" width="1200" height="872" loading="lazy">'
            f'</div>{axes}{years}</div><div class="ec-legend"><b>2026</b>{labels}</div>',
            f'<a class="ec-original" href="/{src}">Original chart <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M3 13L13 3M3 3h10v10"/></svg></a>')


VIEWS = {"relative-gdp":relative_gdp, "lines":lines, "ranking":ranking, "paired-bars":paired_bars,
         "income-paths":income_paths, "facsimile":facsimile}


def render(d, n):
    for field in ("topic","title","measure","source","alt"):
        check(isinstance(d.get(field),str) and d[field].strip(), f"Missing {field}")
    check(d["kind"] in VIEWS, "Unknown figure type")
    if d.get("estimate") or d.get("approximate"):
        check(d.get("note","").strip(), "Document estimates and approximations")
    source = esc(d["source"])
    if d.get("url"):
        check(d["url"].startswith("https://") and d["credit"] in d["source"], "Bad citation")
        who = esc(d["credit"])
        source = source.replace(who,f'<a href="{esc(d["url"])}">{who}</a>',1)
    plot, extra = VIEWS[d["kind"]](d)
    note = esc(d.get("note",""))
    return f"""<figure class="ec" id="figure-{n}" aria-label="{esc(d['title'])}">
    <figcaption class="ec-head">
      <span class="ec-label"><b>Fig. {n:02d}</b> <span>{esc(d['topic'])}</span></span>
      <button class="press-zoom" type="button" hidden aria-haspopup="dialog">
        <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="M2 7V2h5M9 2h5v5M14 9v5H9M7 14H2V9" stroke-width="1.6" fill="none" stroke="currentColor"/></svg>
        Expand</button>
      <strong class="ec-title">{esc(d['title'])}</strong>
      <span class="ec-measure">{esc(d['measure'])}</span>
    </figcaption>
    <div class="ec-plot" style="--lines:{len(d.get('series',{}))}">{plot}</div>
    <div class="ec-credit"><strong>Source</strong> {source} {note}</div>{extra}</figure>"""


def expand(doc):
    index = 0
    def insert(match):
        nonlocal index
        index += 1
        path = ROOT / "charts" / (match[1]+".json")
        try:
            return render(json.loads(path.read_text(encoding="utf-8")),index)
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ValueError(f"Cannot publish {path.name} — {error}") from error
    result = MARKER.sub(insert,doc)
    check(not re.search(r"<!--\s*chart:",result), "Invalid chart marker")
    return result

