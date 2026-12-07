"""Assemble theimbalance.net into a folder (default: dist/).

  /                 front page: who Tyler is, the live tracker, writing, projects, contact
  /blog/            writing index
  /china/           essay (site/imbalance/china/index.html), wrapped in the site header and footer
  /pears/           essay (site/imbalance/pears/pears.txt)
  /china-spillover/ post (site/imbalance/spillover/body.html)
  /productivity/    the tracker (site/index.html; run tools/build.py first), wrapped and restyled red

Usage: python3 tools/site.py [outdir]
"""
import json, os, re, sys, html, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "dist")
SITE = "https://theimbalance.net"
EMAIL = "tyler@theimbalance.net"
esc = lambda s: html.escape(str(s), quote=True)

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600;8..60,700&family=Inter:wght@400;500;600;700&display=swap">')

POSTS = [  # newest first: (url, kicker, title, dek)
    ("/china-spillover/", "Post · Trade", "When a Richer China Makes Everyone Else Poorer",
     "Goldman Sachs says China's growth now drags on the rest of the world. That isn't crank economics. It's basic math that fits on an index card."),
    ("/china/", "Essay · Trade", "China's surplus starts at home",
     "China doesn't run a surplus because it is winning at trade. It runs one because its own people can't afford what they make."),
    ("/pears/", "Essay · AI and philosophy", "Pears",
     "Even if we solve alignment, Augustine's pear theft points to another way it fails: a mind that knows the good and chooses against it."),
]

# ---------- shared chrome: header and footer, scoped with th- classes so it can sit on any page ----------
CHROME_CSS = """
/* VOICE  a working economist's desk: calm, exact, confident; nothing decorative
   IDEA   a research note's cover sheet: name, one claim, a live reading, then the papers
   PICTURE the live tracker panel, a dark band with three signal meters
   COLOUR white and ink, warm grey rules, one red (#d7140c) for action and the brand
   TYPE   Source Serif 4 for names, titles and figures; Inter for everything you click */
.th-h,.th-f{--th-bg:#fff;--th-ink:#111418;--th-mut:#5d636a;--th-line:#e2e0dc;--th-red:#d7140c;font-family:Inter,system-ui,-apple-system,sans-serif}
@media (prefers-color-scheme:dark){.th-h,.th-f{--th-bg:#0f1113;--th-ink:#eceef0;--th-mut:#a2a9b0;--th-line:#262a2e;--th-red:#ff5a4f}}
.th-h,.th-f{margin:0;padding:0;max-width:none;width:auto}
.th-h::before,.th-h::after,.th-f::before,.th-f::after{content:none;display:none}
.th-h{position:sticky;top:0;z-index:50;background:color-mix(in srgb,var(--th-bg) 92%,transparent);backdrop-filter:saturate(1.4) blur(10px);-webkit-backdrop-filter:saturate(1.4) blur(10px);border-bottom:1px solid var(--th-line)}
.th-in{max-width:1120px;margin:0 auto;padding:0 max(18px,env(safe-area-inset-left,0px));display:flex;align-items:center;gap:20px;min-height:58px}
.th-brand{display:flex;align-items:center;gap:10px;color:var(--th-ink);text-decoration:none;margin-right:auto}
.th-brand i{width:12px;height:12px;background:var(--th-red);flex:none}
.th-brand b{font:700 18px/1 "Source Serif 4",Georgia,serif;letter-spacing:-.01em;white-space:nowrap}
.th-brand span{font:500 13px/1 Inter,system-ui,sans-serif;color:var(--th-mut);padding-left:10px;border-left:1px solid var(--th-line);white-space:nowrap}
.th-nav{display:flex;gap:22px;align-items:center}
.th-nav a{font:500 14px/1 Inter,system-ui,sans-serif;color:var(--th-ink);text-decoration:none;padding:21px 0 19px;border-bottom:2px solid transparent;white-space:nowrap}
.th-nav a:hover{border-color:var(--th-line)}
.th-nav a[aria-current]{border-color:var(--th-red)}
.th-nav a.th-cta{border:1px solid var(--th-ink);padding:8px 12px;border-radius:2px}
.th-nav a.th-cta:hover{background:var(--th-ink);color:var(--th-bg)}
.th-h a:focus-visible,.th-f a:focus-visible{outline:2px solid var(--th-red);outline-offset:3px}
.th-s{display:none}
@media (max-width:720px){.th-brand span{display:none}.th-nav{gap:14px}.th-l{display:none}.th-s{display:inline}}
@media (max-width:430px){.th-nav a.th-cta{display:none}}
@media (max-width:380px){.th-in{gap:12px}.th-nav{gap:10px}.th-nav a{font-size:13px}.th-nav a.th-cta{padding:7px 8px}.th-brand b{font-size:16px}}
.th-f{background:var(--th-bg);border-top:1px solid var(--th-line);color:var(--th-mut);font-size:13px;line-height:1.6}
.th-f .th-in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 24px;padding-top:22px;padding-bottom:max(26px,env(safe-area-inset-bottom,0px))}
.th-f a{color:var(--th-ink)}
@media (max-width:640px){.th-f .th-in{grid-template-columns:1fr}}
"""

