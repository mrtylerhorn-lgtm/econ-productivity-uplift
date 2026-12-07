"""Assemble theimbalance.net into a folder (default: dist/).

  /                 front page: who Tyler is, the live tracker, essays, projects, contact
  /blog/            essays index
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
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1'
         '&family=Inter+Tight:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap">')

POSTS = [  # newest first: (url, kicker, title, dek, date shown, short date)
    ("/china-spillover/", "Post · Trade", "When a Richer China Makes Everyone Else Poorer",
     "Goldman Sachs says China's growth now drags on the rest of the world. That isn't crank economics. It's basic math that fits on an index card.",
     "December 7, 2026", "2026-12"),
    ("/china/", "Essay · Trade", "China's surplus starts at home",
     "China doesn't run a surplus because it is winning at trade. It runs one because its own people can't afford what they make.",
     "November 2026", "2026-11"),
    ("/pears/", "Essay · AI and philosophy", "Pears",
     "Even if we solve alignment, Augustine's pear theft points to another way it fails: a mind that knows the good and chooses against it.",
     "April 29, 2026", "2026-04"),
]
BYLINE = "Argued by Tyler Horn · Written by Claude"

# The seal: 不均衡, "imbalance", stamped like a hanko. The ornament: a scale tipped to one side.
SEAL = '<span class="seal" aria-hidden="true"><span>不</span><span>均</span><span>衡</span></span>'
ORN = '<div class="orn" aria-hidden="true"></div>'

# ---------- shared chrome: header and footer, scoped with th- classes so it can sit on any page ----------
CHROME_CSS = """
/* DESIGN A  quiet authority: white paper, near-black ink, one cobalt accent
   TYPE  Instrument Serif for display, Newsreader for reading, Inter Tight for labels, navigation and numbers
   GRID  12 columns on wide screens, one column on phones; hairline rules instead of boxes */
