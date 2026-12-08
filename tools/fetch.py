"""Fetch the latest data into data/data.json. Run by the weekly GitHub Action.

  python3 tools/fetch.py

- Every FRED series in data.json is re-downloaded in full from fredgraph.csv (no API key
  needed), so revisions are picked up automatically. The series start date in data.json is kept.
- The latest daily 10-year TIPS yield (DFII10).
- The SF Fed's quarterly TFP file: quarterly growth accounting, four-quarter averages, and the
  period averages used on the page, all computed from one vintage of the file.
A source that fails or looks wrong is left as it was and the problem is written to
data/fetch-log.md, and data/news.json, which the page uses for its weekly note.
"""
import csv, io, json, os, re, sys, datetime as dt, urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DP = os.path.join(ROOT, "data", "data.json")
D = json.load(open(DP))
PREV_TFP_Q = ((D.get("tfp") or {}).get("quarters") or [[None]])[-1][0]
UA = {"User-Agent": "econ-productivity-uplift/1.0 (+https://github.com/mrtylerhorn-lgtm/econ-productivity-uplift)"}
today = dt.datetime.now(ZoneInfo("Asia/Tokyo")).date()
log, problems = [], []

import time, urllib.error
def get(url, timeout=60, tries=4):
    """Polite download: retries rate limits (403/429) and server errors with growing waits."""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429, 500, 502, 503, 504) or k == tries - 1: raise
        except (urllib.error.URLError, TimeoutError):
            if k == tries - 1: raise
        time.sleep((10, 30, 60)[min(k, 2)])

# ---------------- FRED ----------------
def idx_of(freq, start, date):
    y, m, _ = map(int, date.split("-"))
    if freq == "Q":
        y0, q0 = start.split("Q"); assert (m - 1) % 3 == 0; return y * 4 + (m - 1) // 3 - (int(y0) * 4 + int(q0) - 1)
    if freq == "M":
        y0, m0 = map(int, start.split("-")); return y * 12 + m - 1 - (y0 * 12 + m0 - 1)
    if freq == "A": return y - int(start)
    raise ValueError(freq)
def label(freq, start, i):
    if freq == "Q": y0, q0 = start.split("Q"); k = int(y0) * 4 + int(q0) - 1 + i; return f"{k // 4}Q{k % 4 + 1}"
    if freq == "M": y0, m0 = map(int, start.split("-")); k = y0 * 12 + m0 - 1 + i; return f"{k // 12}-{k % 12 + 1:02d}"
    return str(int(start) + i)

FRED_KEY = os.environ.get("FRED_API_KEY", "").strip()
def fred_csv(fid, extra=""):
    time.sleep(0.5)   # stay well under FRED's rate limit
    if FRED_KEY and not extra:   # the official API when a key is set (repo secret FRED_API_KEY)
        try:
            raw, _ = get(f"https://api.stlouisfed.org/fred/series/observations?series_id={fid}&api_key={FRED_KEY}&file_type=json")
            obs = json.loads(raw)["observations"]
            return [(o["date"], o["value"]) for o in obs]
        except Exception:
            pass   # fall back to the public CSV below
    for attempt in range(3):   # FRED sometimes answers 404 or 5xx for a few seconds; try again before giving up
        try:
            raw, _ = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={fid}{extra}"); break
        except Exception:
            if attempt == 2: raise
            time.sleep(5 * (attempt + 1))
    rows = list(csv.reader(io.StringIO(raw.decode())))
    assert rows and len(rows[0]) == 2, f"unexpected CSV header {rows[:1]}"
    return [(d, v) for d, v in rows[1:] if d]

