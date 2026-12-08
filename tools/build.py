"""Econ Productivity Uplift build.

  python3 tools/build.py              full build: checks the narrative, writes site/index.html
  python3 tools/build.py --data-only  used by the GitHub Action: computes everything, writes
                                      data/facts.txt and data/facts.json, appends data/history.csv,
                                      and skips the narrative checks and the page

Reads data/data.json (written by tools/fetch.py), data/editorial.json (narrative and
calendar, written by the Claude task) and site/template.html. Every derived number, the
scorecard and the verdict are computed here from the data with fixed rules.
"""
import json, sys, os, csv, re, statistics as st
from datetime import date as _d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_ONLY = "--data-only" in sys.argv
D = json.load(open(os.path.join(ROOT, "data", "data.json")))
ED = json.load(open(os.path.join(ROOT, "data", "editorial.json")))
D["copy"], D["calendar"] = ED["copy"], ED["calendar"]
S = D["series"]

# ---------- helpers ----------
def _m1(x): return ("−" if x < 0 else "") + f"{abs(x):.1f}"
def qi(s):  # "2023Q4" -> int
    y, q = s.split("Q"); return int(y) * 4 + int(q) - 1
def qs(i): return f"{i // 4}Q{i % 4 + 1}"
def qp(s): y, q = s.split("Q"); return f"Q{q} {y}"
def qser(k):
    s = S[k]; assert s["freq"] == "Q", k; q0 = qi(s["start"])
    return {q0 + i: v for i, v in enumerate(s["values"]) if v is not None}
def mser(k):
    s = S[k]; assert s["freq"] == "M", k; y, m = map(int, s["start"].split("-")); m0 = y * 12 + m - 1
    return {m0 + i: v for i, v in enumerate(s["values"]) if v is not None}
