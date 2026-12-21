"""Collect dated BLS and BEA releases for the productivity tracker."""
import json
import re
import urllib.request
from datetime import datetime
from html import unescape
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parents[1] / "data" / "calendar.json"
UA = "Mozilla/5.0 (compatible; theimbalance.net release calendar; tyler@theimbalance.net)"
BEA = "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics"
BLS = "https://www.bls.gov/schedule/"
RELEASES = {
    "Productivity and Costs": ("Productivity and Costs", "Output per hour and compensation"),
    "Employment Situation": ("Employment Situation", "Hours worked by industry"),
    "Job Openings and Labor Turnover": ("Job openings, JOLTS", "Labor demand"),
    "Usual Weekly Earnings": ("Usual Weekly Earnings", "Weekly earnings"),
    "Total Factor Productivity": ("Total Factor Productivity", "Annual productivity estimates"),
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/calendar,text/html,*/*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def events(ics):
    ics = re.sub(r"\r?\n[ \t]", "", ics)
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", ics, re.S):
        summ = re.search(r"^SUMMARY[^:\n]*:(.*)$", block, re.M)
        start = re.search(r"^DTSTART[^:\n]*:(\d{8})", block, re.M)
        if summ and start:
            d = datetime.strptime(start.group(1), "%Y%m%d").date()
            yield d.isoformat(), summ.group(1).replace("\\,", ",").replace("\\;", ";").strip()


def annual_events(html, year):
    """The BLS yearly HTML schedule often extends beyond its iCalendar file."""
    def cell(row, kind):
        m = re.search(r'<td[^>]*class=["\']'+kind+r'-cell["\'][^>]*>(.*?)</td>',row,re.S|re.I)
        return ' '.join(unescape(re.sub('<[^>]*>', ' ', m[1])).split()) if m else ''
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',html,re.S|re.I):
        when, title = cell(row,"date"), cell(row,"desc")
        if not (when and title):
            continue
        d = datetime.strptime(when,"%A, %B %d, %Y").date()
        if d.year==year:
            yield d.isoformat(),title


def bls_rows(source):
    rows=[]
    for d,s in source:
        for key,(name,what) in RELEASES.items():
            if s.startswith(key) and not s.startswith(key+" by Industry"):
                phase = ", revised" if "(R)" in s else ", preliminary" if "(P)" in s else ""
                rows.append([d,name+phase+" (BLS)",what])
                break
    return rows


def bea_rows(ics):
    out=[]
    for d,s in events(ics):
        low = s.lower()
        if not ("gdp" in low or "gross domestic product" in low):
            continue
        # Recent national releases also include the states in the title.
        industry = bool(re.search(r'\bindustr(?:y|ies)\b',low))
        if re.search(r'\b(?:state|county|metro)\b',low) and not industry:
            continue
        est = re.search(r"(advance|second|third|initial|updated|preliminary)",low)
        q = re.search(r"([1-4])(?:st|nd|rd|th) quarter.*?(\d{4})",low) or re.search(r"q([1-4]) (\d{4})",low)
        if not est:
            continue
        name = "GDP, "+est[1]+" estimate"
        if q:
            name += f" for Q{q[1]} {q[2]}"
        if industry:
            name += ", with GDP by industry"
        out.append([d,name+" (BEA)","Industry value added" if industry else "Investment"])
    return out


def labor(today, download):
    # Prefer the dated agency tables for preliminary/revised flags. Keep the
    # calendar as a backup for dates outside published yearly tables.
    year=int(today[:4])
    years=[year]+([year+1] if int(today[5:7])>=9 else [])
    rows={}
    for y in years:
        try:
            found=bls_rows(annual_events(download(f"{BLS}{y}/home.htm"),y))
            if not any('Productivity and Costs' in r[1] for r in found):
                continue
            for row in found:
                rows[row[0],row[2]]=row
        except Exception:
            continue
    if not any(r[0]>=today and 'Productivity and Costs' in r[1] for r in rows.values()):
        try:
            for row in bls_rows(events(download(BLS+"news_release/bls.ics"))):
                rows.setdefault((row[0],row[2]),row)
        except Exception:
            if not rows:
                raise
    return list(rows.values())


def collect(today, previous, download=get):
    rows,notes=[],[]
    for agency,fetch in [('BLS',lambda:labor(today,download)),('BEA',lambda:bea_rows(download(BEA)))]:
        try:
            got = [r for r in fetch() if r[0]>=today]
            if not got:
                raise ValueError("no upcoming releases found")
            rows.extend(got)
            notes.append(f"{agency}: {len(got)} upcoming")
        except Exception as e:
            kept=[r for r in previous.get("rows",[]) if r[0]>=today and f"({agency})" in r[1]]
            rows.extend(kept)
            notes.append(f"{agency}: not read ({type(e).__name__}), kept {len(kept)} prior dates")
    return dict(asOf=today,rows=sorted([list(r) for r in set(map(tuple,rows))])[:32],notes=notes)


def main():
    today=datetime.now(ZoneInfo('America/New_York')).date().isoformat()
    previous=json.loads(OUT.read_text()) if OUT.exists() else {}
    result=collect(today,previous)
    tmp=OUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    tmp.replace(OUT)
    print(" / ".join(result["notes"]))


if __name__=="__main__":
    main()