def header(active):
    items = [("/blog/", "Writing", "Writing"), ("/productivity/", "AI tracker", "AI"), ("/japan/", "Japan", "Japan"),
             ("https://practicedojo.net/", "Practice Dojo ↗", "Dojo ↗")]
    nav = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}><span class="th-l">{l}</span><span class="th-s">{s}</span></a>' for h, l, s in items)
    nav += '<a class="th-cta" href="/#contact">Contact</a>'
    return (f'<style>{CHROME_CSS}</style><header class="th-h"><div class="th-in">'
            '<a class="th-brand" href="/" aria-label="Tyler Horn, home"><i></i><b>Tyler Horn</b><span>The Imbalance</span></a>'
            f'<nav class="th-nav" aria-label="Site">{nav}</nav></div></header>')

def footer():
    return ('<footer class="th-f"><div class="th-in">'
            '<div>© 2026 Tyler Horn · The Imbalance · Written and built with Claude</div>'
            f'<div><a href="mailto:{EMAIL}">{EMAIL}</a></div></div></footer>')

def after_body(doc, snippet):
    m = re.search(r"<body[^>]*>", doc)
    return doc[:m.end()] + snippet + doc[m.end():] if m else snippet + doc

def before_body_end(doc, snippet):
    i = doc.rfind("</body>")
    return doc[:i] + snippet + doc[i:] if i >= 0 else doc + snippet

BASE_CSS = """
:root{color-scheme:light dark;--bg:#fff;--ink:#111418;--mut:#5d636a;--line:#e2e0dc;--soft:#f6f4f1;--red:#d7140c;--panel:#111418}
@media (prefers-color-scheme:dark){:root{--bg:#0f1113;--ink:#eceef0;--mut:#a2a9b0;--line:#262a2e;--soft:#16191c;--red:#ff5a4f;--panel:#181b1e}}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:72px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Inter,system-ui,-apple-system,sans-serif;overflow-x:clip;-webkit-font-smoothing:antialiased}
.wrap{max-width:1120px;margin:0 auto;padding:0 max(18px,env(safe-area-inset-left,0px))}
h1,h2,h3{font-family:"Source Serif 4",Georgia,serif;font-weight:700;letter-spacing:-.015em;text-wrap:balance;margin:0}
a{color:inherit}
.k{font:600 12px/1.2 Inter,system-ui,sans-serif;letter-spacing:.02em;color:var(--red)}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:46px;padding:0 18px;font:600 15px/1 Inter,system-ui,sans-serif;text-decoration:none;border:1.5px solid var(--ink);border-radius:2px}
.btn.p{background:var(--red);border-color:var(--red);color:#fff}
.btn.p:hover{filter:brightness(.92)}
.btn:not(.p):hover{background:var(--ink);color:var(--bg)}
a:focus-visible{outline:2px solid var(--red);outline-offset:3px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

def page(title, desc, path, body, active, extra_head="", og_type="website"):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="author" content="Tyler Horn, with Claude"><meta property="og:site_name" content="The Imbalance">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/assets/tyler.jpg"><meta name="twitter:card" content="summary">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' fill='%23d7140c'/%3E%3C/svg%3E">
{FONTS}{extra_head}
<style>{BASE_CSS}</style></head><body>
{header(active)}
{body}
{footer()}
</body></html>"""