def ms(i): return f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][i % 12]} {i // 12}"
def m2q(m):
    out = {}
    for k, v in m.items(): out.setdefault((k // 12) * 4 + (k % 12) // 3, []).append(v)
    return {q: sum(a) / len(a) for q, a in out.items() if len(a) == 3}
def cagr(p, a, b): return ((p[b] / p[a]) ** (4 / (b - a)) - 1) * 100
def yoy(p, b): return (p[b] / p[b - 4] - 1) * 100
def r1(x): return None if x is None else round(x, 1)
def r2(x): return None if x is None else round(x, 2)

BASE = qi("2023Q4")                 # start of the current stretch (Klein's)
TR_A, TR_B = qi("2003Q4"), qi("2019Q4")   # 2004-19 trend window
B90_A, B90_B = qi("1995Q4"), qi("2003Q4") # 1996-2003 boom

def windows(p, n, a, b):
    return [cagr(p, s, s + n) for s in range(a, b - n + 1)]

# ---------- headline productivity, two measures ----------
import math
def pace_block(key):
    p = qser(key); last = max(p); n = last - BASE
    now = cagr(p, BASE, last); trend = cagr(p, TR_A, TR_B)
    w = windows(p, n, TR_A, TR_B); w90 = windows(p, n, B90_A, B90_B)
    # noise test: quarterly annualized growth in 2004-19 sets the standard error of an n-quarter average
    g = [((p[i] / p[i - 1]) ** 4 - 1) * 100 for i in range(TR_A + 1, TR_B + 1)]
    se = st.pstdev(g) / math.sqrt(n); z = (now - trend) / se
    pval = 0.5 * math.erfc(z / math.sqrt(2)) * 100   # one-sided chance of a gap this big from noise alone
    return dict(last=qs(last), n=n, now=r2(now), trend=r2(trend), yoy=r2(yoy(p, last)), yoyPrev=r2(yoy(p, last - 4)),
                since2019=r2(cagr(p, qi("2019Q4"), last)), since2022=r2(cagr(p, qi("2022Q4"), last)),
                last4=r2(cagr(p, last - 4, last)), z=r2(z), chance=round(pval), se=r2(se),
                shareFaster=round(sum(x >= now for x in w) / len(w) * 100, 1),
                w0419=[r2(x) for x in w], w9703=[r2(x) for x in w90], min9703=r2(min(w90)) if w90 else None)

nfb = pace_block("oph")
nfc = pace_block("ophnfc")
# 1990s path comparison at the same horizon
p = qser("oph"); last = max(p); n = last - BASE
path_now = p[last] / p[BASE] * 100; path_90 = p[B90_A + n] / p[B90_A] * 100
path_trend = 100 * (1 + nfb["trend"] / 100) ** (n / 4)

# ---------- income-side check ----------
gdp, gdi = qser("gdpc1"), qser("gdi_real"); lc = min(max(gdp), max(gdi))
inc = dict(last=qs(lc), gdp=r2(cagr(gdp, BASE, lc)), gdi=r2(cagr(gdi, BASE, lc)))
inc["gap"] = r2(inc["gdi"] - inc["gdp"])

# ---------- efficiency ----------
T = D["tfp"]
sf = dict(since2023=T["sinceEnd2023"]["utilAdj"], fourQTfp=T["fourQ"]["tfp"], fourQUtilAdj=T["fourQ"]["utilAdj"],
          lastQ=T["quarters"][-1][0])
decomp = [dict(q=r[0], lp=r[1], tfp=r[2], util=r[3], utilAdj=r[4], inputs=r2(r[1] - r[2])) for r in T["quarters"]]
ba = S["tfp_bls_annual"]; y0 = int(ba["start"]); bv = ba["values"]; ly = y0 + len(bv) - 1
def ga(a, b): return ((bv[b - y0] / bv[a - y0]) ** (1 / (b - a)) - 1) * 100
bls_tfp = dict(lastYear=ly, since2023=r2(ga(2023, ly)), trend=r2(ga(2003, 2019)), boom=r2(ga(1995, 2003)),
               lastYearGrowth=r2(ga(ly - 1, ly)), prevYearGrowth=r2(ga(ly - 2, ly - 1)))

# ---------- working harder ----------
ww = mser("awhman"); lw = max(ww)
work = dict(last=ms(lw), now=ww[lw], yearAgo=ww[lw - 12], twoYearsAgo=ww[lw - 24],
            peak2018=max(v for k, v in ww.items() if k // 12 == 2018))

# ---------- sectors ----------
# groups: "users" (AI-using proxy, counted), "producers" (sells computing, shown not counted),
#         "handson" (counted comparison), "other" (shown only)
SECT = D["sectors"]; T0, T1 = qi("2009Q4"), qi("2019Q4")
sect = []
for s in SECT:
    va = qser("va_" + s["key"]); hr = m2q(mser("hrs_" + s["key"]))
    pp = {q: va[q] / hr[q] for q in va if q in hr}; lq_ = max(pp)
    now = cagr(pp, BASE, lq_); tr = cagr(pp, T0, T1)
    sect.append(dict(key=s["key"], name=s["name"], group=s["group"], last=qs(lq_), now=r2(now), trend=r2(tr),
                     diff=r2(now - tr), va=r2(cagr(va, BASE, lq_)), hrs=r2(cagr(hr, BASE, lq_)), _pp=pp, _tr=tr))
lq = min(qi(x["last"]) for x in sect); ns = lq - BASE
def speed(x, e): return cagr(x["_pp"], e - ns, e) - x["_tr"]   # speed-up vs own 2010-19 trend
users = [x for x in sect if x["group"] == "users"]; hands = [x for x in sect if x["group"] == "handson"]
def gap_at(e, hs=None):
    hs = hs or hands
    return st.mean(speed(x, e) for x in users) - st.mean(speed(x, e) for x in hs)
gap_now = gap_at(lq); gap_prev = gap_at(lq - 4)
loo = min(gap_at(lq, [h for h in hands if h is not d]) for d in hands)   # drop any one hands-on industry
gw = [gap_at(e) for e in range(T0 + ns, T1 + 1)]
prod = [x for x in sect if x["group"] == "producers"]
prod_hist = {x["key"]: max(speed(x, e) for e in range(T0 + ns, T1 + 1)) for x in prod}
sectors = dict(last=qs(lq), gap=r2(gap_now), gapYearAgo=r2(gap_prev), gapLeaveOneOut=r2(loo),
               gapMax1019=r2(max(gw)), gapMedian1019=r2(st.median(gw)),
               shareWider=int(sum(x >= gap_now for x in gw) / len(gw) * 100 + 0.5),
               producers=[dict(key=x["key"], name=x["name"], speed=r2(x["now"] - x["_tr"]), maxWindow1019=r2(prod_hist[x["key"]])) for x in prod],
               rows=[{k: v for k, v in x.items() if not k.startswith("_")} for x in sect])

# ---------- investment ----------
ir, sr, im = qser("ipe_real"), qser("software_real"), qser("imports_computers")
li = max(ir); ci, cs = qser("contrib_ipe"), qser("contrib_software")
inv = dict(last=qs(li), ipeYoy=r1(yoy(ir, li)), ipeYoyPrev=r1(yoy(ir, li - 4)), ipe2y=r1((ir[li] / ir[li - 8] - 1) * 100),
           swYoy=r1(yoy(sr, li)), impYoy=r1(yoy(im, li)), imp2y=r1((im[li] / im[li - 8] - 1) * 100),
           contrib4q=r2(st.mean(ci[k] + cs[k] for k in range(li - 3, li + 1))),
           ipeNom=round(S["ipe_nom"]["values"][-1]))

# ---------- rates ----------
fm = mser("fii10"); lf = max(fm)
rates = dict(daily=D["tipsLatestDaily"]["value"], dailyDate=D["tipsLatestDaily"]["date"], monthly=fm[lf],
             month=ms(lf), yearAgo=fm[lf - 12], band=[3.5, 4.5])

# ---------- stages added 2026-11-06: adoption, money, work, who gains ----------
import math as _m
def xser(k): s = S[k]; return list(zip(s["dates"], s["values"]))
def avg_n(p, e, n):
    xs = [p[k] for k in range(e - n + 1, e + 1) if k in p]
    return sum(xs) / len(xs) if xs else None
def mn(s): return s.replace("-", "−")   # typographic minus for readings built here
def pct_rank_above(now, hist): return round(sum(x >= now for x in hist) / len(hist) * 100)
# significance tiers (added 2026-11-06), used by every counted test:
#   chance <= 5%  -> "for"     shown as "Clear signal"
#   5% < chance <= 20% -> "mixed"  shown as "Suggestive"
#   chance > 20%, or moving the wrong way -> "against"  shown as "No signal"
def tier(chance, right_way=True):
    if not right_way or chance is None: return "against"
    return "for" if chance <= 5 else ("mixed" if chance <= 20 else "against")
TIER_WORD = {"for": "clear signal", "mixed": "suggestive", "against": "no signal"}

# Adoption (St. Louis Fed Real-Time Population Survey)
def survey(k):
    obs = xser(k); d, v = obs[-1]; y, mo = int(d[:4]), int(d[5:7])
    prev = [(dd, vv) for dd, vv in obs if (int(dd[:4]) * 12 + int(dd[5:7])) <= (y - 1) * 12 + mo]
    # survey readings bounce, so compare the average of the last two readings with the two a year earlier
    last2 = [x for _, x in obs[-2:]]
    ya = [x for _, x in prev[-2:]] if len(prev) >= 2 else None
    return dict(date=d, now=r1(v), avg2=r1(sum(last2) / len(last2)), yearAgoAvg2=r1(sum(ya) / len(ya)) if ya else None,
                first=r1(obs[0][1]), firstDate=obs[0][0], series=[[dd, r1(vv)] for dd, vv in obs])
adopt = {k: survey(k) for k in ("ai_use_work", "ai_daily_work", "ai_timesave", "ai_use_comp", "ai_use_mgmt", "ai_use_office", "ai_use_transport")}
aw = adopt["ai_use_work"]; adopt_prev = aw["series"][-2][1]
adopt_level = "mainstream" if aw["avg2"] >= 50 else ("spreading" if aw["avg2"] >= 25 else "early")
adopt_status = {"mainstream": "Mainstream", "spreading": "Spreading", "early": "Early"}[adopt_level]

# Money: tech investment (computers and related equipment + software, current $) relative to payroll
ipe_n, sw_n, coe = qser("ipe_nom"), qser("software_nom"), qser("comp_employees")
rq = sorted(set(ipe_n) & set(sw_n) & set(coe)); ratio = {q: (ipe_n[q] + sw_n[q]) / coe[q] * 100 for q in rq}
lr = rq[-1]; pre = [ratio[q] for q in rq if q < qi("2023Q1")]
money = dict(last=qs(lr), ratio=r1(ratio[lr]), yearAgo=r1(ratio[lr - 4]), at2023Q4=r1(ratio[BASE]), maxPre2023=r1(max(pre)), maxPre2023Q=qs(max((q for q in rq if q < qi("2023Q1")), key=lambda q: ratio[q])), since=qs(rq[0]),
             series=[[qs(q), r2(ratio[q])] for q in rq])
money_status = ("Surging" if ratio[lr] > max(pre) and ratio[lr] > ratio[lr - 4] else ("Rising" if ratio[lr] > ratio[lr - 4] else "Flat"))

# Work 1: young graduates' job-finding edge (12-month averages; household survey, Oct 2025 missing)
gy, go, ay = mser("unemp_grads_2024"), mser("unemp_grads_25plus"), mser("unemp_2024")
E = max(gy); MB = 2023 * 12 + 11  # Dec 2023
edge = lambda e: avg_n(gy, e, 12) - avg_n(ay, e, 12)          # young grads minus all 20-24 (negative = grads do better)
ygap = lambda e: avg_n(gy, e, 12) - avg_n(go, e, 12)          # young grads minus older grads
hist_e = [edge(e) for e in range(2001 * 12 + 11, 2019 * 12 + 12)]
ng = E - MB; dedge = lambda e: edge(e) - edge(e - ng)            # change in the edge; positive = graduates' advantage narrowing
hist_de = [dedge(e) for e in range(2001 * 12 + 11 + ng, 2019 * 12 + 12)]
grads_chance = pct_rank_above(dedge(E), hist_de) if dedge(E) > 0 else None
hist_y = [ygap(e) for e in range(2001 * 12 + 11, 2019 * 12 + 12)]
grads = dict(last=ms(E), young=r1(avg_n(gy, E, 12)), allYoung=r1(avg_n(ay, E, 12)), older=r1(avg_n(go, E, 12)),
             edge=r1(edge(E)), edgeYearAgo=r1(edge(E - 12)), edge2023=r1(edge(MB)), edgeMin0219=r1(min(hist_e)), edgeMax0219=r1(max(hist_e)),
             change=r2(dedge(E)), chance=grads_chance, histStart=ms(2001 * 12 + 11 + ng), maxChange=r2(max(hist_de)), months=ng,
             ygap=r1(ygap(E)), ygapMax0219=r1(max(hist_y)), ygapMin0219=r1(min(hist_y)),
             series=[[ms(e), r2(avg_n(gy, e, 12)), r2(avg_n(ay, e, 12)), r2(avg_n(go, e, 12))] for e in range(2000 * 12 + 11, E + 1, 3)])
# each work test compares the change since Dec 2023 with every same-length change ending by Dec 2019
L_grads = tier(grads_chance, dedge(E) > 0)

# Work 2: jobs in AI-exposed services vs all private jobs (same-length windows)
pv, cs, cn, inf_ = mser("emp_private"), mser("emp_compsys"), mser("emp_consulting"), mser("emp_info")
Ej = min(max(pv), max(cs)); nj = Ej - MB
gch = lambda p, a, b: (p[b] / p[a] - 1) * 100
jdiff = lambda e: gch(cs, e - nj, e) - gch(pv, e - nj, e)
hist_j = [jdiff(e) for e in range(min(cs) + nj, 2019 * 12 + 12)]
jobs_chance = round(sum(x <= jdiff(Ej) for x in hist_j) / len(hist_j) * 100) if jdiff(Ej) < 0 else None
jobs = dict(last=ms(Ej), months=nj, compsys=r1(gch(cs, MB, Ej)), private=r1(gch(pv, MB, Ej)), consulting=r1(gch(cn, MB, Ej)),
            info=r1(gch(inf_, MB, Ej)), diff=r1(jdiff(Ej)), diffYearAgo=r1(jdiff(Ej - 12)), minHist=r1(min(hist_j)), medHist=r1(st.median(hist_j)), shareWorse=round(sum(x <= jdiff(Ej) for x in hist_j) / len(hist_j) * 100), chance=jobs_chance, histStart=ms(min(cs) + nj),
            series={k: [[ms(e), r2(p[e] / p[MB] * 100)] for e in range(2019 * 12 + 11, Ej + 1)] for k, p in (("compsys", cs), ("info", inf_), ("consulting", cn), ("private", pv))})
L_jobs = tier(jobs_chance, jdiff(Ej) < 0)
# sensitivity: start the work tests in Dec 2022 (ChatGPT's launch) instead of Dec 2023
M22 = 2022 * 12 + 11
_ng2 = E - M22; _de2 = lambda e: edge(e) - edge(e - _ng2); _h2 = [_de2(e) for e in range(2001 * 12 + 11 + _ng2, 2019 * 12 + 12)]
_nj2 = Ej - M22; _jd2 = lambda e: gch(cs, e - _nj2, e) - gch(pv, e - _nj2, e); _hj2 = [_jd2(e) for e in range(min(cs) + _nj2, 2019 * 12 + 12)]
from2022 = dict(gradsChange=r2(_de2(E)), gradsChance=pct_rank_above(_de2(E), _h2) if _de2(E) > 0 else None,
                jobsCompsys=r1(gch(cs, M22, Ej)), jobsPrivate=r1(gch(pv, M22, Ej)), jobsGap=r1(_jd2(Ej)),
                jobsChance=round(sum(x <= _jd2(Ej) for x in _hj2) / len(_hj2) * 100) if _jd2(Ej) < 0 else None)

# Work 3: pay structure, managers vs office and administrative support workers (median weekly earnings, 4-quarter averages)
pm, po, pa = qser("pay_mgmt"), qser("pay_office"), qser("pay_all")
Lp = max(pm); npq = Lp - BASE
a4 = lambda p, e: avg_n(p, e, 4)
prat = lambda e: a4(pm, e) / a4(po, e)
pch = lambda e: (prat(e) / prat(e - npq) - 1) * 100
hist_p = [pch(e) for e in range(qi("2000Q4") + npq, qi("2019Q4") + 1)]
pay_chance = pct_rank_above(pch(Lp), hist_p) if pch(Lp) > 0 else None
pay = dict(last=qs(Lp), ratio=r2(prat(Lp)), ratio2023=r2(prat(BASE)), ratio2019=r2(prat(qi("2019Q4"))), change=r1(pch(Lp)), maxHist=r1(max(hist_p)), chance=pay_chance, histStart=qs(qi("2000Q4") + npq),
           mgmtGrowth=r1(((a4(pm, Lp) / a4(pm, BASE)) ** (4 / npq) - 1) * 100), officeGrowth=r1(((a4(po, Lp) / a4(po, BASE)) ** (4 / npq) - 1) * 100),
           allGrowth=r1(((a4(pa, Lp) / a4(pa, BASE)) ** (4 / npq) - 1) * 100),
           series=[[qs(e), r2(prat(e))] for e in range(qi("2000Q4"), Lp + 1) if a4(pm, e) and a4(po, e)])
L_pay = tier(pay_chance, pch(Lp) > 0)
work_leans = {"graduates": L_grads, "exposedJobs": L_jobs, "payStructure": L_pay}
work_tests = {k: v == "for" for k, v in work_leans.items()}
nw = sum(work_tests.values()); nw_s = sum(v == "mixed" for v in work_leans.values())
# stage rule: needs clear signals; suggestive ones are shown but don't move the status
work_status = "Clear shift" if nw == 3 else ("Early signs" if nw == 2 else "Not yet")

# Who gains: labor's share of income in the nonfarm business sector
ls = qser("labor_share"); Ll = max(ls); nl = Ll - BASE
ls_now = cagr(ls, BASE, Ll); ls_tr = cagr(ls, TR_A, TR_B)
gls = [((ls[i] / ls[i - 1]) ** 4 - 1) * 100 for i in range(TR_A + 1, TR_B + 1)]
z_ls = (ls_now - ls_tr) / (st.pstdev(gls) / _m.sqrt(nl)); chance_ls = round(0.5 * _m.erfc(-z_ls / _m.sqrt(2)) * 100)
share = dict(last=qs(Ll), now=r1(ls[Ll]), at2023=r1(ls[BASE]), at2019=r1(ls[qi("2019Q4")]), pace=r2(ls_now), trend=r2(ls_tr), chance=chance_ls,
             recordLow=ls[Ll] <= min(ls.values()), since=S["labor_share"]["start"][:4], prevQ=r1(ls[Ll - 1]),
             series=[[qs(q), r2(ls[q])] for q in sorted(ls)])
L_share = tier(chance_ls, ls_now < ls_tr)
gains_status = {"for": "Shifting to capital", "mixed": "Leaning to capital", "against": "No clear shift"}[L_share]

# Benchmarks for claims people make: the Brynjolfsson-Gordon bet, and the latest quarter in context
o_ = qser("oph"); Lo = max(o_); b19 = qi("2019Q4"); end29 = qi("2029Q4")
bet_pace = cagr(o_, b19, Lo); need = ((1.018 ** 10 * o_[b19] / o_[Lo]) ** (4 / (end29 - Lo)) - 1) * 100
qg = [((o_[i] / o_[i - 1]) ** 4 - 1) * 100 for i in range(qi("2004Q1"), qi("2019Q4") + 1)]
lq_g = ((o_[Lo] / o_[Lo - 1]) ** 4 - 1) * 100
bench = dict(last=qs(Lo), betPace=r2(bet_pace), betNeed=r2(need), latestQ=r1(lq_g), shareQuartersAsFast=round(sum(x >= lq_g for x in qg) / len(qg) * 100),
             avg0719=r2(cagr(o_, qi("2007Q4"), qi("2019Q4"))))

# New firms (context)
bh = mser("biz_apps_hp"); Eb = max(bh)
firms = dict(last=ms(Eb), now=round(avg_n(bh, Eb, 12)), at2023=round(avg_n(bh, MB, 12)), at2019=round(avg_n(bh, 2019 * 12 + 11, 12)))

# ---------- charts (redesign 2026-11-06): the six key charts and their data-driven headlines ----------
def have(k): return bool(S.get(k, {}).get("values"))
Z95, Z80 = 1.645, 0.8416
charts = {}

# 3. industries: AI use vs productivity speed-up
rps = {}
for n_i in range(1, 21):
    s = S.get(f"ai_ind_{n_i}")
    if s and s.get("values"):
        t = s["title"]; nm = t.split("Work:")[-1].split("(")[0].strip() if "Work:" in t else t
        rps[nm] = sum(s["values"][-2:]) / len(s["values"][-2:])
def rp(key): return next((v for k, v in rps.items() if k.lower().startswith(key.lower())), None)
def wavg(pairs):
    pairs = [(v, w) for v, w in pairs if v is not None and w]
    return sum(v * w for v, w in pairs) / sum(w for _, w in pairs) if pairs else None
def lastv(k): return S[k]["values"][-1] if have(k) else None
IND = [("construction", "Construction", lambda: rp("Construction")), ("mfg", "Manufacturing", lambda: rp("Manufacturing")),
       ("wholesale", "Wholesale trade", lambda: rp("Wholesale")), ("retail", "Retail trade", lambda: rp("Retail")),
       ("transport", "Transportation & warehousing", lambda: rp("Transportation")), ("info", "Information", lambda: rp("Information")),
       ("finance", "Finance & insurance", lambda: rp("Finance")), ("pst", "Professional, scientific & technical", lambda: rp("Professional")),
       ("health", "Education & health", lambda: wavg([(rp("Educational"), lastv("emp_educ")), (rp("Health"), lastv("emp_health"))])),
       ("leisure", "Leisure & hospitality", lambda: wavg([(rp("Arts"), lastv("emp_arts")), (rp("Accommodation"), lastv("emp_accom"))]))]
pts = []
for key, name, f in IND:
    if have("hrs_" + key): hm = mser("hrs_" + key)
    elif have("emp_" + key) and have("awh_" + key):   # no hours index published: employment x parent sector's average weekly hours
        e_, w_ = mser("emp_" + key), mser("awh_" + key); hm = {m: e_[m] * w_[m] for m in e_ if m in w_}
    else: continue
    use = f()
    if use is None or not have("va_" + key): continue
    va = qser("va_" + key); hr = m2q(hm); pp = {q: va[q] / hr[q] for q in va if q in hr}; L_ = max(pp)
    if T0 not in pp or BASE not in pp: continue
    sp = cagr(pp, BASE, L_) - cagr(pp, T0, T1)
    Q19 = qi("2019Q4"); oq = va[L_] / va[BASE]; hq = hr[L_] / hr[BASE]
    pts.append(dict(key=key, name=name, use=r1(use), speed=r2(sp), now=r2(cagr(pp, BASE, L_)), trend=r2(cagr(pp, T0, T1)), last=qs(L_), producer=key == "info",
                    pre=r2(cagr(pp, Q19, BASE)), outG=r2((oq ** (4 / (L_ - BASE)) - 1) * 100), hrsG=r2((hq ** (4 / (L_ - BASE)) - 1) * 100),
                    outTr=r2(((va[T1] / va[T0]) ** (4 / (T1 - T0)) - 1) * 100), hrsTr=r2(((hr[T1] / hr[T0]) ** (4 / (T1 - T0)) - 1) * 100)))
def ols(P):
    if len(P) < 4: return None
    xs, ys = [p["use"] for p in P], [p["speed"] for p in P]; mx, my = st.mean(xs), st.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs); sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys)); syy = sum((y - my) ** 2 for y in ys)
    b = sxy / sxx; r = sxy / math.sqrt(sxx * syy)
    # t-test on the slope, one-sided (more AI use -> bigger speed-up); normal approximation is too generous at small n, so use t with n-2 df
    n_ = len(P); tstat = r * math.sqrt((n_ - 2) / (1 - r * r)) if abs(r) < 1 else 99
    def tcdf_upper(t, df):  # survival function of Student t via the incomplete beta continued fraction
        x = df / (df + t * t)
        def betacf(a, b, x):
            qab, qap, qam = a + b, a + 1, a - 1; c, d = 1.0, 1 - qab * x / qap; d = 1 / d; h = d
            for m in range(1, 200):
                m2 = 2 * m; aa = m * (b - m) * x / ((qam + m2) * (a + m2)); d = 1 / (1 + aa * d); c = 1 + aa / c; h *= d * c
                aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2)); d = 1 / (1 + aa * d); c = 1 + aa / c; h *= d * c
            return h
        a, b = df / 2, 0.5
        lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        ib = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x)) * betacf(a, b, x) / a
        return 0.5 * ib if t > 0 else 1 - 0.5 * ib
    return dict(n=n_, slope10=r2(b * 10), r=r2(r), intercept=r2(my - b * mx), chance=round(tcdf_upper(tstat, n_ - 2) * 100))