for key, s in D["series"].items():
    try:
        rows = fred_csv(s["id"])
        if not s.get("title"):
            try:
                pg, _ = get(f"https://fred.stlouisfed.org/series/{s['id']}")
                m_ = re.search(r"<title>(.*?)</title>", pg.decode("utf-8", "replace"), re.S)
                if m_: s["title"] = re.sub(r"\s*\|.*$", "", m_.group(1)).replace("&amp;", "&").strip()
            except Exception: pass
        if s["freq"] == "X":   # irregular survey dates: keep (date, value) pairs as published
            obs = [(d, float(v)) for d, v in rows if v.strip() not in (".", "")]
            assert obs, f"no observations for {s['id']}"
            old = list(zip(s.get("dates", []), s["values"]))
            if obs != old:
                newd = [d for d, _ in obs if d not in set(s.get("dates", []))]
                log.append(f"- **{key}** ({s['id']}): " + (f"{len(newd)} new observation(s), latest {obs[-1][0]} = {obs[-1][1]}" if newd else "revised values"))
            s["dates"] = [d for d, _ in obs]; s["values"] = [v for _, v in obs]; s["fetched"] = str(today)
            continue
        vals = {}
        for d, v in rows:
            i = idx_of(s["freq"], s["start"], d)
            if i < 0: continue
            if v.strip() in (".", ""): vals[i] = None
            else: vals[i] = float(v)
        if not s["values"]:   # new or reset series: start at its first published observation
            i0 = min(i for i, v in vals.items() if v is not None)
            s["start"] = label(s["freq"], s["start"], i0); vals = {i - i0: v for i, v in vals.items() if i >= i0}
        n = max(vals) + 1
        while n > 0 and vals.get(n - 1) is None: n -= 1           # drop trailing missing
        new = [vals.get(i) for i in range(n)]
        gaps = [label(s['freq'], s['start'], i) for i, v in enumerate(new) if v is None]
        assert not gaps or set(gaps) <= set(s.get("allowGaps", [])), f"gap in {s['id']}: missing at {gaps[0]}"
        old = s["values"]
        assert len(new) >= len(old), f"{s['id']} shrank from {len(old)} to {len(new)} observations"
        revised = [i for i in range(len(old)) if (new[i] is None) != (old[i] is None) or (new[i] is not None and abs(new[i] - old[i]) > 1e-9)]
        big = [i for i in revised if new[i] is not None and old[i] is not None and abs(new[i] - old[i]) > 0.005 * max(abs(old[i]), 1)]
        added = len(new) - len(old)
        s["values"] = new; s["fetched"] = str(today)
        if added or revised:
            msg = f"- **{key}** ({s['id']}): "
            if added: msg += f"{added} new observation(s), latest {label(s['freq'], s['start'], len(new) - 1)} = {new[-1]}"
            if revised: msg += f"{'; ' if added else ''}{len(revised)} revised value(s)" + (f", {len(big)} by more than 0.5% (earliest {label(s['freq'], s['start'], big[0])})" if big else "")
            log.append(msg)
    except Exception as e:
        problems.append(f"- **{key}** ({s['id']}): not updated: {e}")

try:
    since = (today - dt.timedelta(days=45)).isoformat()
    rows = [(d, v) for d, v in fred_csv("DFII10", f"&cosd={since}") if v not in (".", "")]
    d, v = rows[-1]
    if d != D["tipsLatestDaily"]["date"]:
        log.append(f"- **10-year TIPS (daily)**: {v}% on {d} (was {D['tipsLatestDaily']['value']}% on {D['tipsLatestDaily']['date']})")
    D["tipsLatestDaily"] = {"date": d, "value": float(v)}
except Exception as e:
    problems.append(f"- **DFII10**: not updated: {e}")