os.makedirs(OUT, exist_ok=True)
for d in ("china", "productivity", "pears", "blog", "japan", "china-spillover"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "assets"), os.path.join(OUT, "assets"), dirs_exist_ok=True)

# ---------- essay: China (its own design, inside the site header and footer) ----------
essay = open(os.path.join(ROOT, "site", "imbalance", "china", "index.html"), encoding="utf-8").read()
essay = essay.replace('content="https://theimbalance.net/"', 'content="https://theimbalance.net/china/"')
essay = before_body_end(after_body(essay, header("/blog/")), footer())
open(os.path.join(OUT, "china", "index.html"), "w", encoding="utf-8").write(essay)

# ---------- tracker ----------
tpage = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
tpage = tpage.replace("<title>Econ Productivity Uplift</title>", "").replace("<b>Econ Productivity Uplift</b>", "<b>AI and productivity</b>")
red = '<style>:root{--accent:light-dark(#c8100a,#ff6b5e)}</style>'
credit = ('<p style="max-width:1040px;margin:0 auto;padding:0 16px 36px;font:400 .84rem/1.5 Inter,system-ui,sans-serif;color:#6b7178">'
          'Built by Tyler Horn with Claude. Claude drafts the weekly summary; every number is computed from official data by fixed rules.</p>')
tracker = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           '<title>Is AI lifting U.S. productivity? · Tyler Horn</title>'
           '<meta name="description" content="A tracker that tests the latest U.S. data every week for signs that AI is lifting productivity. By Tyler Horn, with Claude.">'
           '<meta property="og:site_name" content="The Imbalance"><meta property="og:title" content="Is AI lifting U.S. productivity?">'
           f'<meta property="og:url" content="{SITE}/productivity/"><meta property="og:image" content="{SITE}/assets/tyler.jpg">'
           f'</head><body>{header("/productivity/")}{tpage}{red}{credit}{footer()}</body></html>')
open(os.path.join(OUT, "productivity", "index.html"), "w", encoding="utf-8").write(tracker)

# ---------- essay: Pears ----------
raw = open(os.path.join(ROOT, "site", "imbalance", "pears", "pears.txt"), encoding="utf-8").read().strip().split("\n")
parts = []
for x in (l.strip() for l in raw):
    if not x: continue
    e = html.escape(x, quote=False)
    if x.startswith("Preface:"): parts.append(f'<p class="pre">{e}</p>')
    elif x.startswith("“") and len(x) > 120: parts.append(f"<blockquote>{e}</blockquote>")
    elif x.startswith("*"): parts.append(f'<p class="fn">{e}</p>')
    else: parts.append(f"<p>{e}</p>")