_users = [p for p in pts if not p["producer"]]; _fx = ols(_users)
if _fx:   # robustness: drop each industry in turn and keep the worst case
    _drop = [(p["name"], ols([q for q in _users if q is not p])) for p in _users]
    _w = max(_drop, key=lambda d: d[1]["chance"])
    _fx.update(robustChance=_w[1]["chance"], robustDropped=_w[0], robustR=_w[1]["r"])
_pre_pts = [dict(p, speed=p["pre"] - p["trend"]) for p in _users]; _vs_pts = [dict(p, speed=p["now"] - p["pre"]) for p in _users]
charts["industries"] = dict(points=pts, fit=ols(pts), fitExInfo=_fx, pre=ols(_pre_pts), vsPre=ols(_vs_pts),
                            surveyDate=S["ai_ind_9"]["dates"][-1] if have("ai_ind_9") else None)


# ---------- scorecard (fixed rules) ----------
fp_slope = mn(f"{charts['industries']['fitExInfo']['slope10']:+.1f}") if charts["industries"]["fitExInfo"] else ""
_pre = charts["industries"].get("pre") or {}; _vs = charts["industries"].get("vsPre") or {}
_fp_pre, _fp_vs, _fp_vs_c = _pre.get("slope10", 0), _vs.get("slope10", 0), _vs.get("chance")
jobs_gap = mn(f"{jobs['diff']:+.1f}")
def lean_pace(x): return tier(x["chance"], x["now"] > x["trend"])
L_nfb, L_nfc = lean_pace(nfb), lean_pace(nfc)
# efficiency noise test: same z-test as output per hour, using the spread of quarterly SF Fed figures in 2004-19
TN = T["noise"]; se_sf = TN["sdQ0419"] / math.sqrt(TN["nSince2023"]); z_sf = (TN["since2023Exact"] - TN["avg0419"]) / se_sf
sf.update(trend=r2(TN["avg0419"]), z=r2(z_sf), chance=round(0.5 * math.erfc(z_sf / math.sqrt(2)) * 100),
          lo90=r1(TN["since2023Exact"] - 1.645 * se_sf), hi90=r1(TN["since2023Exact"] + 1.645 * se_sf))
