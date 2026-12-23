"""Freshness check, run after every deploy. Never fails the deploy.

Looks at each source the site is built from. If anything is stale or failing, it opens (or comments on)
one GitHub issue titled "Site data check" so the owner gets an email; when everything is fresh again,
it closes that issue.

Usage: python3 tools/health.py   (needs GH_TOKEN and GITHUB_REPOSITORY in the Action; prints only when run locally)
"""
import json, os, re, subprocess
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JP = os.environ.get("JP_DIR", os.path.join(ROOT, "jp"))
OCC = os.environ.get("OCC_DIR", os.path.join(ROOT, "occ"))
today = datetime.now(timezone(timedelta(hours=9))).date()
problems = []

def age(d): return (today - date.fromisoformat(d[:10])).days

# 1. U.S. tracker data
try:
    D = json.load(open(os.path.join(ROOT, "data", "data.json")))
    if age(D["asOf"]) > 2: problems.append(f"AI productivity: U.S. data last fetched {D['asOf']} ({age(D['asOf'])} days ago). Check the 'Weekly data update' workflow.")
    log = open(os.path.join(ROOT, "data", "fetch-log.md")).read()
    p = log.split("## Problems", 1)[-1].strip()
    if p and p != "- None.": problems.append("AI productivity: some series did not update:\n" + p)
except Exception as e:
    problems.append(f"AI productivity: could not read the tracker data ({e}).")
try:
    reviewed = json.load(open(os.path.join(ROOT, "site", "attribution.json")))["reviewed"]
    if age(reviewed) > 100: problems.append(f"AI productivity: the attribution answer and study list were last reviewed {reviewed}. Update site/attribution.json.")
except Exception as e:
    problems.append(f"AI productivity: could not read the attribution review ({e}).")
try:
    cal = json.load(open(os.path.join(ROOT, "data", "calendar.json")))
    bad = [n for n in cal.get("notes", []) if "not read" in n]
    if bad and age(cal["asOf"]) <= 2: problems.append("Release calendar: " + "; ".join(bad))
except Exception: pass

# 1b. G20 data
try:
    g = json.load(open(os.path.join(ROOT, "data", "g20.json")))
    if age(g["asOf"]) > 2: problems.append(f"Big Economies: data last fetched {g['asOf']}.")
    if g.get("problems"): problems.append("Big Economies: " + "; ".join(g["problems"]))
except Exception as e:
    problems.append(f"Big Economies: could not read the data ({e}).")
try:
    n = json.load(open(os.path.join(ROOT, "data", "national.json")))
    if age(n["asOf"]) > 2: problems.append(f"Big Economies national data (Brazil, China, India): last fetched {n['asOf']}.")
    if n.get("problems"): problems.append("Big Economies national data: " + "; ".join(n["problems"]))
except Exception as e:
    problems.append(f"Big Economies national data: could not read it ({e}).")

try:
    x = json.load(open(os.path.join(ROOT, "data", "vitals_extra.json")))
    if age(x["checked"]) > 2: problems.append("Big Economies direct feeds last checked " + x["checked"])
    for code, rows in x["series"].items():
        for name, item in rows.items():
            if item.get("status") == "cached" and (not item.get("verified") or age(item["verified"]) > 2):
                problems.append(f"Big Economies direct source behind for {code} {name}")
except Exception as e:
    problems.append(f"Could not check direct economic releases ({e}).")

try:
    world = json.load(open(os.path.join(ROOT, "data", "world.json")))
    if age(world["asOf"]) > 2:
        problems.append("Big Economies additional price data last checked " + world["asOf"])
    for label, vector in (("trim", 108785715), ("median", 108785714)):
        info = world.get("can_core_meta", {}).get(label, {})
        series = world.get("can_core", {}).get(label, {})
        if (info.get("vectorId") != vector or info.get("productId") != 18100256 or not series
                or not info.get("verified") or age(info["verified"]) > 2 or age(max(series) + "-01") > 90):
            problems.append("Canada CPI-" + label + " needs a current, verified Statistics Canada series.")