pears_body = """<style>
.art{max-width:700px;margin:0 auto;padding:clamp(36px,7vw,84px) max(18px,env(safe-area-inset-left,0px)) 72px}
.art h1{font-size:clamp(2.8rem,9vw,4.4rem);line-height:1;margin:12px 0 18px}
.meta{font:500 14px/1.5 Inter,system-ui,sans-serif;color:var(--mut);padding:14px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin-bottom:34px}
.meta a{color:var(--red)}
.body{font:19px/1.68 "Source Serif 4",Georgia,serif}
.body p{margin:0 0 1.05em}
.body .pre{font-style:italic;color:var(--mut);border-left:3px solid var(--red);padding-left:16px}
.body blockquote{margin:1.5em 0;padding-left:20px;border-left:3px solid var(--line);font-style:italic}
.body .fn{font-size:.82em;color:var(--mut);border-top:1px solid var(--line);padding-top:12px;margin-top:2em}
.next{margin-top:40px;padding:22px;background:var(--soft);font:500 15px/1.5 Inter,system-ui,sans-serif}
.next a{color:var(--red);font-weight:600}
</style>""" + f"""<main class="art">
<span class="k">Essay · AI and philosophy</span>
<h1>Pears</h1>
<p class="meta">By Tyler Horn, written with Claude · April 29, 2026 · First published on <a href="https://stolenpears.substack.com/p/stolen-pears">Stolen Pears</a></p>
<div class="body">{"".join(parts)}</div>
<p class="next">More philosophy essays go out on <a href="https://stolenpears.substack.com/">Stolen Pears</a>. Everything else is on the <a href="/blog/">Writing</a> page.</p>
</main>"""
open(os.path.join(OUT, "pears", "index.html"), "w", encoding="utf-8").write(
    page("Pears · Tyler Horn", "Even granting solutions to standard alignment problems, there is another residual failure mode: pear theft.",
         "/pears/", pears_body, "/blog/", '<link rel="canonical" href="https://stolenpears.substack.com/p/stolen-pears">', "article"))

# ---------- post: China spillover ----------
sp_body = """<style>
.art{max-width:700px;margin:0 auto;padding:clamp(36px,7vw,84px) max(18px,env(safe-area-inset-left,0px)) 72px}
.art h1{font-size:clamp(2.4rem,7vw,3.6rem);line-height:1.04;margin:12px 0 18px}
.meta{font:500 14px/1.5 Inter,system-ui,sans-serif;color:var(--mut);padding:14px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin-bottom:34px}
.body{font:19px/1.68 "Source Serif 4",Georgia,serif}
.body p,.body ul{margin:0 0 1.05em}
.body ul{padding-left:1.2em}
.body li{margin-bottom:.4em}
.body h2{font-size:clamp(1.5rem,4vw,1.9rem);line-height:1.15;margin:1.7em 0 .6em}
.body .eq{font:600 17px/1.5 Inter,system-ui,sans-serif;background:var(--soft);border-left:3px solid var(--red);padding:12px 16px;margin:1.2em 0}
.body figure{margin:1.6em 0}
.body figure img{width:100%;height:auto;display:block;border:1px solid var(--line);background:#fff}
.body figcaption{font:400 13px/1.5 Inter,system-ui,sans-serif;color:var(--mut);margin-top:8px}
.made{margin-top:40px;padding-top:18px;border-top:1px solid var(--line);font:400 15px/1.55 Inter,system-ui,sans-serif;color:var(--mut)}
</style>""" + f"""<main class="art">
<span class="k">Post · Trade</span>
<h1>When a Richer China Makes Everyone Else Poorer</h1>
<p class="meta">Argued by <b>Tyler Horn</b> · Written by Claude · December 7, 2026</p>
<div class="body">{open(os.path.join(ROOT, "site", "imbalance", "spillover", "body.html"), encoding="utf-8").read()}</div>
<p class="made"><b>How this was made:</b> Tyler Horn chose the argument, set the framing and edited it. Claude did the research and wrote the words.</p>
</main>"""
open(os.path.join(OUT, "china-spillover", "index.html"), "w", encoding="utf-8").write(
    page("When a Richer China Makes Everyone Else Poorer · Tyler Horn",
         "Goldman Sachs says China's growth now drags on the rest of the world. Here's the basic math behind it.",
         "/china-spillover/", sp_body, "/blog/", "", "article"))

# ---------- writing list (front page and /blog/) ----------
def post_rows():
    return "".join(f'<a class="post" href="{h}"><span class="k">{esc(k)}</span><h3>{esc(t)}</h3><p>{esc(d)}</p><span class="by">Tyler Horn with Claude</span></a>'
                   for h, k, t, d in POSTS)