# ---------------- SF Fed TFP ----------------
SFPAGE = "https://www.frbsf.org/research-and-insights/data-and-indicators/total-factor-productivity-tfp/"
diag = []
try:
    import openpyxl
    page, _ = get(SFPAGE)
    page = page.decode("utf-8", "replace")
    m = re.search(r'href="([^"]*quarterly_tfp\.xlsx[^"]*)"', page)
    url = m.group(1) if m else "https://www.frbsf.org/wp-content/uploads/quarterly_tfp.xlsx"
    if url.startswith("/"): url = "https://www.frbsf.org" + url
    um = re.search(r"Updated\s*(\d{1,2}/\d{1,2}/\d{4})", page)
    raw, hdr = get(url, timeout=120)
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    for ws in wb.worksheets:
        diag.append(f"## sheet {ws.title}")
        for r_i, row in enumerate(ws.iter_rows(max_row=12, values_only=True)):
            diag.append(" | ".join("" if c is None else str(c)[:24] for c in row[:22]))
    # find the quarterly sheet: a header row with 'date' and 'dtfp_util'
    found = None
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        for h_i, row in enumerate(rows[:40]):
            names = [str(c).strip().lower() if c is not None else "" for c in row]
            if "dtfp_util" in names and "dtfp" in names and "dutil" in names:
                found = (ws.title, h_i, names, rows); break
        if found: break
    assert found, "no sheet with dtfp, dutil and dtfp_util columns"
    title, h_i, names, rows = found
    col = {n: names.index(n) for n in ("dtfp", "dutil", "dtfp_util")}
    lpname = next((n for n in ("dlp", "dlp_bls", "dy_lp", "dlp_y") if n in names), None)
    assert lpname, f"no labor-productivity column among {names}"
    col["dlp"] = names.index(lpname)
    q = []
    for row in rows[h_i + 1:]:
        lab = row[0]
        if lab is None: continue
        m2 = re.match(r"^\s*(\d{4}):Q(\d)\s*$", str(lab))   # exact quarter labels only; the file also has summary-period rows
        if not m2: continue
        vals = [row[col[k]] for k in ("dlp", "dtfp", "dutil", "dtfp_util")]
        if any(not isinstance(v, (int, float)) for v in vals): continue
        q.append((int(m2.group(1)) * 4 + int(m2.group(2)) - 1, [float(v) for v in vals]))
    q.sort()
    assert len(q) > 250, f"only {len(q)} quarterly rows parsed"
    Q = dict(q); lastq = q[-1][0]
    ql = lambda i: f"{i // 4}Q{i % 4 + 1}"
    qi = lambda s: int(s[:4]) * 4 + int(s[-1]) - 1
    def avg(col_i, a, b):  # mean over quarters a+1..b (growth from end of quarter a to end of b)
        xs = [Q[i][col_i] for i in range(a + 1, b + 1) if i in Q]; return sum(xs) / len(xs)
    T = D["tfp"]
    T["quarters"] = [[ql(i)] + [round(v, 2) for v in Q[i]] for i in range(lastq - 5, lastq + 1)]
    T["fourQ"] = {"tfp": round(avg(1, lastq - 4, lastq), 2), "utilAdj": round(avg(3, lastq - 4, lastq), 2)}
    since = round(avg(3, qi("2023Q4"), lastq), 1)
    T["sinceEnd2023"] = {"utilAdj": since, "method": f"average of SF Fed quarterly utilization-adjusted TFP growth, 2024Q1–{ql(lastq)}"}
    per = [["1984–95", "1983Q4", "1995Q4"], ["1996–2003", "1995Q4", "2003Q4"], ["2004–19", "2003Q4", "2019Q4"], ["Since end-2023", "2023Q4", "latest"]]
    T["periods"] = [[lab, a, b, round(avg(3, qi(a), lastq if b == "latest" else qi(b)), 1), None] for lab, a, b in per]
    produced = None
    for ws in wb.worksheets:
        for row in ws.iter_rows(max_row=30, values_only=True):
            for c in row:
                mm = re.search(r"Produced on\s+([A-Z][a-z]+ \d{1,2},? \d{4})", str(c or ""))
                if mm: produced = mm.group(1); break
            if produced: break
        if produced: break
    vint = produced or (um.group(1) if um else hdr.get("Last-Modified", "unknown date"))
    T["vintage"] = f"SF Fed quarterly TFP file, updated {vint} (data through {ql(lastq)})"
    T["source"] = "file"
    # noise yardstick for the efficiency test: spread of quarterly util-adjusted TFP growth in 2004-19
    import statistics as _st
    q0419 = [Q[i][3] for i in range(qi("2004Q1"), qi("2019Q4") + 1) if i in Q]
    T["noise"] = {"avg0419": round(sum(q0419) / len(q0419), 3), "sdQ0419": round(_st.pstdev(q0419), 3),
                  "nSince2023": lastq - qi("2023Q4"), "since2023Exact": round(avg(3, qi("2023Q4"), lastq), 3)}
    # growth accounting, every quarter: dLP = alpha*(dk - dhours) + (1-alpha)*dLQ + dutil + dtfp_util
    need = ("dlp", "dk", "dhours", "dlq", "alpha", "dutil", "dtfp_util")
    # capital by type (sheet "Capital-input-details"): information-processing equipment and software, with their income weights
    ITK = {}
    for ws in wb.worksheets:
        if "capital" not in ws.title.lower(): continue
        crow = list(ws.iter_rows(values_only=True))
        for c_i, row in enumerate(crow[:40]):
            cn = [str(c).strip().lower() if c is not None else "" for c in row]
            def find(prefix): return next((j for j, n in enumerate(cn) if n.startswith(prefix)), None)
            j = dict(dk_ipe=find("dk_info_processing"), dk_sw=find("dk_software"), w_ipe=find("wgt_info_processing"), w_sw=find("wgt_software"))
            if None in j.values(): continue
            for r in crow[c_i + 1:]:
                mm4 = re.match(r"^\s*(\d{4}):Q(\d)\s*$", str(r[0] or ""))
                if not mm4: continue
                v = {k: r[jj] for k, jj in j.items()}
                if all(isinstance(x, (int, float)) for x in v.values()): ITK[f"{mm4.group(1)}Q{mm4.group(2)}"] = v
            break
    if not ITK: problems.append("- **SF Fed TFP**: capital-by-type sheet not found; IT capital not split out")
    if all(n in names for n in need):
        ci = {n: names.index(n) for n in need}; comp = []
        for row in rows[h_i + 1:]:
            m3 = re.match(r"^\s*(\d{4}):Q(\d)\s*$", str(row[0] or ""))
            if not m3: continue
            v = {n: row[ci[n]] for n in need}
            if any(not isinstance(x, (int, float)) for x in v.values()): continue
            cap = v["alpha"] * (v["dk"] - v["dhours"]); lq = (1 - v["alpha"]) * v["dlq"]
            qk = f"{m3.group(1)}Q{m3.group(2)}"; itk = ITK.get(qk)
            itc = (v["alpha"] * (itk["w_ipe"] * (itk["dk_ipe"] - v["dhours"]) + itk["w_sw"] * (itk["dk_sw"] - v["dhours"]))) if itk else None
            comp.append([qk, round(v["dlp"], 3), round(cap, 3), round(lq, 3), round(v["dutil"], 3), round(v["dtfp_util"], 3), None if itc is None else round(itc, 3)])
        T["components"] = comp
        T["componentsCols"] = ["quarter", "labor productivity (business output)", "capital deepening", "labor quality", "utilization", "underlying efficiency", "of which IT capital deepening (info-processing equipment + software)"]
    else:
        problems.append(f"- **SF Fed TFP**: growth-accounting columns missing ({[n for n in need if n not in names]})")
    T["periodsNote"] = (f"Output-per-hour bars are computed from the BLS series. Underlying-efficiency bars are averages of the SF Fed's "
                        f"quarterly utilization-adjusted TFP growth, all from its latest file (data through {ql(lastq)}).")
    T["fourQNote"] = None
    log.append(f"- **SF Fed TFP**: file parsed from sheet '{title}', data through {ql(lastq)}; underlying efficiency since end-2023 {since:+.1f}%/yr; "
               f"period averages {', '.join(f'{p[0]} {p[3]}' for p in T['periods'])}")