.th-h,.th-f{--th-bg:#ffffff;--th-ink:#111111;--th-mut:#595954;--th-line:#dadad6;--th-acc:#2340d8;font-family:"Inter Tight",system-ui,sans-serif}
@media (prefers-color-scheme:dark){.th-h,.th-f{--th-bg:#0e0e0d;--th-ink:#ededea;--th-mut:#a3a39c;--th-line:#2e2e2b;--th-acc:#8ea2ff}}
.th-h,.th-f{margin:0;padding:0;max-width:none;width:auto;background:transparent;color:var(--th-ink)}
.th-h::before,.th-h::after,.th-f::before,.th-f::after{content:none;display:none}
.th-h{border-bottom:1px solid var(--th-ink)}
.th-in{max-width:1280px;margin:0 auto;padding:0 max(20px,env(safe-area-inset-left,0px));display:flex;align-items:center;flex-wrap:wrap;gap:8px 28px;min-height:68px}
.th-h .th-in{padding-top:14px;padding-bottom:14px}
.th-brand{display:flex;align-items:baseline;gap:10px;color:var(--th-ink);text-decoration:none;margin-right:auto}
.th-brand b{font:400 28px/1 "Instrument Serif",Georgia,serif;letter-spacing:-.01em;white-space:nowrap}
.th-brand em{font:500 12px/1 "Inter Tight",system-ui,sans-serif;font-style:normal;letter-spacing:.08em;text-transform:uppercase;color:var(--th-mut);white-space:nowrap}
.th-nav{display:flex;gap:4px 26px;align-items:center;flex-wrap:wrap}
.th-nav a{flex:none;font:500 14px/1.4 "Inter Tight",system-ui,sans-serif;color:var(--th-ink);text-decoration:none;white-space:nowrap;padding:6px 0;border-bottom:2px solid transparent}
.th-nav a:hover{color:var(--th-acc)}
.th-nav a[aria-current]{color:var(--th-acc);border-color:var(--th-acc)}
.th-h a:focus-visible,.th-f a:focus-visible{outline:2px solid var(--th-acc);outline-offset:3px}
@media (max-width:760px){.th-h .th-in{padding-bottom:0}.th-nav{width:100%;flex-wrap:nowrap;overflow-x:auto;gap:22px;margin:0 calc(-1*max(20px,env(safe-area-inset-left,0px)));padding:0 max(20px,env(safe-area-inset-left,0px));scrollbar-width:none;width:auto;align-self:stretch;box-shadow:inset 0 1px var(--th-line)}
  .th-nav::-webkit-scrollbar{display:none}.th-nav a{padding:12px 0 10px;font-size:14.5px}.th-brand b{font-size:26px}}
.th-f{border-top:1px solid var(--th-ink);color:var(--th-mut);font-size:13px;line-height:1.6}
.th-f .th-in{justify-content:space-between;padding-top:22px;padding-bottom:max(28px,env(safe-area-inset-bottom,0px))}
.th-f p{margin:0}
.th-f a{color:var(--th-ink);text-decoration:none}.th-f a:hover{color:var(--th-acc)}
"""

def header(active):
    items = [("/blog/", "Essays"), ("/productivity/", "AI productivity"), ("/g20/", "Big Economies"), ("/cycle-clock/", "Open Cycle Clock"),
             ("https://practicedojo.net/", "Practice Dojo ↗"), ("/#contact", "Contact")]
    if active == "/japan/": active = "/g20/"   # Japan's deeper page lives under The Big Economies
    nav = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{l}</a>' for h, l in items)
    return (f'<style>{CHROME_CSS}</style><header class="th-h"><div class="th-in">'
            f'<a class="th-brand" href="/" aria-label="The Imbalance, Tyler Horn, home"><b>The Imbalance</b><em>Tyler Horn</em></a>'
            f'<nav class="th-nav" aria-label="Site">{nav}</nav></div></header>')

def footer():
    return (f'<footer class="th-f"><div class="th-in">'
            '<p>© 2026 Tyler Horn · The Imbalance · Written and built with Claude</p>'
            f'<p><a href="mailto:{EMAIL}">{EMAIL}</a> · Tokyo</p></div></footer><style>{A_CSS}</style>')

def after_body(doc, snippet):
    m = re.search(r"<body[^>]*>", doc)
    return doc[:m.end()] + snippet + doc[m.end():] if m else snippet + doc

def before_body_end(doc, snippet):
    i = doc.rfind("</body>")
    return doc[:i] + snippet + doc[i:] if i >= 0 else doc + snippet

BASE_CSS = """
:root{color-scheme:light dark;--bg:#ffffff;--ink:#111111;--mut:#595954;--line:#dadad6;--soft:#f5f5f2;--red:#2340d8;--panel:#111111;
  --serif:"Newsreader",Georgia,serif;--display:"Instrument Serif",Georgia,serif;--sans:"Inter Tight",system-ui,sans-serif;--mono:"Inter Tight",system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#0e0e0d;--ink:#ededea;--mut:#a3a39c;--line:#2e2e2b;--soft:#181816;--red:#8ea2ff;--panel:#000000}}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:19px/1.6 var(--serif);overflow-x:clip;-webkit-font-smoothing:antialiased}
.wrap{max-width:1280px;margin:0 auto;padding:0 max(20px,env(safe-area-inset-left,0px))}
h1,h2,h3{font-family:var(--display);font-weight:400;text-wrap:balance;margin:0;letter-spacing:-.01em}
a{color:inherit;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:color-mix(in srgb,currentColor 35%,transparent)}
a:hover{color:var(--red);text-decoration-color:var(--red)}
.k{font:500 12.5px/1.3 var(--sans);text-transform:uppercase;letter-spacing:.08em;color:var(--mut)}
.sc{font-family:var(--sans);font-size:.78em;text-transform:uppercase;letter-spacing:.06em}
.mono{font-family:var(--sans);font-variant-numeric:lining-nums tabular-nums}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:46px;padding:0 20px;font:500 15px/1 var(--sans);text-decoration:none;border:1px solid var(--ink);color:var(--ink);border-radius:0}
.btn.p{background:var(--red);border-color:var(--red);color:#fff}
.btn:hover{background:var(--ink);color:var(--bg)}.btn.p:hover{background:var(--ink);border-color:var(--ink);color:var(--bg)}
a:focus-visible{outline:2px solid var(--red);outline-offset:3px}
.orn{height:1px;background:var(--line);margin:clamp(40px,6vw,64px) 0}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

# Loaded last on every page (from footer()): restyles the data pages, tracker, essays and cycle clock into design A
# without touching their words or numbers.
A_CSS = r"""
:root{--bg:#ffffff;--ink:#111111;--mut:#595954;--mute:#595954;--line:#dadad6;--rule:#dadad6;--soft:#f5f5f2;--red:#2340d8;--accent:#2340d8;--panel:#111111;
  --g1:#333333;--g2:#9a9a94;--g3:#d4d4cf;--serif:"Newsreader",Georgia,serif;--display:"Instrument Serif",Georgia,serif;--sans:"Inter Tight",system-ui,sans-serif;--mono:"Inter Tight",system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#0e0e0d;--ink:#ededea;--mut:#a3a39c;--mute:#a3a39c;--line:#2e2e2b;--rule:#2e2e2b;--soft:#181816;--red:#8ea2ff;--accent:#8ea2ff;--panel:#000000;--g1:#d0d0cb;--g2:#7a7a74;--g3:#3a3a36}}
body{font-family:var(--serif);font-variant-numeric:lining-nums}
/* labels: small caps become small sans capitals */
.k,.abs::before,.plist .kk,.idx h2,.t,.jnav a,.jt .l,.vt th,.vt tr.sh td,.gp a.all,.gt th,.score3 .sv,.pipe .cap,.sec-h,.tag,.claim .who,.grp,.row .pl,.meta .sc{
  font-family:var(--sans)!important;font-variant-caps:normal!important;text-transform:uppercase;letter-spacing:.07em;font-size:12px!important;font-weight:600}
.vt tr.sh td{color:var(--ink)}
/* headings and big numbers: the display serif */
.jh h1,.ans h1,.bl h1,.art h1{font-family:var(--display);font-weight:400;font-variant-caps:normal;letter-spacing:-.02em;line-height:.95;font-size:clamp(3rem,11vw,7rem)}
.js>h2,.body h2,.rsn h2,.cases h3,.ledger h2,.contact h2{font-family:var(--display);font-weight:400;font-variant-caps:normal;letter-spacing:-.01em}
.js>h2{font-size:clamp(1.9rem,4vw,2.6rem);line-height:1.05;border-bottom:1px solid var(--ink);padding-bottom:10px;margin-bottom:22px}
.q h3{font:400 clamp(1.5rem,3vw,1.9rem)/1.1 var(--display)}
.jt .n,.ans .v,.rsn .n,.ledger .v{font-family:var(--display)!important;font-weight:400!important;font-style:normal!important}
.jt .n{font-size:clamp(2rem,5vw,2.8rem);line-height:1}
.ans .v{color:var(--ink)}
.jt .p,.jt .c,.vt .per,.jc text,.score3 .sc2,.st .r,.br .val{font-family:var(--sans);font-style:normal}
.q dd{font-family:var(--sans);font-weight:600}
.q p,.tn,.jh .lede,.c,.st .s,.ch .note,.br .l small{font-style:normal}
.short{background:none;border-left:2px solid var(--ink);padding:4px 0 4px 18px;font-size:clamp(1.15rem,2.6vw,1.35rem)}
.credit{background:none;border:0;border-top:1px solid var(--ink);padding:18px 0 0}
.vt,.gt{font-family:var(--sans);font-size:15px}
.vt td,.gt td{border-bottom:1px solid var(--line)}
.jgrid{border-color:var(--line)}
.q{border:0;border-top:2px solid var(--ink);padding:16px 0 0;background:none}
.abs{background:none;border:0;padding:0;font:400 clamp(1.25rem,2.8vw,1.6rem)/1.4 var(--serif);color:var(--mut);font-style:normal}
.abs::before{content:none}
.body .dc::first-letter{float:none;font:inherit;color:inherit;margin:0}
.body blockquote{border-left:0;padding:0;font:400 clamp(1.5rem,3.6vw,2.1rem)/1.15 var(--display);color:var(--ink)}
.body figcaption{font:400 14px/1.5 var(--sans);text-align:left;font-style:normal}
.seal,.orn svg{display:none}
"""

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect x='2.5' y='.5' width='11' height='15' rx='2' fill='%23c4361f'/%3E"
           "%3Crect x='4' y='2' width='8' height='12' rx='1' fill='none' stroke='%23fbfaf6' stroke-width='.9'/%3E%3Cpath d='M6 6h4M6 8.5h4M6 11h4' stroke='%23fbfaf6' stroke-width='.9'/%3E%3C/svg%3E")

def page(title, desc, path, body, active, extra_head="", og_type="website"):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="author" content="Tyler Horn, with Claude"><meta property="og:site_name" content="The Imbalance">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/assets/tyler.jpg"><meta name="twitter:card" content="summary">
<link rel="icon" href="{FAVICON}">
{FONTS}{extra_head}
<style>{BASE_CSS}</style></head><body>
{header(active)}
{body}
{footer()}
</body></html>"""

# ---------- essays and posts: one Gwern-style article layout ----------
ART_CSS = """<style>
.art{max-width:1280px;margin:0 auto;padding:clamp(40px,8vw,96px) max(20px,env(safe-area-inset-left,0px)) 72px}
.art header{max-width:1040px;margin:0 0 clamp(36px,6vw,64px);padding-bottom:clamp(28px,4vw,48px);border-bottom:1px solid var(--line)}
.art h1{margin:18px 0 22px}
.meta{font:400 14px/1.6 var(--sans);color:var(--mut);margin:18px 0 0}
.meta b{color:var(--ink);font-weight:600}
.art .abs{max-width:760px;margin:0}
.body{max-width:680px;margin:0 auto;font:20px/1.65 var(--serif);hyphens:auto;-webkit-hyphens:auto}
.body p,.body ul,.body ol{margin:0 0 1.1em}
.body ul,.body ol{padding-left:1.3em}.body li{margin-bottom:.4em}
.body h2{font-size:clamp(1.7rem,3.6vw,2.2rem);line-height:1.1;margin:1.8em 0 .6em}
.body .pre{color:var(--mut);font-size:.94em}
.body blockquote{margin:1.6em 0}
.body .fn{font:400 14px/1.6 var(--sans);color:var(--mut);border-top:1px solid var(--line);padding-top:12px;margin-top:2em}
.body .eq{font:500 16px/1.6 var(--sans);background:var(--soft);padding:12px 16px;margin:1.3em 0;overflow-x:auto}
.body figure{margin:2em 0}
.body figure img{width:100%;height:auto;display:block;border:0;background:#fff}
.body figcaption{color:var(--mut);margin-top:10px}
.body a[href^="http"]:not([href*="theimbalance.net"])::after{content:"↗";font-size:.62em;vertical-align:.5em;margin-left:1px;color:var(--mut);text-decoration:none;display:inline-block}
.made,.next{max-width:680px;margin:0 auto;font:400 15px/1.6 var(--sans);color:var(--mut)}
.made b{color:var(--ink);font-weight:600}
.next a{color:var(--ink)}
</style>"""

def reading_time(html_text):
    words = len(re.sub(r"<[^>]+>", " ", html_text).split())
    return f"{max(1, round(words / 230))} min read"

def article(kicker, title, dek, date, body_html, coda):
    return ART_CSS + f"""<main class="art"><article>
<header><span class="k">{esc(kicker)}</span><h1>{esc(title)}</h1>
<p class="abs">{esc(dek)}</p>
<p class="meta">Argued by <b>Tyler Horn</b> · Written by Claude · {esc(date)} · {reading_time(body_html)}</p></header>
<div class="body">{body_html}</div>
</article>{ORN}{coda}</main>"""

def first_dropcap(body_html, skip_class="pre"):
    m = re.search(r'<p(?![^>]*class="' + skip_class + r'")>', body_html)
    return body_html[:m.start()] + '<p class="dc">' + body_html[m.end():] if m else body_html

os.makedirs(OUT, exist_ok=True)
for d in ("china", "productivity", "pears", "blog", "japan", "china-spillover", "cycle-clock"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "assets"), os.path.join(OUT, "assets"), dirs_exist_ok=True)

# ---------- essay: China (its own design and glossary pop-ups, re-inked to match the site) ----------
CHINA_INK = """<style>
:root{--bg:light-dark(#ffffff,#0e0e0d);--ink:light-dark(#111111,#ededea);--mute:light-dark(#595954,#a3a39c);--rule:light-dark(#dadad6,#2e2e2b);--red:light-dark(#2340d8,#8ea2ff)}
body{font-family:"Newsreader",Georgia,serif;font-variant-numeric:lining-nums}
main>header .tab{display:none}
main>header h1{font-family:"Instrument Serif",Georgia,serif;font-weight:400;letter-spacing:-.02em;line-height:.95;font-size:clamp(3rem,11vw,7rem)}
main>header .dek{font-style:normal;color:var(--mute)}
main>header .byline{font-family:"Inter Tight",system-ui,sans-serif;font-size:14px}
h2{font-family:"Instrument Serif",Georgia,serif;font-weight:400;letter-spacing:-.01em}
</style>"""
essay = open(os.path.join(ROOT, "site", "imbalance", "china", "index.html"), encoding="utf-8").read()
essay = essay.replace('content="https://theimbalance.net/"', 'content="https://theimbalance.net/china/"')
essay = essay.replace("</head>", FONTS + CHINA_INK + "</head>", 1)
essay = before_body_end(after_body(essay, header("/blog/")), footer())
open(os.path.join(OUT, "china", "index.html"), "w", encoding="utf-8").write(essay)

# ---------- tracker ----------
tpage = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
tpage = tpage.replace("<title>Econ Productivity Uplift</title>", "").replace("<b>Econ Productivity Uplift</b>", "<b>AI and productivity</b>")
red = ''
credit = ('<p style="max-width:1040px;margin:0 auto;padding:0 16px 36px;font:400 14px/1.5 \'Inter Tight\',system-ui,sans-serif;color:#595954">'
          'Built by Tyler Horn with Claude. Claude drafts the weekly summary; every number is computed from official data by fixed rules.</p>')
tracker = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           '<title>Is AI lifting U.S. productivity? · Tyler Horn</title>'
           '<meta name="description" content="A tracker that tests the latest U.S. data every week for signs that AI is lifting productivity. By Tyler Horn, with Claude.">'
           '<meta property="og:site_name" content="The Imbalance"><meta property="og:title" content="Is AI lifting U.S. productivity?">'
           f'<meta property="og:url" content="{SITE}/productivity/"><meta property="og:image" content="{SITE}/assets/tyler.jpg">'
           f'<link rel="icon" href="{FAVICON}">{FONTS}'
           f'</head><body>{header("/productivity/")}{tpage}{footer()}</body></html>')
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
P = {u: (k, t, d, dt) for u, k, t, d, dt, _ in POSTS}
k, t, d, dt = P["/pears/"]
pears_body = article(k, t, d, dt,
                     first_dropcap("".join(parts)),
                     '<p class="next">First published on <a href="https://stolenpears.substack.com/p/stolen-pears">Stolen Pears</a>, where more philosophy essays go out. '
                     'Everything else is in the <a href="/blog/">essays</a>.</p>')
open(os.path.join(OUT, "pears", "index.html"), "w", encoding="utf-8").write(
    page("Pears · Tyler Horn", "Even granting solutions to standard alignment problems, there is another residual failure mode: pear theft.",
         "/pears/", pears_body, "/blog/", '<link rel="canonical" href="https://stolenpears.substack.com/p/stolen-pears">', "article"))

# ---------- post: China spillover ----------
k, t, d, dt = P["/china-spillover/"]
sp_html = open(os.path.join(ROOT, "site", "imbalance", "spillover", "body.html"), encoding="utf-8").read()
sp_body = article(k, t, d, dt, first_dropcap(sp_html),
                  '<p class="made"><b>How this was made:</b> Tyler Horn chose the argument, set the framing and edited it. Claude did the research and wrote the words.</p>')
open(os.path.join(OUT, "china-spillover", "index.html"), "w", encoding="utf-8").write(
    page("When a Richer China Makes Everyone Else Poorer · Tyler Horn",
         "Goldman Sachs says China's growth now drags on the rest of the world. Here's the basic math behind it.",
         "/china-spillover/", sp_body, "/blog/", "", "article"))

# ---------- essay index ----------
LIST_CSS = """<style>
.plist{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.plist li{display:grid;grid-template-columns:110px minmax(0,1.4fr) minmax(0,1fr);gap:8px 32px;padding:clamp(20px,3vw,30px) 0;border-bottom:1px solid var(--line);align-items:baseline}
.plist .dt{font:500 13px/1.4 var(--sans);color:var(--mut)}
.plist .pt{font:400 clamp(1.8rem,3.6vw,2.6rem)/1.05 var(--display);text-decoration:none;letter-spacing:-.01em}
.plist .pt:hover{color:var(--red)}
.plist .kk{display:block;margin-top:10px}
.plist p{margin:0;color:var(--ink);font-size:17px;line-height:1.5}
.plist .by{display:block;font:400 13px/1.4 var(--sans);color:var(--mut);margin-top:8px}
@media (max-width:860px){.plist li{grid-template-columns:1fr}}
</style>"""

def post_rows():
    return "".join(f'<li><span class="dt">{sd}</span><div><a class="pt" href="{h}">{esc(t)}</a><span class="kk">{esc(k)}</span></div>'
                   f'<div><p>{esc(d)}</p><span class="by">{BYLINE}</span></div></li>'
                   for h, k, t, d, _, sd in POSTS)

blog_body = LIST_CSS + f"""<style>.bl{{padding-top:clamp(40px,8vw,96px);padding-bottom:72px}}
.bl h1{{margin:16px 0 18px}}
.bl .lede{{color:var(--mut);max-width:44ch;margin:0 0 clamp(36px,5vw,56px);font-size:clamp(1.15rem,2.4vw,1.4rem)}}.bl .note{{color:var(--mut);margin:0;font:400 15px/1.6 var(--sans)}}</style>
<main class="wrap bl"><span class="k">The Imbalance · 不均衡</span><h1>Essays</h1>
<p class="lede">Arguments I care about, made at full strength. I bring the argument and edit; Claude researches and drafts.</p>
<ul class="plist">{post_rows()}</ul>{ORN}
<p class="note">Philosophy essays also go out on <a href="https://stolenpears.substack.com/">Stolen Pears</a>.</p></main>"""
open(os.path.join(OUT, "blog", "index.html"), "w", encoding="utf-8").write(
    page("Essays · Tyler Horn", "Essays by Tyler Horn, written with Claude, on things that interest him.", "/blog/", blog_body, "/blog/"))

# ---------- Japan vitals ----------
sys.path.insert(0, os.path.join(ROOT, "tools"))
import japan
JP = os.environ.get("JP_DATA", os.path.join(ROOT, "jp", "data"))
def keep_live(path):
    """If a page's source breaks, keep the copy that is live now so the rest of the site still updates."""
    import urllib.request
    html_live = urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": "theimbalance-deploy"}), timeout=30).read().decode("utf-8")
    assert "<html" in html_live.lower()
    open(os.path.join(OUT, path.strip("/"), "index.html"), "w", encoding="utf-8").write(html_live)
    print(f"::warning::{path} kept the live copy because its source failed")
try:
    jp_body, jp_asof = japan.render(JP)
    open(os.path.join(OUT, "japan", "index.html"), "w", encoding="utf-8").write(
        page("Japan in depth · The Big Economies · Tyler Horn", "Japan's economy on one page: growth, jobs, wages, prices, the Bank of Japan and markets, refreshed daily from official sources. Inspired by Jason's Econvitals.",
             "/japan/", jp_body, "/japan/"))
except Exception as e:
    print("Japan page failed:", repr(e)); keep_live("/japan/")

# ---------- G20 vitals (data/g20.json from tools/g20_fetch.py) ----------
import g20
try:
    G20 = json.load(open(os.path.join(ROOT, "data", "g20.json")))
    for path, title, desc, body in g20.render(G20, japan.chart, japan.spark):
        os.makedirs(os.path.join(OUT, path.strip("/")), exist_ok=True)
        open(os.path.join(OUT, path.strip("/"), "index.html"), "w", encoding="utf-8").write(page(title, desc, path, japan.JP_CSS + body, "/g20/"))
except Exception as e:
    print("G20 pages failed:", repr(e))
    try:
        keep_live("/g20/")
    except Exception as e2:
        print("::warning::G20 pages skipped:", e2)

# ---------- market cycle clock (built weekly by its own repo; the deploy clones it into occ/) ----------
OCC = os.environ.get("OCC_DIR", os.path.join(ROOT, "occ"))
occ_cell = None
try:
    frag = open(os.path.join(OCC, "output", "cycle_clock.html"), encoding="utf-8").read()
    cj = json.load(open(os.path.join(OCC, "output", "clock.json")))
    occ_cell = cj["zones"][cj["current"]["z"]]["name"]
    frag = re.sub(r"<title>.*?</title>", "", frag, flags=re.S)
    # keep its page-wide rules off the site header and footer
    frag = frag.replace("\nbody{", "\n.occ{").replace("\nheader{", "\n.occ header{").replace("\nheader p{", "\n.occ header p{").replace("\nfooter{", "\n.occ footer{")
    assert ".occ{" in frag and ".occ header{" in frag, "cycle clock template changed shape"
    open(os.path.join(OUT, "cycle-clock", "index.html"), "w", encoding="utf-8").write(
        page("Open Cycle Clock · Tyler Horn", "Where is the U.S. economy in its cycle, and what has that meant for stocks? An open-source rebuild of RenMac's Market Cycle Clock, updated weekly.",
             "/cycle-clock/", f'<main class="occ">{frag}</main>', "/cycle-clock/"))
except Exception as e:
    print("Cycle clock page failed:", repr(e))
    try: keep_live("/cycle-clock/")
    except Exception as e2:
        print("::warning::cycle clock skipped:", e2); shutil.rmtree(os.path.join(OUT, "cycle-clock"), ignore_errors=True)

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
tests_html = ""
for n, sub, c, r in meters:
    k, t = tier(c, r)
    tests_html += (f'<div class="tr"><span class="tn2">{esc(n)}</span><span class="tv t-{k}">{t}</span>'
                   f'<span class="te">{esc(sub)} · chance {c}%</span></div>')

essay_rows = "".join(f'<li><span class="dt">{sd}</span><a class="et" href="{h}">{esc(t)}</a><p>{esc(d)}</p></li>' for h, k, t, d, _, sd in POSTS)
verdict = esc(facts["verdict"])

home_body = f"""<style>
.home{{padding-bottom:clamp(48px,8vw,96px)}}
.a-sec{{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));column-gap:24px;row-gap:20px;padding:clamp(40px,6vw,64px) 0;border-bottom:1px solid var(--line)}}
.a-sec:last-child{{border-bottom:0}}
.a-lab{{grid-column:span 3;display:flex;flex-direction:column;gap:10px}}
.a-lab h2{{font:600 12.5px/1.3 var(--sans);text-transform:uppercase;letter-spacing:.08em}}
.a-lab a{{font:500 14px/1.4 var(--sans);color:var(--red);text-decoration:none}}
.a-body{{grid-column:span 9}}
.hero{{padding:clamp(48px,9vw,112px) 0 clamp(40px,6vw,72px)}}
.hero .hl{{grid-column:span 8}}
.hero h1{{font-size:clamp(4rem,14vw,9rem);line-height:.9;letter-spacing:-.03em;margin:18px 0 0}}
.hero .side{{grid-column:10 / span 3;align-self:end;display:flex;flex-direction:column;gap:16px}}
.hero .lede{{margin:0;font-size:clamp(1.2rem,2.4vw,1.35rem);line-height:1.5}}
.hero .facts{{margin:0;font:400 14px/1.5 var(--sans);color:var(--mut)}}
.hero .facts a{{color:var(--ink)}}
.hero .btn{{align-self:flex-start}}
.run{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px}}
.run a{{display:flex;flex-direction:column;gap:12px;padding-top:16px;border-top:2px solid var(--ink);text-decoration:none;color:var(--ink)}}
.run a:hover .rt{{color:var(--red)}}
.run .rf{{font:500 13px/1.3 var(--sans);color:var(--mut)}}
.run .rt{{font:400 clamp(2rem,3.6vw,2.6rem)/1.02 var(--display);letter-spacing:-.01em}}
.run .rd{{font:400 16px/1.5 var(--serif)}}
.run .rd a,.run .rd span{{display:inline;border:0;padding:0}}
.ess{{list-style:none;margin:0;padding:0}}
.ess li{{display:grid;grid-template-columns:90px minmax(0,1.3fr) minmax(0,1fr);gap:8px 28px;padding:clamp(20px,3vw,28px) 0;border-top:1px solid var(--line);align-items:baseline}}
.ess li:first-child{{border-top:1px solid var(--ink)}}
.ess .dt{{font:500 13px/1.4 var(--sans);color:var(--mut)}}
.ess .et{{font:400 clamp(1.7rem,3.4vw,2.5rem)/1.05 var(--display);text-decoration:none;letter-spacing:-.01em}}
.ess .et:hover{{color:var(--red)}}
.ess p{{margin:0;font-size:17px;line-height:1.5;color:var(--ink)}}
.live .a-lab h2{{font:400 clamp(2rem,3.4vw,2.5rem)/1.05 var(--display);text-transform:none;letter-spacing:-.01em;margin:4px 0}}
.live .v{{color:var(--red)}}
.live .hlx{{margin:0;font-size:17px;line-height:1.5}}
.tests{{border-top:1px solid var(--ink)}}
.tr{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.7fr) minmax(0,1.6fr);gap:6px 24px;padding:18px 0;border-bottom:1px solid var(--line);align-items:baseline;font-family:var(--sans)}}
.tr .tn2{{font-weight:600;font-size:16px}}
.tr .tv{{font-size:15px;color:var(--mut)}}.tr .t-clear,.tr .t-sugg{{color:var(--ink);font-weight:600}}
.tr .te{{font-size:14px;color:var(--mut);text-align:right;font-variant-numeric:tabular-nums}}
.wwm h2{{font-size:clamp(2rem,4vw,2.8rem);line-height:1.08;margin:0 0 14px}}
.wwm p{{margin:0 0 22px;max-width:46ch}}
.built{{grid-column:10 / span 3;display:flex;flex-direction:column;gap:14px;font:400 15px/1.45 var(--sans)}}
.built b{{font-weight:600;font-size:12.5px;text-transform:uppercase;letter-spacing:.08em}}
.built a{{color:var(--ink);text-decoration:none;font-weight:600}}.built a:hover{{color:var(--red)}}
.built span{{color:var(--mut)}}
.wwm{{grid-column:4 / span 6}}
@media (max-width:900px){{
  .a-lab,.a-body,.hero .hl,.hero .side,.wwm,.built{{grid-column:1 / -1}}
  .run{{grid-template-columns:1fr;gap:24px}}
  .ess li{{grid-template-columns:1fr;gap:6px}}
  .tr{{grid-template-columns:1fr auto}}.tr .te{{grid-column:1 / -1;text-align:left}}
}}
</style>
<main class="wrap home">
<section class="a-sec hero">
  <div class="hl"><span class="k">Economics · Tokyo · 不均衡</span><h1>Tyler Horn</h1></div>
  <div class="side">
    <p class="lede">Economics teacher in Tokyo, writing with Claude on things that interest me.</p>
    <p class="facts">Almost 20 years teaching economics · Built <a href="https://practicedojo.net/">Practice Dojo</a></p>
    <a class="btn p" href="#contact">Work with me</a>
  </div>
</section>

<section class="a-sec" aria-labelledby="run-h">
  <div class="a-lab"><h2 id="run-h">Running</h2></div>
  <div class="a-body run">
    <a href="/productivity/"><span class="rf">daily</span><span class="rt">Is AI lifting U.S. productivity?</span><span class="rd">Tests the latest U.S. data every day. Right now: {verdict.lower()}.</span></a>
    <a href="/g20/"><span class="rf">daily</span><span class="rt">The Big Economies</span><span class="rd">The ten largest economies and the EU, side by side and each on its own page, plus Japan in depth.</span></a>
    <a href="/cycle-clock/"><span class="rf">weekly</span><span class="rt">Open Cycle Clock</span><span class="rd">Where the U.S. sits in its cycle and what that has meant for stocks.{f" Now: {esc(occ_cell)}." if occ_cell else ""}</span></a>
  </div>
</section>

<section class="a-sec" aria-labelledby="es-h">
  <div class="a-lab"><h2 id="es-h">Essays</h2><a href="/blog/">all →</a></div>
  <ol class="a-body ess">{essay_rows}</ol>
</section>

<section class="a-sec live" aria-labelledby="live-h">
  <div class="a-lab">
    <span class="k">Live tracker · updated daily</span>
    <h2 id="live-h">Is AI lifting U.S. productivity? <span class="v">{verdict}.</span></h2>
    <p class="hlx">{esc(ed.get("headline", ""))}</p>
    <a href="/productivity/">See the evidence →</a>
  </div>
  <div class="a-body tests" aria-label="The three tests">{tests_html}</div>
</section>

<section class="a-sec" id="contact" aria-labelledby="c-h">
  <div class="a-lab"><h2>Work with me</h2></div>
  <div class="wwm">
    <h2 id="c-h">Open to professional opportunities.</h2>
    <p>Teaching, writing, speaking or research: I'd like to hear from you.</p>
    <a class="btn p" href="mailto:{EMAIL}">{EMAIL}</a>
  </div>
  <div class="built">
    <b>Built &amp; elsewhere</b>
    <a href="https://practicedojo.net/">Practice Dojo ↗</a><span>AP exam practice I built and run.</span>
    <a href="https://stolenpears.substack.com/">Stolen Pears ↗</a><span>Philosophy essays, on Substack.</span>
  </div>
</section>
</main>"""
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
    page("Tyler Horn · The Imbalance", "Tyler Horn, economics teacher in Tokyo, writing with Claude on things that interest him.", "/", home_body, "/"))
print("assembled", OUT, sorted(os.listdir(OUT)))