L_inc = "caution" if inc["gap"] < -0.5 else "pass"
L_sf = tier(sf["chance"], TN["since2023Exact"] > TN["avg0419"])
L_bls = "context"   # annual, no utilization adjustment and no noise test: shown as a cross-check only
L_work = "caution" if work["now"] - work["twoYearsAgo"] >= 0.5 else "pass"
# industry test (from 2026-11-06): across industries (Information excluded, since it builds AI), does more AI use go with a bigger
# productivity speed-up? chance = one-sided t-test on the slope, taking the worst case when any one industry is dropped
# industry test: the pre-specified two-group gap (AI-user proxy vs hands-on industries), scored on the tiers.
# The cross-industry slope (chart 3) was found after looking at the data and partly predates AI, so it is shown as exploratory, not counted.
_fp = charts["industries"]["fitExInfo"]
sectors["chance"] = sectors["shareWider"]
L_sec = L_gap = tier(sectors["shareWider"], gap_now > 0 and loo > 0)
L_fp = tier(max(_fp["chance"], _fp["robustChance"]), _fp["slope10"] > 0) if _fp else "against"

def arrow(now, prev, unit="%", what="Past year"):
    if prev is None: return None
    d = round(now, 1) - round(prev, 1); w = "up" if d > 0.05 else ("down" if d < -0.05 else "little changed")
    return dict(dir="up" if d > 0.05 else ("down" if d < -0.05 else "flat"), text=f"{what}: {_m1(now)}{unit}, {w} from {_m1(prev)}{unit} a year earlier")

def tier_txt(lean): return {"for": "That is a clear signal (5% or less).", "mixed": "That is suggestive (between 5% and 20%), not yet clear.", "against": "That is within normal noise (above 20%)."}[lean]
def chance_txt(x, lean):
    return f"Given how noisy quarterly data are, chance alone would produce a gap this large about {x['chance']}% of the time. " + tier_txt(lean)
ub = users[0]["name"] if users else "AI users"
P0 = sectors["producers"][0] if sectors["producers"] else None
G_AD, G_MO, G_WK, G_OUT, G_WHO, G_CX = ("Adoption: are people using it?", "Money: are firms investing?", "Work: are jobs and pay shifting?",
                                         "Output: is productivity rising faster?", "Who gains?", "Context")
def mdate(d): y, mo = int(d[:4]), int(d[5:7]); return f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][mo-1]} {y}"
score = [
 dict(id="adopt", group=G_AD, name="Workers using generative AI at work", lean="context", counted=False,
      reading=f"{int(aw['now']+0.5)}%", detail=f"Share of employed adults aged 18–64 who used generative AI for work in the past week, St. Louis Fed survey, {mdate(aw['date'])}" + (f", down from {int(adopt_prev+0.5)}% in the reading before. Survey readings bounce, so the trend below averages two." if adopt_prev - aw['now'] >= 1 else ".") + f" Highest in computer and math jobs ({int(adopt['ai_use_comp']['now']+0.5)}%) and management ({int(adopt['ai_use_mgmt']['now']+0.5)}%); lower in office support ({int(adopt['ai_use_office']['now']+0.5)}%) and transportation ({int(adopt['ai_use_transport']['now']+0.5)}%). Time it saves equals about {adopt['ai_timesave']['now']:.1f}% of all hours worked, by users' own estimates.",
      trend=arrow(aw["avg2"], aw["yearAgoAvg2"], "%", "Average of the last two readings")),
 dict(id="money", group=G_MO, name="Tech investment relative to payroll", lean="context", counted=False,
      reading=f"{money['ratio']:.1f}%", detail=f"Business spending on information-processing equipment (computers, communications gear and instruments) and software, as a share of total employee pay, {qp(money['last'])}. Before 2023 the peak was {money['maxPre2023']:.1f}% ({qp(money['maxPre2023Q'])}). Much of the recent jump is data-center equipment, and these are dollar figures, so part of the rise is prices.",
      trend=arrow(money["ratio"], money["yearAgo"], "%", "Latest")),
 dict(id="inv", group=G_MO, name="Tech equipment investment (inflation-adjusted)", lean="context", counted=False,
      reading=mn(f"{inv['ipeYoy']:+.0f}%"), detail=f"Real spending on information-processing equipment over the past year to {qp(inv['last'])}. Imports of computers rose {inv['impYoy']:.0f}%, so much of it is built abroad. More machines can lift output per hour without any efficiency gain.",
      trend=arrow(inv["ipeYoy"], inv["ipeYoyPrev"], "%", "Growth over the past year")),
 dict(id="grads", group=G_WK, name="Young graduates' job-finding edge", lean=L_grads, counted=True,
      reading=mn(f"{grads['change']:+.1f} pts"), detail=f"Change since Dec 2023 in how much better college graduates aged 20–24 do than all 20–24-year-olds (unemployment, 12-month averages, to {grads['last']}). Graduates now average {grads['young']:.1f}% against {grads['allYoung']:.1f}%, an edge of {-grads['edge']:.1f} points; it was {-grads['edge2023']:.1f} at the end of 2023, already smaller than in any month of 2002–19. " + (f"Narrowing of {grads['change']:.1f} points over {grads['months']} months: {grads['chance']}% of same-length stretches from {grads['histStart']} to Dec 2019 narrowed as much. " if grads['chance'] is not None else "The edge has not narrowed since then. ") + tier_txt(L_grads) + " The edge also swings with the business cycle.",
      trend=arrow(-grads["edge"], -grads["edgeYearAgo"], " pts", "Graduates' edge")),
 dict(id="jobs", group=G_WK, name="Jobs in computer systems design", lean=L_jobs, counted=True,
      reading=mn(f"{jobs['compsys']:+.1f}%"), detail=mn(f"Change since Dec 2023, to {jobs['last']}, against {jobs['private']:+.1f}% for all private jobs; information jobs {jobs['info']:+.1f}%. ") + (f"The gap with all private jobs ({jobs_gap} points) was as bad in {jobs['chance']}% of same-length stretches from {jobs['histStart']} to Dec 2019, all of them right after the dot-com bust. " if jobs['chance'] is not None else "It has kept pace with all private jobs. ") + tier_txt(L_jobs) + " Tech hiring also slumped in 2023 as interest rates rose, before most firms used AI.",
      trend=arrow(jobs["diff"], jobs["diffYearAgo"], " pts", "Gap vs all private jobs")),
 dict(id="pay", group=G_WK, name="Management, business & financial pay vs office support", lean=L_pay, counted=True,
      reading=mn(f"{pay['change']:+.1f}%"), detail=f"Change since late 2023 in median weekly pay of management, business and financial workers relative to office and administrative support workers, to {qp(pay['last'])}. One theory (Imas, Koh and Legg, 2026) predicts people who coordinate work gain while routine specialists lose; this group mixes managers with accountants and analysts, so it is a rough proxy. " + (f"So far office pay has grown faster ({pay['officeGrowth']:.1f}% a year vs {pay['mgmtGrowth']:.1f}%), the opposite. " if pay["change"] <= 0 else f"{pay['chance']}% of same-length stretches from {pay['histStart']} to 2019 saw a rise as large. ") + tier_txt(L_pay),
      trend=None),
 dict(id="nfb", group=G_OUT, name="Output per hour, nonfarm business", lean=L_nfb, counted=True,
      reading=f"{nfb['now']:.1f}%/yr", detail=f"Since the end of 2023, against {nfb['trend']:.1f}% in 2004–19. {chance_txt(nfb, L_nfb)}",
      trend=arrow(nfb["yoy"], nfb["yoyPrev"], "%", "Growth over the past year")),
 dict(id="nfc", group=G_OUT, name="Output per hour, nonfinancial corporations", lean=L_nfc, counted=False,
      reading=f"{nfc['now']:.1f}%/yr", detail=f"Since the end of 2023, against {nfc['trend']:.1f}% in 2004–19. {chance_txt(nfc, L_nfc)} This measure leaves out the self-employed and the harder-to-measure parts of the economy.",
      trend=arrow(nfc["yoy"], nfc["yoyPrev"], "%", "Growth over the past year")),
 dict(id="inc", group=G_OUT, name="Income-side check", lean=L_inc, counted=False,
      reading=mn(f"{inc['gap']:+.1f} pts"), detail=f"Real income (GDI) minus real output (GDP) growth. GDI has grown {inc['gdi']:.1f}% a year since end-2023, against {inc['gdp']:.1f}% for GDP, through {qp(inc['last'])}. " + ("Income is keeping pace, so output isn't obviously overstated." if L_inc == "pass" else "Income is lagging, so output and productivity may be overstated."),
      trend=None),
 dict(id="sf", group=G_OUT, name="Underlying efficiency (SF Fed)", lean=L_sf, counted=True,
      reading=mn(f"{sf['since2023']:+.1f}%/yr"), detail=f"Since end-2023, after removing more machines, more skills and working harder (average of the SF Fed's quarterly figures), against {sf['trend']:.1f}% a year in 2004–19 and about {T['periods'][1][3]:.1f}% in the 1996–2003 boom. " + (f"Chance alone would produce a gain this large about {sf['chance']}% of the time. " if TN["since2023Exact"] > TN["avg0419"] else "It is below its 2004–19 pace. ") + tier_txt(L_sf),
      trend=None),
 dict(id="bls", group=G_OUT, name="Official TFP (BLS, annual)", lean=L_bls, counted=False,
      reading=f"{bls_tfp['since2023']:.1f}%/yr", detail=f"2023–{bls_tfp['lastYear']}, against {bls_tfp['trend']:.1f}% in 2004–19 and {bls_tfp['boom']:.1f}% in 1996–2003. No adjustment for working harder, so it overstates efficiency in a hot economy.",
      trend=arrow(bls_tfp["lastYearGrowth"], bls_tfp["prevYearGrowth"], "%", f"Growth in {bls_tfp['lastYear']}")),
 dict(id="work", group=G_OUT, name="Working harder (factory hours)", lean=L_work, counted=False,
      reading=f"{work['now']:.1f} hrs", detail=f"Weekly hours of factory production workers, {work['last']}, against {work['twoYearsAgo']:.1f} two years earlier (2018 peak {work['peak2018']:.1f}). A quick gauge of whether a hot economy is making people work harder; the SF Fed's adjustment uses a broader set of hours across industries.",
      trend=arrow(work["now"], work["yearAgo"], " hrs", "Latest")),
 dict(id="fp", group=G_OUT, name="Industries: more AI use, bigger speed-up? (exploratory)", lean="context", counted=False,
      reading=mn(f"{_fp['slope10']:+.1f} pts") if _fp else "n/a", detail=(f"Across {_fp['n']} industries (Information left out), each 10 points more AI use goes with {fp_slope} points faster productivity growth since the end of 2023 than in 2010–19 (chance {_fp['chance']}%, up to {_fp['robustChance']}% dropping any one industry). But the same pattern was already there in 2019–23, before AI use at work (slope {mn(f'{_fp_pre:+.1f}')}), and against each industry's own 2019–23 pace the slope is {mn(f'{_fp_vs:+.1f}')} (chance {_fp_vs_c}%). Found after looking at the data, so not counted.") if _fp else "Not enough industry data.",
      trend=None),
 dict(id="sec", group=G_OUT, name="AI users vs hands-on industries", lean=L_sec, counted=True,
      reading=mn(f"{sectors['gap']:+.1f} pts"), detail=mn(f"How much more {ub.lower()} sped up than retail, leisure and construction, each measured against its own 2010–19 pace. {sectors['shareWider']:.0f}% of 2010–19 stretches showed a gap at least as large, and dropping any one hands-on industry leaves {sectors['gapLeaveOneOut']:+.1f} pts. ") + tier_txt(L_sec),
      trend=arrow(sectors["gap"], sectors["gapYearAgo"], " pts", "Gap")),
]
if P0:
    score.append(dict(id="prod", group=G_OUT, name=f"AI producers: {P0['name'].lower()}", lean="context", counted=False,
      reading=mn(f"{P0['speed']:+.1f} pts"), detail=mn(f"Speed-up in output per hour since end-2023 against its own 2010–19 pace, bigger than in any 2010–19 stretch (max {P0['maxWindow1019']:+.1f})." if P0["speed"] > P0["maxWindow1019"] else f"Speed-up in output per hour since end-2023 against its own 2010–19 pace (2010–19 max {P0['maxWindow1019']:+.1f}).") + " This industry includes data centers and software publishers, which build and sell AI, so it shows AI production rather than use.",
      trend=None))