except Exception as e:
    problems.append(f"Could not verify additional inflation data ({e}).")

# 2. Japan data
try:
    st = json.load(open(os.path.join(JP, "status.json")))
    if age(st["run_date_jst"]) > 2: problems.append(f"Japan vitals: data last fetched {st['run_date_jst']}. Check the 'Econ Vitals Japan fetch' workflow in econ-vitals-japan-data.")
    if not st.get("ok"): problems.append("Japan vitals: the last fetch failed, so the page keeps older data.")
    if st.get("stale_sources"): problems.append("Japan vitals: these sources didn't answer and kept older files: " + ", ".join(st["stale_sources"]) + ".")
    mof = open(os.path.join(JP, "data", "mof", "jgb_month"), encoding="utf-8", errors="replace").read()
    last = max(re.findall(r"^(\d{4})/(\d+)/(\d+)", mof, re.M), key=lambda t: (int(t[0]), int(t[1]), int(t[2])))
    jd = f"{last[0]}-{int(last[1]):02d}-{int(last[2]):02d}"
    if age(jd) > 7: problems.append(f"Japan vitals: latest JGB yield is from {jd}.")
except Exception as e:
    problems.append(f"Japan vitals: could not read the Japan data ({e}).")

# 3. Market cycle clock
try:
    c = json.load(open(os.path.join(OCC, "output", "clock.json")))
    if age(c["generated"]) > 9: problems.append(f"Open Cycle Clock: last built {c['generated']}. Check the 'Weekly update' workflow in mrtylerhorn-lgtm-open-cycle-clock.")
    lm = c["latest_month"]; months = (today.year - int(lm[:4])) * 12 + today.month - int(lm[5:7])
    if months > 3: problems.append(f"Open Cycle Clock: latest economic data is from {lm}.")
except Exception as e:
    problems.append(f"Open Cycle Clock: could not read its build ({e}).")

# China trade data have different release lags. Inspect observations, not file timestamps.
try:
    import surplus
    trade = surplus.build()
    latest_q = trade['account'][-1][0]
    sources = [('Customs', trade['months'][-1][0], 2),
               ('product breakdown', trade['latestProducts'], 3),
               ('partner breakdown', trade['latestPartners'], 3),
               ('integrated circuits', trade['chipEnd'], 3),
               ('gold', trade['goldEnd'], 3),
               ('volume indices', trade['volumes'][-1][0], 4),
               ('balance of payments', f"{latest_q[:4]}-{int(latest_q[-1])*3:02}", 6)]
    for name, k, limit in sources:
        if (today.year-int(k[:4]))*12+today.month-int(k[5:])>limit:
            problems.append(f"China surplus: latest {name} observation is {k}.")
except Exception as exc:
    problems.append(f"China surplus: could not validate the trade feeds ({exc}).")

TITLE = "Site data check"
body = (f"Checked {today} (Tokyo) after the deploy.\n\n" + "\n".join(f"- {p}" for p in problems) +
        "\n\nThe site keeps the last good numbers in the meantime. This issue closes itself once everything is fresh again.")
print("PROBLEMS:" if problems else "All sources fresh.", *problems, sep="\n")

repo = os.environ.get("GITHUB_REPOSITORY")
if not repo or not os.environ.get("GH_TOKEN"): raise SystemExit(0)
def gh(*a): return subprocess.run(["gh", *a, "-R", repo], capture_output=True, text=True)
try:
    found = json.loads(gh("issue", "list", "--state", "open", "--search", f'"{TITLE}" in:title', "--json", "number,title").stdout or "[]")
    num = next((i["number"] for i in found if i["title"] == TITLE), None)
    if problems and num: gh("issue", "comment", str(num), "--body", body)
    elif problems: gh("issue", "create", "--title", TITLE, "--body", body)
    elif num: gh("issue", "close", str(num), "--comment", f"All sources fresh again as of {today}.")
except Exception as e:
    print("could not update the issue:", e)
