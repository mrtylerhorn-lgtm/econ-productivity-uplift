"""Upcoming releases for the tracker, straight from the agencies' own calendar files.

  BLS: https://www.bls.gov/schedule/news_release/bls.ics
  BEA: https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics

Writes data/calendar.json as {"asOf": date, "rows": [[YYYY-MM-DD, release, what it updates], ...]}.
Fail-soft: if one agency's file can't be read, its rows from last week's file are kept (past dates dropped).
Run by the weekly data Action; never fails the run.
"""
import json, os, re, sys, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "calendar.json")
UA = "Mozilla/5.0 (compatible; theimbalance.net release calendar; tyler@theimbalance.net)"
today = date.today().isoformat()

BLS = [("Productivity and Costs", "Productivity and Costs (BLS)", "Output per hour, both measures; labor share"),
       ("Employment Situation", "Employment Situation (BLS)", "Jobs, graduate unemployment, occupation data, factory hours"),
       ("Job Openings and Labor Turnover", "Job openings, JOLTS (BLS)", "Openings and hires in professional services"),
       ("Usual Weekly Earnings", "Usual Weekly Earnings (BLS)", "The pay test"),
       ("Total Factor Productivity", "Total Factor Productivity (BLS)", "Annual cross-check on underlying efficiency")]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/calendar,*/*"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")

def events(ics):
    ics = re.sub(r"\r?\n[ \t]", "", ics)          # unfold continued lines
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", ics, re.S):
        summ = re.search(r"^SUMMARY[^:]*:(.*)$", block, re.M)
        start = re.search(r"^DTSTART[^:]*:(\d{8})", block, re.M)
        if summ and start:
            d = start.group(1)
            yield f"{d[:4]}-{d[4:6]}-{d[6:]}", summ.group(1).replace("\\,", ",").replace("\\;", ";").strip()

def bls_rows(ics):
    out = []
    for d, s in events(ics):
        for key, name, what in BLS:
            if s.startswith(key): out.append([d, name.replace(" (BLS)", ", revised (BLS)") if "(R)" in s else name, what])
    return out

def bea_rows(ics):
    out = []
    for d, s in events(ics):
        low = s.lower()
        if not ("gdp" in low or "gross domestic product" in low): continue
        # "industries" as well as "industry": the third estimate is titled "GDP (Third Estimate), Industries, ..., State GDP ..."
        if ("state" in low or "county" in low or "metro" in low) and "industr" not in low: continue
        what = "Tech investment, payroll; GDI with the second estimate"
        if "industr" in low: what = "AI users vs hands-on industries (GDP by industry); investment revisions"
        est = re.search(r"(advance|second|third|initial|updated|preliminary)", low)
        q = re.search(r"(\d)(?:st|nd|rd|th) quarter.*?(\d{4})", low) or re.search(r"q(\d) (\d{4})", low)
        if est:
            name = f"GDP, {est.group(1)} estimate" + (f" for Q{q.group(1)} {q.group(2)}" if q else "") + (", with GDP by industry" if "industr" in low else "")
        else:
            name = re.sub(r"\s+", " ", s); name = name[:80] + "…" if len(name) > 80 else name
        out.append([d, name + " (BEA)", what])
    return out

prev = {}
try: prev = json.load(open(OUT))
except Exception: pass
rows, notes = [], []
for agency, url, fn in [("BLS", "https://www.bls.gov/schedule/news_release/bls.ics", bls_rows),
                        ("BEA", "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics", bea_rows)]:
    try:
        got = [r for r in fn(get(url)) if r[0] >= today]
        if not got: raise ValueError("no upcoming releases found in the file")
        rows += got; notes.append(f"{agency}: {len(got)} upcoming")
    except Exception as e:
        kept = [r for r in prev.get("rows", []) if r[0] >= today and f"({agency})" in r[1]]
        rows += kept; notes.append(f"{agency}: not read ({e}); kept {len(kept)} rows from last week")
seen, uniq = set(), []
for r in sorted(rows):
    if (r[0], r[1]) not in seen: seen.add((r[0], r[1])); uniq.append(r)
json.dump({"asOf": today, "rows": uniq[:12], "notes": notes}, open(OUT, "w"), ensure_ascii=False, indent=1)
print("; ".join(notes))