score += [
 dict(id="share", group=G_WHO, name="Workers' share of business income", lean=L_share, counted=True,
      reading=mn(f"{share['pace']:+.1f}%/yr"), detail=mn(f"Change in labor's share of nonfarm business income since the end of 2023, against {share['trend']:+.1f}% a year in 2004–19. ") + (f"It is the lowest on record (the series begins in {share['since']}). " if share["recordLow"] else "") + f"Chance alone would produce a decline this fast about {share['chance']}% of the time. " + tier_txt(L_share) + f" The share is pay per hour divided by output per hour, so a quarter of fast productivity growth pulls it down until pay catches up; it fell from {share['prevQ']:.1f} to {share['now']:.1f} last quarter. If machines substitute for people, more of the gains go to owners of capital.",
      trend=None),
 dict(id="firms", group=G_CX, name="New businesses likely to hire", lean="context", counted=False,
      reading=f"{firms['now']/1000:.0f}k/mo", detail=f"High-propensity business applications, 12-month average to {firms['last']}, against {firms['at2023']/1000:.0f}k at the end of 2023 and {firms['at2019']/1000:.0f}k in 2019. A wave of lean AI-native startups would show up here.",
      trend=None),
 dict(id="rates", group=G_CX, name="Inflation-adjusted interest rates", lean="context", counted=False,
      reading=f"{rates['daily']:.1f}%", detail=f"10-year TIPS yield on {rates['dailyDate']}. Markets tend to push this up when they expect faster growth, but deficits and Fed policy move it too. In the late-1990s boom it was about 3.5–4.5% (Klein's estimate).",
      trend=arrow(rates["monthly"], rates["yearAgo"], "%", f"{rates['month']} average")),
]

# ---------- verdict (stage rules 2026-11-06: every test scored by the same tiers; status needs clear signals) ----------
faster = nfb["now"] > nfb["trend"]
out_leans = {"pace": L_nfb, "efficiency": L_sf, "industries": L_sec}
tests = {k: v == "for" for k, v in out_leans.items()}
n_for = sum(tests.values()); n_sug = sum(v == "mixed" for v in out_leans.values())
if not faster: verdict = "No evidence"
elif n_for == 3 and L_work != "caution": verdict = "Showing up"
elif n_for >= 2: verdict = "Early signs"
else: verdict = "Not yet"
# the same structure under the Oct 30 test definitions, kept for comparison
o_tests = [nfb["chance"] <= 5 and faster, sf["since2023"] >= 1.0, gap_now >= 1.0 and loo >= 1.0 and sectors["shareWider"] == 0]
oct30 = "No evidence" if not faster else ("Showing up" if all(o_tests) and L_work != "caution" else ("Early signs" if sum(o_tests) >= 2 else "Not yet"))
def stage_tone(status_good, leans): return "for" if status_good else ("mixed" if any(v in ("for", "mixed") for v in leans) else "against")
def cs_txt(nc, ns): return f"{nc} clear · {ns} suggestive"
# rules in use before 2026-10-30 (efficiency only), kept for comparison
if not faster and sf["since2023"] <= 0: old = "No evidence"
elif sf["since2023"] >= 1.5 and nfb["now"] >= 2.5 and L_work != "caution": old = "Showing up"
elif sf["since2023"] >= 1.0 and sf["fourQTfp"] >= 1.0: old = "Early signs"
else: old = "Not yet"

derived = dict(nfb=nfb, nfc=nfc, path=dict(n=n, now=r1(path_now), boom=r1(path_90), trend=r1(path_trend)),
               income=inc, sf=sf, decomp=decomp, blsTfp=bls_tfp, work=work, sectors=sectors, invest=inv, rates=rates,
               scorecard=score, tests=tests, testsFor=n_for, testsSuggestive=n_sug, verdict=verdict, verdictOldRules=old, verdictOct30=oct30,
               chances=dict(pace=nfb["chance"], efficiency=sf["chance"], industries=sectors["chance"], graduates=grads["chance"], exposedJobs=jobs["chance"], payStructure=pay["chance"], laborShare=share["chance"]),
               adopt=adopt, money=money, grads=grads, jobs=jobs, pay=pay, share=share, bench=bench, firms=firms,
               from2022=from2022, workTests=work_tests, workFor=nw, workSuggestive=nw_s, workLeans=work_leans, outLeans=out_leans,
               stages=[dict(key="adopt", name="Adoption", q="Are people using it?", status=adopt_status, tone="context", reading=f"{int(aw['now']+0.5)}% of workers"),
                       dict(key="money", name="Money", q="Are firms investing?", status=money_status, tone="context", reading=f"{money['ratio']:.1f}% of payroll"),
                       dict(key="work", name="Work", q="Are jobs and pay shifting?", status=work_status, tone=stage_tone(nw >= 2, work_leans.values()), reading=cs_txt(nw, nw_s)),
                       dict(key="output", name="Output", q="Is productivity rising faster?", status=verdict, tone=stage_tone(verdict in ("Early signs", "Showing up"), out_leans.values()), reading=cs_txt(n_for, n_sug)),
                       dict(key="gains", name="Who gains", q="Is income shifting to capital?", status=gains_status, tone=L_share, reading=mn(f"labor share {share['pace']:+.1f}%/yr"))])

# recessions (NBER, via USREC) as [start, end] in decimal years
rec = []
if have("usrec"):
    um = mser("usrec"); on = None
    for m in sorted(um):
        if um[m] == 1 and on is None: on = m
        if um[m] == 0 and on is not None: rec.append([round(on / 12, 3), round(m / 12, 3)]); on = None
    if on is not None: rec.append([round(on / 12, 3), round((max(um) + 1) / 12, 3)])
charts["recessions"] = rec

# 1. productivity: rolling 3-year growth since 1950, eras, noise band, what next quarter would take
po = qser("oph"); Lp1 = max(po); q0 = min(po)
roll = [[qs(q), r2(((po[q] / po[q - 12]) ** (1 / 3) - 1) * 100)] for q in range(q0 + 12, Lp1 + 1)]
ERAS = [("1948–73", "1947Q4", "1973Q4"), ("1974–95", "1973Q4", "1995Q4"), ("1996–2003", "1995Q4", "2003Q4"),
        ("2004–19", "2003Q4", "2019Q4"), ("2020–23", "2019Q4", "2023Q4"), ("Since 2023", "2023Q4", None)]