POST_CSS = """<style>
.posts{border-top:2px solid var(--ink)}
.post{display:grid;gap:6px;padding:22px 0;border-bottom:1px solid var(--line);text-decoration:none;color:inherit}
.post h3{font-size:clamp(1.45rem,3.2vw,1.85rem);line-height:1.12}
.post p{margin:0;color:var(--mut);max-width:62ch}
.post .by{font:500 13px/1.4 Inter,system-ui,sans-serif;color:var(--mut)}
.post:hover h3{color:var(--red)}
</style>"""

blog_body = POST_CSS + f"""<style>.bl{{padding-top:clamp(36px,7vw,84px);padding-bottom:72px}}.bl h1{{font-size:clamp(2.6rem,7vw,3.8rem);line-height:1;margin:12px 0 10px}}
.bl .lede{{color:var(--mut);max-width:60ch;margin:0 0 30px}}.bl .note{{margin-top:26px;color:var(--mut);font-size:15px}}.bl .note a{{color:var(--red)}}</style>
<main class="wrap bl"><span class="k">Writing</span><h1>Essays</h1>
<p class="lede">Arguments I care about, made at full strength. I bring the argument and edit; Claude researches and drafts.</p>
<div class="posts">{post_rows()}</div>
<p class="note">Philosophy essays also go out on <a href="https://stolenpears.substack.com/">Stolen Pears</a>.</p></main>"""
open(os.path.join(OUT, "blog", "index.html"), "w", encoding="utf-8").write(
    page("Writing · Tyler Horn", "Essays by Tyler Horn, written with Claude, on trade, productivity, philosophy, economics and AI.", "/blog/", blog_body, "/blog/"))

# ---------- Japan vitals ----------
sys.path.insert(0, os.path.join(ROOT, "tools"))
import japan
JP = os.environ.get("JP_DATA", os.path.join(ROOT, "jp", "data"))
jp_body, jp_asof = japan.render(JP)
open(os.path.join(OUT, "japan", "index.html"), "w", encoding="utf-8").write(
    page("Japan's economic vitals · Tyler Horn", "Japan's economy on one page: growth, jobs, wages, prices, the Bank of Japan and markets, refreshed weekly from official sources. Inspired by Jason's Econvitals.",
         "/japan/", jp_body, "/japan/"))

# ---------- front page ----------
facts = json.load(open(os.path.join(ROOT, "data", "facts.json")))
ed = json.load(open(os.path.join(ROOT, "data", "editorial.json")))["copy"]
def tier(c, right):
    if not right or c is None or c > 20: return ("none", "No signal")
    return ("clear", "Clear signal") if c <= 5 else ("sugg", "Suggestive")
def pos(c, right):
    if not right or c is None: return 3
    if c > 20: return 2 + (100 - min(c, 100)) / 80 * 48
    if c > 5: return 50 + (20 - c) / 15 * 30
    return 80 + (5 - c) / 5 * 18
nfb, sf, se = facts["nfb"], facts["sf"], facts["sectors"]
meters = [("Pace since 2023", f'{nfb["now"]:.1f}% a year vs {nfb["trend"]:.1f}% in 2004–19', nfb["chance"], nfb["now"] > nfb["trend"]),
          ("Working smarter", f'underlying efficiency {sf["since2023"]:.1f}% a year vs {sf["trend"]:.1f}%', sf["chance"], sf["since2023"] > sf["trend"]),
          ("AI users pulling ahead", f'office-heavy vs hands-on industries, {se["gap"]:+.1f} pts', se["chance"], se["gap"] > 0)]
meter_html = ""
for n, sub, c, r in meters:
    k, t = tier(c, r)
    meter_html += (f'<div class="m"><div class="mt"><b>{esc(n)}</b><span class="t-{k}">{t}</span></div><span class="ms">{esc(sub)} · chance {c}%</span>'
                   f'<div class="sc" aria-hidden="true"><i class="z1"></i><i class="z2"></i><i class="z3"></i><em style="left:{pos(c, r):.1f}%" class="d-{k}"></em></div></div>')

