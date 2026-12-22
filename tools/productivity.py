"""Compute the tracker from dated observations. Keep chart, table and CSV on one model."""
from datetime import date
from statistics import fmean
import math

HORIZONS = (1, 3, 5, 10, 20)
DEFAULT_YEARS = 20
# The BLS dates the last complete business cycle from 2007Q4 to 2019Q4.
BASELINE = (2007*4+3, 2019*4+3)
MARGIN = .25  # percentage points a year; smaller gaps are not called a pickup
ERAS = [("2007–2019", "2007Q4", "2019Q4"), ("1995–2005", "1995Q4", "2005Q4"),
        ("1973–1995", "1973Q4", "1995Q4"), ("1947–1973", "1947Q4", "1973Q4")]
SF = "https://www.frbsf.org/research-and-insights/data-and-indicators/total-factor-productivity-tfp/"
FRED = "https://fred.stlouisfed.org/series/"
INDUSTRIES = [
    ("info", 9, "Information"), ("mfg", 4, "Manufacturing"),
    ("wholesale", 5, "Wholesale trade"), ("construction", 3, "Construction"),
    ("retail", 6, "Retail trade"), ("transport", 7, "Transportation & warehousing"),
]
NAMES = {
    "oph": "Output per hour", "output_nfb": "Real output", "hours_nfb": "Hours worked",
    "pay_nfb": "Real hourly compensation", "ophnfc": "Output per hour · nonfinancial corporations",
    "ai_use_work": "AI use at work", "ai_daily_work": "Use every workday",
    "ai_timesave": "Estimated time saved (survey)", "tfp": "Growth accounting",
    "ipe_real": "Information processing equipment", "software_real": "Software",
}
for key, n, name in INDUSTRIES:
    NAMES["ai_ind_" + str(n)] = name + " · AI use"
    NAMES["va_" + key] = name + " · value added"
    NAMES["hrs_" + key] = name + " · paid hours"


def qnum(s):
    y, q = map(int, s.split("Q"))
    if not 1 <= q <= 4:
        raise ValueError(s)
    return y * 4 + q - 1


def label(q):
    return f"Q{q % 4 + 1} {q // 4}"