def era_q(a, b, last): return qi(a), (last if b is None else qi(b))
eras = [dict(label=l, a=a, b=b or qs(Lp1), pace=r2(cagr(po, *era_q(a, b, Lp1)))) for l, a, b in ERAS if qi(a) >= q0]
gq = [((po[i] / po[i - 1]) ** 4 - 1) * 100 for i in range(TR_A + 1, TR_B + 1)]
band12 = Z95 * st.pstdev(gq) / math.sqrt(12)
n1 = nfb["n"] + 1; tgt = nfb["trend"] + Z95 * st.pstdev(gq) / math.sqrt(n1)
need_q = ((po[BASE] * (1 + tgt / 100) ** (n1 / 4) / po[Lp1]) ** 4 - 1) * 100
qtrs = [[qs(q), r2(((po[q] / po[q - 1]) ** 4 - 1) * 100)] for q in range(Lp1 - 15, Lp1 + 1)]
charts["prod"] = dict(quarters=qtrs, latestQ=bench["latestQ"], shareQuartersAsFast=bench["shareQuartersAsFast"], avg0719=bench["avg0719"], roll=roll, eras=eras, last=qs(Lp1), latest3y=roll[-1][1], trend=nfb["trend"], bandLo=r2(nfb["trend"] - band12),
                      bandHi=r2(nfb["trend"] + band12), since2023=nfb["now"], chance=nfb["chance"], nextQForClear=r1(need_q),
                      boom=next(e["pace"] for e in eras if e["label"] == "1996–2003"), golden=next(e["pace"] for e in eras if e["label"] == "1948–73"))

# 2. growth accounting by era (SF Fed quarterly components; averages of annualized quarterly growth)
CP = {qi(r[0]): r[1:] for r in T.get("components", [])}
if CP:
    Lc = max(CP); acc = []
    for l, a, b in ERAS:
        A, B = era_q(a, b, Lc); qs_ = [q for q in range(A + 1, B + 1) if q in CP]
        if len(qs_) < 4: continue
        m = [sum(CP[q][j] for q in qs_) / len(qs_) for j in range(5)]
        itq = [CP[q][5] for q in qs_ if len(CP[q]) > 5 and CP[q][5] is not None]
        it_ = sum(itq) / len(itq) if len(itq) == len(qs_) else None
        acc.append(dict(label=l, lp=r2(m[0]), capital=r2(m[1]), itcap=None if it_ is None else r2(it_), othcap=None if it_ is None else r2(m[1] - it_),
                        labor=r2(m[2]), util=r2(m[3]), eff=r2(m[4])))
    charts["acct"] = dict(eras=acc, last=qs(Lc))

# 5b. occupations: AI use vs employment change relative to trend (CPS major groups, 12-month averages)
def ai_occ(ns):   # average of the two latest readings; groups that span several survey occupations use a simple average (no weights published)
    v = [sum(S[f"ai_occ_{n}"]["values"][-2:]) / 2 for n in ns if have(f"ai_occ_{n}")]
    return sum(v) / len(v) if len(v) == len(ns) else None
OCC = [("occ_mgmt", "Management, business & financial", [1, 2]), ("occ_prof", "Professional & related", [3, 4, 5, 6, 7, 8, 9, 10]),
       ("occ_sales", "Sales", [16]), ("occ_office", "Office & admin support", [17]), ("occ_service", "Service", [11, 12, 13, 14, 15]),
       ("occ_constr", "Construction & extraction", [19]), ("occ_install", "Installation & repair", [20]), ("occ_prod", "Production", [21]),
       ("occ_transport", "Transportation & moving", [22])]
opts = []
_tot = {}
for key, _, _ in OCC:
    if have(key):
        for m, v in mser(key).items(): _tot[m] = _tot.get(m, 0) + v
_n_occ = sum(have(k) for k, _, _ in OCC); _totE = max(m for m in _tot) if _tot else None
for key, name, ns in OCC:
    if not have(key): continue
    em = mser(key); Eo = max(em); use = ai_occ(ns)
    a23, now_, t23, tnow = avg_n(em, MB, 12), avg_n(em, Eo, 12), avg_n(_tot, MB, 12), avg_n(_tot, Eo, 12)
    if None in (a23, now_, t23, tnow, use): continue
    g_now = ((now_ / a23) ** (12 / (Eo - MB)) - 1) * 100; g_tr = ((tnow / t23) ** (12 / (Eo - MB)) - 1) * 100   # trend column = all groups combined
    opts.append(dict(key=key, name=name, use=r1(use), speed=r2(g_now - g_tr), now=r2(g_now), trend=r2(g_tr), last=ms(Eo), mixed=len(ns) > 1, producer=False))
_ofit = ols(opts)
if _ofit:
    _od = [(p["name"], ols([q for q in opts if q is not p])) for p in opts]; _ow = max(_od, key=lambda d: d[1]["chance"] if d[1]["slope10"] < 0 else -1)
    # for jobs the AI story predicts a NEGATIVE slope, so the one-sided chance is for a slope this negative
    def neg_chance(f): return 100 - f["chance"]
    _ofit.update(chanceNeg=neg_chance(_ofit), robustChanceNeg=max(neg_chance(d[1]) for d in _od))
charts["occupations"] = dict(points=opts, fit=_ofit)

# 4. AI-related investment: contribution to real GDP growth, by year, net of imported computers
ce, cs_, gg = qser("contrib_ipe"), qser("contrib_software"), qser("gdp_growth")
imr = qser("imports_computers"); imn = qser("imports_computers_nom") if have("imports_computers_nom") else None; gn = qser("gdp_nom")
def imp_c(q):
    if q - 1 not in imr or q not in imr: return None
    g = 400 * math.log(imr[q] / imr[q - 1])   # log growth, so volatile quarters don't inflate the average
    share = (imn[q - 1] / gn[q - 1]) if imn and q - 1 in imn and q - 1 in gn else None
    return None if share is None else -g * share