home_body = POST_CSS + f"""<style>
.hero{{padding:clamp(40px,8vw,96px) 0 clamp(44px,7vw,84px)}}
.hero .g{{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,.8fr);gap:clamp(28px,6vw,80px);align-items:center}}
.hero h1{{font-size:clamp(3.2rem,9vw,6rem);line-height:.95;margin:14px 0 22px}}
.hero .lede{{font:400 clamp(1.15rem,2.4vw,1.45rem)/1.45 "Source Serif 4",Georgia,serif;margin:0 0 14px;max-width:32ch}}
.hero .facts{{color:var(--mut);font-size:15px;margin:0 0 28px}}
.hero .facts a{{color:var(--ink)}}
.hero .cta{{display:flex;flex-wrap:wrap;gap:12px}}
.ph{{position:relative;justify-self:end;width:100%;max-width:340px;isolation:isolate}}
.ph img{{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:cover}}
.ph::after{{content:"";position:absolute;inset:14px -14px -14px 14px;border:1.5px solid var(--red);z-index:-1}}
@media (max-width:760px){{.hero .g{{grid-template-columns:1fr}}.ph{{order:-1;justify-self:start;max-width:132px}}.ph::after{{inset:8px -8px -8px 8px}}}}
.live{{background:var(--panel);color:#eef0f2}}
.live .g{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:clamp(28px,5vw,72px);padding-top:clamp(40px,6vw,72px);padding-bottom:clamp(40px,6vw,72px)}}
.live .k{{color:#ff6a5f}}
.live h2{{font-size:clamp(1.6rem,3.4vw,2.2rem);line-height:1.1;margin:12px 0 14px;color:#fff}}
.live .v{{font:700 clamp(3rem,8vw,4.6rem)/1 "Source Serif 4",Georgia,serif;margin:0 0 14px;color:#fff}}
.live .hl{{color:#c3c8ce;margin:0 0 24px;max-width:46ch}}
.live .btn{{border-color:#eef0f2;color:#eef0f2}}.live .btn:hover{{background:#eef0f2;color:#111418}}
.m{{padding:16px 0;border-top:1px solid #2c3237}}.m:last-child{{border-bottom:1px solid #2c3237}}
.mt{{display:flex;justify-content:space-between;gap:12px;align-items:baseline}}.mt b{{font-weight:600}}
.ms{{display:block;font-size:13px;color:#9aa1a8;margin:2px 0 10px}}
.t-sugg,.t-clear,.t-none{{font-weight:600;font-size:14px;white-space:nowrap}}.t-sugg{{color:#f2b04a}}.t-clear{{color:#5fd27a}}.t-none{{color:#8a9198}}
.sc{{position:relative;height:16px}}.sc i{{position:absolute;top:5px;height:6px}}
.sc .z1{{left:0;width:50%;background:#2c3237}}.sc .z2{{left:50%;width:30%;background:#5a4422}}.sc .z3{{left:80%;width:20%;background:#24492f}}
.sc em{{position:absolute;top:0;width:16px;height:16px;margin-left:-8px;border-radius:50%;border:3px solid var(--panel)}}
.d-sugg{{background:#f2b04a}}.d-clear{{background:#5fd27a}}.d-none{{background:#8a9198}}
@media (max-width:820px){{.live .g{{grid-template-columns:1fr}}}}
.sec{{padding:clamp(44px,7vw,88px) 0}}
.sh{{display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin-bottom:18px}}
.sh h2{{font-size:clamp(1.8rem,4vw,2.5rem)}}
.sh a{{font:600 14px/1 Inter,system-ui,sans-serif;color:var(--red);text-decoration:none;white-space:nowrap}}
.proj{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}
.pc{{display:grid;gap:8px;align-content:start;padding:24px;border:1px solid var(--line);text-decoration:none;color:inherit;transition:border-color .15s}}
.pc:hover{{border-color:var(--ink)}}
.pc h3{{font-size:1.5rem}}.pc p{{margin:0;color:var(--mut)}}.pc .go{{font:600 14px/1 Inter,system-ui,sans-serif;color:var(--red);margin-top:6px}}

.contact{{background:#d7140c;color:#fff}}
.contact .wrap{{padding-top:clamp(44px,7vw,84px);padding-bottom:clamp(44px,7vw,84px)}}
.contact .k{{color:#fff;opacity:.85}}
.contact h2{{font-size:clamp(2rem,5vw,3.2rem);line-height:1.05;margin:12px 0 10px;color:#fff;max-width:18ch}}
.contact p{{margin:0 0 22px;max-width:52ch}}
.contact .mail{{font:700 clamp(1.3rem,4.4vw,2.2rem)/1.2 "Source Serif 4",Georgia,serif;color:#fff;text-decoration:none;border-bottom:2px solid rgba(255,255,255,.6);overflow-wrap:anywhere}}
.contact .mail:hover{{border-color:#fff}}
.contact a:focus-visible{{outline-color:#fff}}
</style>
<main>
<section class="hero"><div class="wrap g">
  <div>
    <span class="k">Economics · Tokyo</span>
    <h1>Tyler Horn</h1>
    <p class="lede">Economics teacher in Tokyo, writing with Claude on trade, productivity, philosophy, economics and AI.</p>
    <p class="facts">Almost 20 years teaching economics · Built <a href="https://practicedojo.net/">Practice Dojo</a></p>
    <div class="cta"><a class="btn p" href="mailto:{EMAIL}">Email me</a><a class="btn" href="/blog/">Read the writing</a></div>
  </div>
  <div class="ph"><img src="/assets/tyler.jpg" alt="Tyler Horn" width="640" height="640"></div>
</div></section>

<section class="live" aria-labelledby="live-h"><div class="wrap g">
  <div>
    <span class="k">Live tracker · updated every Saturday</span>
    <h2 id="live-h">Is AI lifting U.S. productivity?</h2>
    <p class="v">{esc(facts["verdict"])}.</p>
    <p class="hl">{esc(ed.get("headline", ""))}</p>
    <a class="btn" href="/productivity/">See the evidence →</a>
  </div>
  <div aria-label="The three tests">{meter_html}</div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sh"><h2>Writing</h2><a href="/blog/">All writing →</a></div>
  <div class="posts">{post_rows()}</div>
</div></section>

<section class="sec" style="padding-top:0"><div class="wrap">
  <div class="sh"><h2>Projects</h2></div>
  <div class="proj">
    <a class="pc" href="https://practicedojo.net/"><span class="k">Website</span><h3>Practice Dojo</h3><p>AP exam practice I built and run.</p><span class="go">practicedojo.net ↗</span></a>
    <a class="pc" href="/productivity/"><span class="k">Data · US</span><h3>AI productivity tracker</h3><p>Every Saturday it pulls the latest U.S. data and tests whether AI is showing up in productivity.</p><span class="go">Open the tracker →</span></a>
    <a class="pc" href="/japan/"><span class="k">Data · Japan</span><h3>Japan's economic vitals</h3><p>Growth, jobs, wages, prices, the BOJ and markets on one page, refreshed weekly. A Japan take on Jason's Econvitals.</p><span class="go">See Japan →</span></a>
  </div>
</div></section>

<section class="contact" id="contact" aria-labelledby="c-h"><div class="wrap">
  <span class="k">Contact</span>
  <h2 id="c-h">Open to professional opportunities.</h2>
  <p>Teaching, writing, speaking or research: I'd like to hear from you.</p>
  <a class="mail" href="mailto:{EMAIL}">{EMAIL}</a>
</div></section>
</main>"""
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
    page("Tyler Horn · The Imbalance", "Tyler Horn, economics teacher in Tokyo, writing with Claude on trade, productivity, philosophy, economics and AI.", "/", home_body, "/"))
print("assembled", OUT, sorted(os.listdir(OUT)))
