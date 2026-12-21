"""Compute the tracker from dated observations. Keep chart, table and CSV on one model."""
from datetime import date
from statistics import fmean
import math

START = 2023 * 4 + 3
OLD = (2003 * 4 + 3, 2019 * 4 + 3)
BENCHMARKS = {
    "base": (*OLD, "2004–19"),
    "recent": (2009*4+3, OLD[1], "2010–19"),
    "boom": (1995*4+3, OLD[0], "1996–2003"),
}
SF = "https://www.frbsf.org/research-and-insights/data-and-indicators/total-factor-productivity-tfp/"
FRED = "https://fred.stlouisfed.org/series/"
INDUSTRIES = [
    ("info", 9, "Information"), ("mfg", 4, "Manufacturing"),
    ("wholesale", 5, "Wholesale trade"), ("construction", 3, "Construction"),
    ("retail", 6, "Retail trade"), ("transport", 7, "Transport & warehousing"),
]
NAMES = {
    "oph": "Output per hour", "output_nfb": "Real output", "hours_nfb": "Hours worked",
    "pay_nfb": "Real hourly compensation", "ophnfc": "Corporate output per hour",
    "ai_use_work": "AI use at work", "ai_daily_work": "Use every workday",
    "ai_timesave": "Work hours saved", "tfp": "Growth accounting",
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


def path(s, a, b):
    return [round(change(s, a, q), 6) for q in range(a, b + 1)]


def windows(end):
    return [("2023", START), ("2022", START - 4), ("2019", OLD[1]),
            ("year", end - 4)]


def pace(s, a, b, comparison):
    """Historical windows overlap. Counts describe history and have no p-value interpretation."""
    u, v, era = comparison
    n = b - a
    rate, trend = annual(s, a, b), annual(s, u, v)
    # A difference of growth rates is measured in points per year. The
    # difference in levels is a percentage of the projected endpoint.
    projected = (s[v] / s[u]) ** (n / (v - u))
    level_gap = (s[b] / s[a] / projected - 1) * 100
    past = [annual(s, k, k+n) for k in range(u, v-n+1)]
    return dict(start=label(a), end=label(b), length=n, rate=rate, trend=trend, era=era,
                gap=rate-trend, levelGap=level_gap, history=past, faster=sum(g >= rate for g in past),
                labels=[label(i) for i in range(a, b+1)], series=[path(s, a, b),
                [round(100 * math.expm1(math.log1p(trend/100)*i/4), 6) for i in range(n+1)]])


def four_quarters(levels):
    """A rolling growth rate. Each observation uses its exact year-ago level."""
    last = max(levels)
    rates = {label(q): change(levels, q-4, q) for q in range(OLD[1], last+1)}
    prior = rates[label(last-4)]
    return dict(rates=rates, priorEnd=label(last-4), prior=prior, current=rates[label(last)],
                difference=rates[label(last)]-prior)


def industry(s):
    rows = []
    for k, i, name in INDUSTRIES:
        va, hr, use = s["va_"+k], s["hrs_"+k], s[f"ai_ind_{i}"]
        ratio = {t: va[t] / hr[t] for t in va.keys() & hr.keys()}
        rows.append((name, ratio, use, va, hr))
    # Pin both survey variants and *all* sectors to the same complete endpoint.
    ends = set.intersection(*(set(t) for _, p, u, _, _ in rows for t in (p, u)))
    end = max(q for q in ends if all(q-i in ends for i in range(4)))
    out = []
    for name, p, use, va, hr in rows:
        now, old = annual(p, START, end), annual(p, 2009*4+3, OLD[1])
        out.append([name, fmean(use[t] for t in range(end-3, end+1)), use[end],
                    now-old, now, old, annual(va, START, end), annual(hr, START, end)])
    return dict(end=label(end), first=label(end-3), rows=sorted(out, key=lambda x: -x[1]))


def drivers(components):
    fields = ["Capital per hour", "Worker composition", "Utilization", "Adjusted TFP"]
    vals = {qnum(r[0]): r[1:6] for r in components}
    if len(vals) != len(components) or any(abs(r[0] - sum(r[1:])) > .01 or
            not all(math.isfinite(x) for x in r) for r in vals.values()):
        raise ValueError("SF Fed growth accounting does not reconcile")
    def means(a, b):
        return [fmean(vals[q][i] for q in range(a+1, b+1)) for i in range(5)]
    end = max(vals)
    benchmarks = {k: means(u, v) for k, (u, v, _) in BENCHMARKS.items()}
    results = {}
    for key, a in windows(end):
        cur = means(a, end)
        for ref, base in benchmarks.items():
            current, historical = cur[0]-cur[3], base[0]-base[3]
            results[key+"-"+ref] = dict(start=label(a), end=label(end), total=cur[0], old=base[0],
                era=BENCHMARKS[ref][2], excludingUtilization=dict(current=current,
                    benchmark=historical, gap=current-historical),
                rows=[[f, c, b, c-b] for f, c, b in zip(fields, cur[1:], base[1:])])
    return results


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
    last = max(p)
    output, hours, pay = [s[k] for k in ("output_nfb", "hours_nfb", "pay_nfb")]
    endpoint = common(p, output, hours)
    # A partial refresh can mix different revisions. Reconcile every plotted
    # quarter with the official index for every selectable window.
    consistent = all(
        abs(change(p, a, q) - (output[q]/output[a]*hours[a]/hours[q]-1)*100) < .05
        for _, a in windows(endpoint) for q in range(a+1, endpoint+1)
    )
    trends = {}
    for key, a in windows(last):
        for ref, compare in BENCHMARKS.items():
            row = pace(p, a, last, compare)
            trends[key + "-" + ref] = row
    comparisons = {}
    for kind, x, y in [("pay", p, pay), ("investment", s["ipe_real"], s["software_real"]),
                        ("inputs", output, hours), ("business", p, s["ophnfc"])]:
        end = endpoint if kind == "inputs" else common(x, y)
        for key, a in windows(end):
            comparisons[kind+"-"+key] = dict(start=label(a), end=label(end),
                labels=[label(i) for i in range(a, end+1)], series=[path(v, a, end) for v in (x, y)],
                rates=[annual(v, a, end) for v in (x, y)])
            if kind == "inputs":
                comparisons[kind+"-"+key]["productivity"] = annual(p, a, end)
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
                trends=trends, annualGrowth=four_quarters(p), compare=comparisons, adoption=adoption, coherent=consistent,
                sectors=industry(s), drivers=drivers(d["tfp"]["components"]),
                sources=sources(d, s, today), vintage=d["tfp"]["vintage"])