Lx = min(max(ce), max(cs_), max(gg)); years = []
for y in range(1996, Lx // 4 + 1):
    qq = [q for q in range(y * 4, y * 4 + 4) if q <= Lx]
    if not qq: continue
    ic = [imp_c(q) for q in qq]
    years.append(dict(year=y, partial=len(qq) < 4, quarters=len(qq), ipe=r2(st.mean(ce[q] for q in qq)), sw=r2(st.mean(cs_[q] for q in qq)),
                      imp=r2(st.mean(ic)) if all(v is not None for v in ic) else None, gdp=r2(st.mean(gg[q] for q in qq))))
l4 = list(range(Lx - 3, Lx + 1)); i4 = [imp_c(q) for q in l4]
charts["capex"] = dict(years=years, last=qs(Lx), last4=dict(ipe=r2(st.mean(ce[q] for q in l4)), sw=r2(st.mean(cs_[q] for q in l4)),
                       imp=r2(st.mean(i4)) if all(v is not None for v in i4) else None, gdp=r2(st.mean(gg[q] for q in l4))),
                       peak4q90s=r2(max(st.mean(ce[q] + cs_[q] for q in range(e - 3, e + 1)) for e in range(min(ce) + 3, qi("2002Q4") + 1))),
                       peak4q90sEnd=qs(max(range(min(ce) + 3, qi("2002Q4") + 1), key=lambda e: st.mean(ce[q] + cs_[q] for q in range(e - 3, e + 1)))),
                       importsRealYoy=r1((imr[Lx] / imr[Lx - 4] - 1) * 100) if Lx in imr and Lx - 4 in imr else None)

# 5. young graduates vs all workers (12-month averages)
if have("unrate"):
    ur = mser("unrate")
    ser5 = [[ms(e), r2(avg_n(gy, e, 12)), r2(avg_n(ay, e, 12)), r2(avg_n(ur, e, 12))] for e in range(2000 * 12 + 11, E + 1) if avg_n(ur, e, 12)]
    gapnow = avg_n(gy, E, 12) - avg_n(ur, E, 12)
    histg = [avg_n(gy, e, 12) - avg_n(ur, e, 12) for e in range(2000 * 12 + 11, 2019 * 12 + 12)]
    D22, D23 = 2022 * 12 + 11, 2023 * 12 + 11
    charts["grads"] = dict(gapDec2022=r1(avg_n(gy, D22, 12) - avg_n(ur, D22, 12)), gapDec2023=r1(avg_n(gy, D23, 12) - avg_n(ur, D23, 12)),
                           edgeDec2022=r1(edge(D22)), series=ser5, last=ms(E), young=grads["young"], allYoung=grads["allYoung"], all=r1(avg_n(ur, E, 12)),
                           gap=r1(gapnow), gapMax0019=r1(max(histg)), gapAboveAll0019=round(sum(g > 0 for g in histg) / len(histg) * 100),
                           change=grads["change"], chance=grads["chance"], edge=grads["edge"], edge2023=grads["edge2023"])

# 6. labor share since 1947
charts["share"] = dict(series=share["series"], now=share["now"], recordLow=share["recordLow"], since=share["since"], pace=share["pace"],
                       trend=share["trend"], chance=share["chance"], prevQ=share["prevQ"], at2019=share["at2019"])

# what would change the answer
nn = TN["nSince2023"]; sdq = TN["sdQ0419"]; av = TN["since2023Exact"]; m0 = TN["avg0419"]
def eff_need(z): return (m0 + z * sdq / math.sqrt(nn + 1)) * (nn + 1) - av * nn
charts["watch"] = dict(nextQForClear=r1(need_q), effNextQForSuggestive=r1(eff_need(Z80)), effNextQForClear=r1(eff_need(Z95)),
                       effMaxQ0419=r1(max(T["components"][i][5] for i in range(len(T["components"])) if "2004Q1" <= T["components"][i][0] <= "2019Q4")) if T.get("components") else None)
derived["charts"] = charts

# ---------- the measurement the page leads with (added 2026-12-08; verdict rules above unchanged) ----------
# How much faster output per hour has grown since end-2023 than in 2004-19, with a 90% range from the same
# noise model the pace test uses, how far that leaves the level above the old trend, and where the extra
# comes from in the SF Fed's growth accounting (since 2023 minus 2004-19, points a year).
_xs = nfb["now"] - nfb["trend"]
measure = dict(last=nfb["last"], n=nfb["n"], now=nfb["now"], trend=nfb["trend"], excess=r1(_xs),
               lo90=r1(_xs - Z95 * nfb["se"]), hi90=r1(_xs + Z95 * nfb["se"]),
               levelGap=r1((((1 + nfb["now"] / 100) / (1 + nfb["trend"] / 100)) ** (nfb["n"] / 4) - 1) * 100))
_acc = {e["label"]: e for e in charts.get("acct", {}).get("eras", [])}
if "Since 2023" in _acc and "2004–19" in _acc:
    _a, _b = _acc["Since 2023"], _acc["2004–19"]
    _d = lambda k: None if _a.get(k) is None or _b.get(k) is None else r2(_a[k] - _b[k])
    measure["parts"] = dict(total=_d("lp"), util=_d("util"), capital=_d("capital"), itcap=_d("itcap"), othcap=_d("othcap"),
                            labor=_d("labor"), eff=_d("eff"), effLo=r1(sf["lo90"] - sf["trend"]), effHi=r1(sf["hi90"] - sf["trend"]),
                            last=charts["acct"]["last"])
derived["measure"] = measure

# ---------- checks ----------
for k, s in S.items():
    assert all(isinstance(x, (int, float)) or (x is None and s.get("allowGaps")) for x in s["values"]), k
    if not s["values"]:
        assert DATA_ONLY or s.get("optional"), f"series {k} ({s['id']}) has no data; check data/fetch-log.md"
        print(f"WARNING: series {k} ({s['id']}) has no data")
for r in T["quarters"]: assert abs(r[2] - r[3] - r[4]) < 0.06, ("util-adj check", r)
C = D["copy"]
if not DATA_ONLY:
    for side in ("caseFor", "caseAgainst"):
        assert 3 <= len(C[side]) <= 5 and all(x["h"] and x["body"] for x in C[side]), side

# ---------- the weekly note and the calendar, written by rules (no hand-written commentary) ----------
def _tier(c): return "no signal" if c in (None, "", "None") or float(c) > 20 else ("clear" if float(c) <= 5 else "suggestive")
moved = []
try:
    hist = list(csv.DictReader(open(os.path.join(ROOT, "data", "history.csv"))))
    from datetime import date as _d
    a0 = _d.fromisoformat(D["asOf"])
    prev = [r for r in hist if (a0 - _d.fromisoformat(r["asOf"])).days >= 5]
    if prev:
        p = prev[-1]
        if p["verdict"] != verdict: moved.append(f"The answer moved from \u201c{p['verdict']}\u201d to \u201c{verdict}\u201d.")
        for key, lab, now_c in [("nfbChance", "The pace test", nfb["chance"]), ("efficiencyChance", "The working-smarter test", sf["chance"]),
                                ("industryChance", "The industry test", sectors["chance"])]:
            if _tier(p.get(key)) != _tier(now_c): moved.append(f"{lab} moved from {_tier(p.get(key))} to {_tier(now_c)}.")
        for key, lab in [("adoption", "Adoption"), ("money", "Money"), ("work", "Jobs and pay"), ("gains", "Who gains")]:
            now_s = next(s["status"] for s in derived["stages"] if s["name"].startswith(lab.split()[0]) or (lab == "Jobs and pay" and s["key"] == "work"))
            if p.get(key) and p[key] != now_s: moved.append(f"{lab} moved from {p[key].lower()} to {now_s.lower()}.")
except Exception as e:
    print("WARNING: weekly comparison skipped:", e)
try: NEWS = json.load(open(os.path.join(ROOT, "data", "news.json")))
except Exception: NEWS = {"new": [], "problems": []}
try:
    CAL = [r for r in json.load(open(os.path.join(ROOT, "data", "calendar.json")))["rows"] if r[0] >= D["asOf"]]
except Exception:
    CAL = []
if not CAL: CAL = [r for r in D.get("calendar", []) if not re.match(r"^\d{4}-\d\d-\d\d$", r[0]) or r[0] >= D["asOf"]]
D["calendar"] = CAL
new = NEWS.get("new", [])
def _lst(a): return a[0] if len(a) == 1 else ", ".join(a[:-1]) + " and " + a[-1]
if moved: head = moved[0] if len(moved) == 1 else "Changed in the past week: " + " ".join(moved)
elif new: head = "New data in the past week, same answer."
else: head = "No new data in the past week, so the answer stands."
body = (f"New in the past week: {_lst(new)}." if new else "No new releases in the past week.") + (" " + " ".join(moved[1:]) if len(moved) > 1 else "")
nxt = next((r for r in CAL if re.match(r"^\d{4}-\d\d-\d\d$", r[0])), None)
tail = (f"Next: {nxt[1]} on {_d.fromisoformat(nxt[0]).strftime('%b')} {int(nxt[0][8:])} ({nxt[2] if nxt[2][1:2].isupper() else nxt[2][0].lower() + nxt[2][1:]})." if nxt else "")
probs = NEWS.get("problems", [])
# series that failed to update go to the site's data check, not the reader
derived["weekly"] = dict(head=head, body=body, next=tail.strip(), moved=moved, new=new)
D["derived"] = derived

import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print("FACTS (the narrative must agree with these):")
    print(f"  TIERS: chance <=5% clear signal, 5-20% suggestive, >20% or wrong direction no signal. Stage statuses count clear signals only.")
    print(f"  verdict: {verdict}  (output tests: {n_for} clear, {n_sug} suggestive; {dict((k, TIER_WORD[v]) for k, v in out_leans.items())}); under Oct 30 test definitions: {oct30}; under pre-Oct-30 rules: {old}")
    print(f"  nonfarm business: {nfb['now']}%/yr since 2023Q4 to {nfb['last']} vs trend {nfb['trend']}; z {nfb['z']}, chance {nfb['chance']}% -> {TIER_WORD[L_nfb]}; yoy {nfb['yoy']}; {nfb['shareFaster']}% of overlapping 2004-19 windows as fast; 1997-2003 min {nfb['min9703']}; since 2019Q4 {nfb['since2019']}")
    print(f"  nonfinancial corps: {nfc['now']}%/yr vs {nfc['trend']}; z {nfc['z']}, chance {nfc['chance']}%; yoy {nfc['yoy']}; {nfc['shareFaster']}% of windows as fast")
    print(f"  1990s path at +{n}q: now {path_now:.1f}, boom {path_90:.1f}, trend {path_trend:.1f}")
    print(f"  income check through {inc['last']}: GDI {inc['gdi']} vs GDP {inc['gdp']}")
    print(f"  SF Fed util-adj since 2023: {sf['since2023']} (exact {TN['since2023Exact']}) vs 2004-19 avg {sf['trend']}; z {sf['z']}, chance {sf['chance']}% -> {TIER_WORD[L_sf]}; four-quarter TFP {sf['fourQTfp']}, util-adj {sf['fourQUtilAdj']}")
    print(f"  BLS TFP {2023}-{bls_tfp['lastYear']}: {bls_tfp['since2023']} vs 2004-19 {bls_tfp['trend']}, 1996-2003 {bls_tfp['boom']}")
    print(f"  workweek {work['last']}: {work['now']} (year ago {work['yearAgo']}, two years ago {work['twoYearsAgo']}, 2018 peak {work['peak2018']})")
    print(f"  industries through {sectors['last']}: users-vs-hands-on speed-up gap {sectors['gap']} (year ago {sectors['gapYearAgo']}; leave-one-out min {sectors['gapLeaveOneOut']}; {sectors['shareWider']}% of 2010-19 windows as wide, max {sectors['gapMax1019']}) -> {TIER_WORD[L_sec]} (counted); chart 3's cross-industry slope is exploratory, not counted; producers {sectors['producers']}")
    for x in sectors["rows"]: print(f"     [{x['group']}] {x['name']}: {x['now']} vs 2010-19 {x['trend']} (speed-up {x['diff']}); output {x['va']}, hours {x['hrs']}")
    print(f"  investment {inv['last']}: real IPE yoy {inv['ipeYoy']}% (2y {inv['ipe2y']}%), software {inv['swYoy']}%, computer imports {inv['impYoy']}% (2y {inv['imp2y']}%), contrib to GDP growth {inv['contrib4q']}pp avg 4q")
    _M = derived["measure"]; _P = _M.get("parts", {})
    print(f"  MEASURE (the page's headline): output per hour {_M['now']}%/yr since 2023Q4 vs {_M['trend']} in 2004-19 = {_M['excess']:+} pts/yr (90% range {_M['lo90']} to {_M['hi90']}); level {_M['levelGap']}% above the old trend; extra growth by source (SF Fed, since 2023 minus 2004-19): total {_P.get('total')} = working harder {_P.get('util')} + equipment {_P.get('capital')} [tech {_P.get('itcap')}, other {_P.get('othcap')}] + skills {_P.get('labor')} + efficiency {_P.get('eff')} (90% range {_P.get('effLo')} to {_P.get('effHi')})")
    print(f"  STAGES: " + " | ".join(f"{s['name']}: {s['status']} ({s['reading']})" for s in derived["stages"]))
    print(f"  adoption {aw['date']}: {aw['now']}% of employed adults use genAI for work (avg of last 2 {aw['avg2']}, a year earlier {aw['yearAgoAvg2']}; first {aw['first']} in {aw['firstDate']}); previous reading {adopt_prev}; daily use {adopt['ai_daily_work']['now']}%; time saved {adopt['ai_timesave']['now']}% of work hours; computer/math {adopt['ai_use_comp']['now']}, management {adopt['ai_use_mgmt']['now']}, office {adopt['ai_use_office']['now']}, transport {adopt['ai_use_transport']['now']}")
    print(f"  money {money['last']}: tech investment (info-processing equipment + software, current $) {money['ratio']}% of payroll (year ago {money['yearAgo']}, end-2023 {money['at2023Q4']}, max before 2023 {money['maxPre2023']} in {money['maxPre2023Q']}; data from {money['since']})")
    print(f"  WORK ({nw} clear, {nw_s} suggestive; {dict((k, TIER_WORD[v]) for k, v in work_leans.items())}):")
    print(f"     young grads through {grads['last']}: grads 20-24 {grads['young']}% vs all 20-24 {grads['allYoung']}% (edge {grads['edge']}, year ago {grads['edgeYearAgo']}, end-2023 {grads['edge2023']}; 2002-19 range {grads['edgeMin0219']} to {grads['edgeMax0219']}); older grads {grads['older']}%, young-minus-older {grads['ygap']} (2002-19 range {grads['ygapMin0219']} to {grads['ygapMax0219']}); TEST: edge change since Dec 2023 {grads['change']} pts (positive = narrowing), chance {grads['chance']}% of windows {grads['histStart']}-Dec 2019 narrowing as much (max {grads['maxChange']}) -> {TIER_WORD[L_grads]}")
    print(f"     jobs Dec 2023 to {jobs['last']}: computer systems design {jobs['compsys']}%, private {jobs['private']}%, information {jobs['info']}%, consulting {jobs['consulting']}%; gap {jobs['diff']} (year ago {jobs['diffYearAgo']}; 2002-19 worst {jobs['minHist']} (dot-com bust), median {jobs['medHist']}, {jobs['shareWorse']}% of windows {jobs['histStart']}-Dec 2019 as bad) -> {TIER_WORD[L_jobs]}")
    print(f"     pay to {pay['last']}: managers/office ratio {pay['ratio']} (end-2023 {pay['ratio2023']}, 2019 {pay['ratio2019']}); change {pay['change']}% (max in windows {pay['histStart']}-2019Q4 {pay['maxHist']}; chance {pay['chance']}); growth since end-2023 managers {pay['mgmtGrowth']}%/yr, office {pay['officeGrowth']}%/yr, all {pay['allGrowth']}%/yr -> {TIER_WORD[L_pay]}  [pay series = management, business and financial operations vs office and administrative support]")
    print(f"  who gains {share['last']}: labor share index {share['now']} (end-2023 {share['at2023']}, 2019 {share['at2019']}); {share['pace']}%/yr since end-2023 vs 2004-19 {share['trend']}; chance {share['chance']}% -> {TIER_WORD[L_share]}; previous quarter {share['prevQ']}; lowest on record (series begins {share['since']}): {share['recordLow']} -> {gains_status}")
    print(f"  benchmarks {bench['last']}: latest quarter {bench['latestQ']}% annualized ({bench['shareQuartersAsFast']}% of 2004-19 quarters as fast); 2007-19 avg {bench['avg0719']}; Brynjolfsson-Gordon bet pace since 2019Q4 {bench['betPace']}% vs 1.8 needed; rest of decade needs {bench['betNeed']}%/yr")
    _K = derived["charts"]; _I = _K["industries"]["fitExInfo"] or {}
    print(f"  CHARTS (each chart's headline is written by the page from these):")
    print(f"     1 productivity: 3-year growth {_K['prod']['latest3y']}% to {_K['prod']['last']}; noise band around 2004-19 trend {_K['prod']['bandLo']} to {_K['prod']['bandHi']}; eras " + ", ".join(f"{e['label']} {e['pace']}" for e in _K['prod']['eras']))
    if "acct" in _K: print("     2 growth accounting (total = capital per hour [IT + other] + workforce skills + utilization + underlying efficiency): " + "; ".join(f"{e['label']} {e['lp']} = {e['capital']} [{e['itcap']} + {e['othcap']}] + {e['labor']} + {e['util']} + {e['eff']}" for e in _K['acct']['eras']) + f"; efficiency since 2023 90% range {sf['lo90']} to {sf['hi90']}")
    print(f"     3 industries: AI use vs speed-up, excluding Information: n {_I.get('n')}, slope {_I.get('slope10')} pts per 10 pts of use, r {_I.get('r')}, chance {_I.get('chance')}%, worst case dropping one industry {_I.get('robustChance')}% (dropping {_I.get('robustDropped')}); points " + ", ".join(f"{p['name']} {p['use']}%/{p['speed']:+}" for p in _K['industries']['points']))
    _L4 = _K['capex']['last4']; print(f"     4 tech investment, 4 quarters to {_K['capex']['last']}: equipment {_L4['ipe']} + software {_L4['sw']} pts of GDP growth {_L4['gdp']} (gross; computer imports, not netted, {_L4['imp']}; real computer imports {_K['capex']['importsRealYoy']}% over the year); best 4 quarters before 2003: {_K['capex']['peak4q90s']} (to {_K['capex']['peak4q90sEnd']})")
    _pr, _vp = _K["industries"]["pre"] or {}, _K["industries"]["vsPre"] or {}
    print(f"     3 placebo: same regression on 2019Q4-2023Q4 speed-up vs 2010-19: slope {_pr.get('slope10')}, chance {_pr.get('chance')}%; since-2023 vs each industry's 2019-23 pace: slope {_vp.get('slope10')}, chance {_vp.get('chance')}% -> the slope is exploratory, not counted")
    print(f"     work tests from Dec 2022 instead of Dec 2023: graduates' edge narrowed {from2022['gradsChange']} pts (chance {from2022['gradsChance']}%); computer systems design {from2022['jobsCompsys']}% vs private {from2022['jobsPrivate']}%, gap {from2022['jobsGap']} (chance {from2022['jobsChance']}%)")
    if "grads" in _K: print(f"     5 unemployment 12m avg {_K['grads']['last']}: grads 20-24 {_K['grads']['young']}, all 20-24 {_K['grads']['allYoung']}, all workers {_K['grads']['all']}; grads minus all workers {_K['grads']['gap']} (2000-19 max {_K['grads']['gapMax0019']})")
    _O = _K["occupations"]["fit"] or {}
    print(f"     5b occupations: AI use vs employment growth since Dec 2023 minus growth of all nine groups combined: n {_O.get('n')}, slope {_O.get('slope10')} pts per 10 pts of use, r {_O.get('r')}, chance of a slope this negative {_O.get('chanceNeg')}%, worst case dropping one {_O.get('robustChanceNeg')}%; points " + ", ".join(f"{p['name']} {p['use']}%/{p['speed']:+}" for p in _K['occupations']['points']))
    print(f"     6 labor share {_K['share']['now']} (record low {_K['share']['recordLow']})")
    print(f"     watch: next-quarter productivity growth needed for a clear pace signal {_K['watch']['nextQForClear']}% annualized; efficiency needed next quarter to become suggestive {_K['watch']['effNextQForSuggestive']}%")
    print(f"  new businesses (high-propensity applications, 12m avg) {firms['last']}: {firms['now']} (end-2023 {firms['at2023']}, 2019 {firms['at2019']})")
    print(f"  rates: daily {rates['daily']} on {rates['dailyDate']}; {rates['month']} avg {rates['monthly']} (year ago {rates['yearAgo']})")
facts = buf.getvalue()
print(facts, end="")
open(os.path.join(ROOT, "data", "facts.txt"), "w").write(f"data as of {D['asOf']}\n" + facts)
json.dump(derived, open(os.path.join(ROOT, "data", "facts.json"), "w"), ensure_ascii=False, indent=1)

if DATA_ONLY and "--log-history" in sys.argv:
    hp = os.path.join(ROOT, "data", "history.csv"); new = not os.path.exists(hp)
    row = dict(asOf=D["asOf"], verdict=verdict, verdictOldRules=old, testsFor=n_for,
               pace=tests["pace"], efficiency=tests["efficiency"], industries=tests["industries"],
               nfb=nfb["now"], nfbChance=nfb["chance"], nfc=nfc["now"], utilAdjSince2023=sf["since2023"],
               industryGap=sectors["gap"], workweek=work["now"], ipeRealYoy=inv["ipeYoy"], tips=rates["daily"],
               verdictOct30=oct30, testsSuggestive=n_sug, efficiencyChance=sf["chance"], industryChance=sectors["chance"],
               adoption=adopt_status, money=money_status, work=work_status, gains=gains_status,
               gradsChance=grads["chance"], jobsChance=jobs["chance"], payChance=pay["chance"], laborShareChance=share["chance"])
    rows = list(csv.DictReader(open(hp))) if not new else []
    rows = [r for r in rows if r["asOf"] != D["asOf"]] + [{k: str(v) for k, v in row.items()}]
    with open(hp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys())); w.writeheader(); w.writerows(rows)

if not DATA_ONLY:
    tpl = open(os.path.join(ROOT, "site", "template.html")).read()
    assert tpl.count("__DATA__") == 1
    html = tpl.replace("__DATA__", json.dumps(D, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"))
    out = os.path.join(ROOT, "site", "index.html")
    open(out, "w").write(html)
    print("built", out, len(html), "bytes")