except Exception as e:
    problems.append(f"- **SF Fed TFP**: not updated: {e}")
open(os.path.join(ROOT, "data", "sffed-file-structure.txt"), "w").write("\n".join(diag) + "\n")

# ---------------- what came out this week, in release names a reader knows ----------------
RELEASES = [(r"^(OPHNFB|PRS)", "BLS productivity report"), (r"^MFP", "BLS total factor productivity"),
            (r"^(GDPC1|GDP$|A191|A261|Y034|B985|B852|COE)", "BEA GDP report"), (r"^RVA", "BEA GDP by industry"),
            (r"^(CES|AWH|USPRIV|USINFO|LNS|LNU|CGBD|UNRATE)", "BLS jobs report"), (r"^JTS", "BLS job openings (JOLTS)"),
            (r"^LEU", "BLS weekly earnings"), (r"^RPSGENAI", "St. Louis Fed AI-use survey"), (r"^BAHBA", "Census business applications")]
news = []
for line in log:
    m = re.match(r"^- \*\*[^*]+\*\* \(([^)]+)\): (.*)$", line)
    if not m: continue
    # a revised release (e.g. BLS's second productivity estimate) adds no quarter, only revisions: count those too
    if "new observation" not in m.group(2) and not ("revised value" in m.group(2) and re.match(r"^(OPHNFB|PRS|GDPC1|A191|A261)", m.group(1))): continue
    lab = next((name for pat, name in RELEASES if re.match(pat, m.group(1))), None)
    if lab and lab not in news: news.append(lab)
try:
    if D["tfp"]["quarters"][-1][0] != PREV_TFP_Q: news.append("SF Fed productivity file")
except Exception: pass
# "New in the past week" is a rolling seven days: each release is logged with the day a run first saw it,
# so daily runs and reruns never wipe a release that came out a few days ago.
since = str(today - dt.timedelta(days=6))
seen = []
try:
    old = json.load(open(os.path.join(ROOT, "data", "news.json")))
    seen = [r for r in old.get("seen", []) if r[0] >= str(today - dt.timedelta(days=30))]
    if not seen and old.get("since"):   # files written before the dated log: keep what they listed
        seen = [[old["since"], x] for x in old.get("new", [])]
except Exception: pass
for x in news:
    if not any(name == x and d >= since for d, name in seen): seen.append([str(today), x])
news = []
for d, name in seen:
    if d >= since and name not in news: news.append(name)
json.dump({"asOf": str(today), "since": since, "new": news, "seen": seen, "problems": [re.sub(r"\*\*|^- ", "", p) for p in problems]},
          open(os.path.join(ROOT, "data", "news.json"), "w"), ensure_ascii=False, indent=1)

# ---------------- write ----------------
D["asOf"] = str(today)
json.dump(D, open(DP, "w"), ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, "data", "fetch-log.md"), "w") as f:
    f.write(f"# Fetch log, {today} (Tokyo)\n\n## Changes\n" + ("\n".join(log) if log else "- No new data.") + "\n")
    f.write("\n## Problems\n" + ("\n".join(problems) if problems else "- None.") + "\n")
print(open(os.path.join(ROOT, "data", "fetch-log.md")).read())