def read_series(s):
    """Quarterly levels, RPS quarters or three complete monthly hours observations."""
    vs = s["values"]
    if s["freq"] == "Q":
        pairs = [(qnum(s["start"]) + i, v) for i, v in enumerate(vs)]
    elif s["freq"] == "X":
        pairs = []
        for d, v in zip(s["dates"], vs, strict=True):
            dt = date.fromisoformat(d)
            if dt.day != 1 or dt.month % 3 != 1:
                raise ValueError(f"{s['id']} is no longer quarterly")
            pairs.append((dt.year * 4 + (dt.month - 1) // 3, v))
    elif s["freq"] == "M":
        y, m = map(int, s["start"].split("-"))
        months = {y * 12 + m - 1 + i: v for i, v in enumerate(vs) if v is not None}
        pairs = [(i // 3, fmean([v, months[i+1], months[i+2]]))
                 for i, v in months.items() if i % 3 == 0 and i+1 in months and i+2 in months]
    else:
        raise ValueError(s["freq"])
    data = {k: v for k, v in pairs if v is not None}
    if len(set(k for k, _ in pairs)) != len(pairs) or not data:
        raise ValueError(f"Duplicate or empty series {s['id']}")
    for v in data.values():
        if not math.isfinite(v) or not (0 <= v <= 100 if s["freq"] == "X" else v > 0):
            raise ValueError(f"Invalid observation in {s['id']}")
    return data


def common(*series):
    return max(set.intersection(*(set(s) for s in series)))


def annual(s, a, b):
    if b <= a:
        raise ValueError("Growth requires a later endpoint")
    return math.expm1(math.log(s[b] / s[a]) * 4 / (b - a)) * 100


def change(s, a, b):
    return 100 * (s[b] / s[a] - 1)


def history(s, end=None):
    """Use adjacent dates on the calendar. A missing quarter never shortens a rate."""
    end = max(s) if end is None else end
    points = range(min(s), end+1)
    if any(t not in s for t in points):
        raise ValueError("Gap in quarterly levels")
    return dict(labels=[label(q) for q in points], levels=[s[q] for q in points])


def four_quarters(levels):
    last = max(levels)
    rates = {label(q): change(levels, q-4, q) for q in range(min(levels)+4, last+1)}
    prior, current = rates[label(last-4)], rates[label(last)]
    return dict(rates=rates, priorEnd=label(last-4), end=label(last), prior=prior,
                current=current, difference=current-prior)


def horizons(s):
    """Compare each trailing period with its immediately preceding equal-length period."""
    b=max(s)
    rows=[]
    for years in HORIZONS:
        a=b-years*4
        c=a-years*4
        if c<min(s):continue
        rows.append(dict(years=years, end=label(b), start=label(a), priorStart=label(c),
                         current=annual(s,a,b), prior=annual(s,c,a)))
    return rows


def industry(s):
    series = []
    for k, i, name in INDUSTRIES:
        va, hr, use = s["va_"+k], s["hrs_"+k], s[f"ai_ind_{i}"]
        ratio = {t: va[t]/hr[t] for t in va.keys() & hr.keys()}
        series.append((name, ratio, use, va, hr))
    # No ranking, cutoffs by adoption, selectively omitted sectors or mixed dates.
    common_growth=set.intersection(*(set(row[1]) for row in series))
    common_waves=set.intersection(*(set(row[2]) for row in series))
    end=max(q for q in common_growth if q-4 in common_growth and q-8 in common_growth)
    wave=max(q for q in common_waves if q-4 in common_waves)
    activity, adoption=[], []
    for name, p, use, va, hr in sorted(series):
        activity.append([name, change(p,end-4,end),change(p,end-8,end-4),
                         change(va,end-4,end),change(hr,end-4,end)])
        adoption.append([name, use[wave],use[wave-4]])
    return dict(end=label(end), prior=label(end-4), rows=activity, use=adoption,
                surveyEnd=label(wave),surveyPrior=label(wave-4))


def drivers(components):
    fields = ["Capital per hour", "Labor composition", "Utilization", "Adjusted TFP"]
    vals = {qnum(r[0]): r[1:6] for r in components}
    if len(vals)!=len(components) or any(len(r)!=5 or abs(r[0]-sum(r[1:]))>.01 or
            not all(math.isfinite(x) for x in r) for r in vals.values()):
        raise ValueError("SF Fed growth accounting does not reconcile")
    def means(a,b):
        return [fmean(vals[q][i] for q in range(a+1,b+1)) for i in range(5)]
    end=max(vals)
    results={}
    for years in HORIZONS:
        n=4*years
        if end-2*n+1<min(vals):continue
        cur,prev=means(end-n,end),means(end-2*n,end-n)
        results[str(years)]=dict(start=label(end-n+1),end=label(end),
              priorStart=label(end-2*n+1),priorEnd=label(end-n),
              total=cur[0],prior=prev[0],
              rows=[[f,c,b,c-b] for f,c,b in zip(fields,cur[1:],prev[1:])])
    return results


def pace(s):
    """Compare recent growth with the business cycle that ended before the pandemic."""
    a, b, end = *BASELINE, max(s)
    base = annual(s, a, b)
    three, one = annual(s, end-12, end), annual(s, end-4, end)
    since = annual(s, b, end)
    windows = [annual(s, q-12, q) for q in range(a+12, b+1)]
    run = end
    while run-5 in s and change(s, run-4, run) > base:
        run -= 1
    margins = [v-base for v in (three, one, since)]
    answer = ("Yes" if min(margins) > MARGIN else "No" if max(margins) <= 0 else "Unclear")
    return dict(answer=answer, baseline=base, three=three, one=one, since=since, end=label(end),
                prior=annual(s, end-8, end-4), windows=len(windows), faster=sum(v >= three for v in windows),
                aboveSince=label(run+1) if run < end else None,
                eras=[[name, annual(s, qnum(x), qnum(y))] for name, x, y in ERAS])


def accounting_test(components):
    """Split the change in business-sector growth since 2007-19 into its sources."""
    vals = {qnum(r[0]): r[1:] for r in components}
    end = max(vals)
    def mean(i, a, b):
        return fmean(vals[q][i] for q in range(a+1, b+1))
    names = ["Business-sector productivity", "Capital per hour", "Labor composition", "Utilization", "Adjusted TFP"]
    rows = []
    for i, name in enumerate(names):
        before, now = mean(i, *BASELINE), mean(i, end-12, end)
        rows.append([name, before, now, now-before])
    return dict(end=label(end), start=label(end-11), rows=rows,
                tfp=[mean(4, end-4*n, end) for n in (1, 2, 3)],
                it=[mean(5, *BASELINE), mean(5, end-12, end)])


def industry_test(s):
    """Each industry's own change in growth, ordered by average AI use in the last four common waves."""
    ratios = {k: {t: s["va_"+k][t]/s["hrs_"+k][t] for t in s["va_"+k].keys() & s["hrs_"+k].keys()}
              for k, _, _ in INDUSTRIES}
    end = common(*ratios.values())
    waves = sorted(set.intersection(*(set(s[f"ai_ind_{i}"]) for _, i, _ in INDUSTRIES)))[-4:]
    rows = []
    for k, i, name in INDUSTRIES:
        before, now = annual(ratios[k], *BASELINE), annual(ratios[k], end-12, end)
        rows.append([name, fmean(s[f"ai_ind_{i}"][w] for w in waves), before, now, now-before])
    return dict(end=label(end), start=label(end-12), waves=[label(waves[0]), label(waves[-1])],
                rows=sorted(rows, key=lambda r: -r[1]))


def sources(d, s, today):
    checks = d.get("intake", {}).get("sources", {})
    result = {}
    for k, name in NAMES.items():
        info = checks.get(k, {})
        if k == "tfp":
            ident, url, org = "Fernald", SF, "SF Fed"
            end = qnum(d["tfp"]["components"][-1][0])
            fetched = info.get("fetched") if checks else None
        else:
            provider = d["series"][k]
            ident = provider["id"]
            url = FRED + ident
            org = ("RPS" if k.startswith("ai_") else "BEA" if k.startswith("va_") or
                   k in ("ipe_real", "software_real") else "BLS")
            end, fetched = max(s[k]), provider.get("fetched")
        after = end + 1
        days = (today - date(after//4, (after%4)*3+1, 1)).days + 1
        late = days > (210 if org == "RPS" else 180 if k.startswith("va_") else 135)
        if info.get("status") == "retained":
            state = "Prior data"
        elif late:
            state = "Overdue"
        elif not fetched or (today-date.fromisoformat(fetched)).days > 4:
            state = "Check delayed"
        else:
            state = ""
        result[k] = dict(name=name, org=org, id=ident, url=url, period=label(end),
                         fetched=fetched, state=state, via=info.get("via"), event=info.get("lastChange"))
    return result


def model(d, today):
    s = {k: read_series(d["series"][k]) for k in NAMES if k != "tfp"}
    p = s["oph"]
    output, hours, pay = [s[k] for k in ("output_nfb", "hours_nfb", "pay_nfb")]
    endpoint = common(p, output, hours)
    common_points=sorted(p.keys() & output.keys() & hours.keys())
    # Compare all common levels relative to the same base, including dates before 2019.
    a=common_points[0]
    consistent = all(abs(change(p,a,q) - (output[q]/output[a]*hours[a]/hours[q]-1)*100)<.05
                     for q in common_points)
    comparisons={}
    for kind, x, y in [("pay", p, pay), ("investment", s["ipe_real"], s["software_real"]),
                       ("inputs", output, hours), ("business", p, s["ophnfc"])]:
        end=endpoint if kind=="inputs" else common(x,y)
        dates=range(max(min(x),min(y)),end+1)
        comparisons[kind]=dict(end=label(end),labels=[label(t) for t in dates],
                               levels=[[seq[t] for t in dates] for seq in (x,y)])
    adoption = {}
    for key, group in [("use", ["ai_use_work", "ai_daily_work"]), ("saved", ["ai_timesave"])]:
        group = [s[k] for k in group]
        end = common(*group)
        start = max(min(x) for x in group)
        for q in set(s["ai_daily_work"]) & set(s["ai_use_work"]):
            if s["ai_daily_work"][q] > s["ai_use_work"][q]:
                raise ValueError("Daily users exceed all users")
        adoption[key] = dict(end=label(end), labels=[label(i) for i in range(start, end+1)],
            series=[[v.get(i) for i in range(start, end+1)] for v in group],
            yoy=[v[end]-v[end-4] if end-4 in v else None for v in group])
    return dict(snapshot=d["asOf"], checked=d.get("intake", {}).get("checked", d["asOf"]),
                productivity=history(p), defaultYears=DEFAULT_YEARS, horizons=horizons(p),
                annualGrowth=four_quarters(p), compare=comparisons, adoption=adoption, coherent=consistent,
                pace=pace(p), accounting=accounting_test(d["tfp"]["components"]), industries=industry_test(s),
                sectors=industry(s), drivers=drivers(d["tfp"]["components"]),
                sources=sources(d, s, today), vintage=d["tfp"]["vintage"])
