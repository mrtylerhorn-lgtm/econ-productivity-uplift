"""Assemble theimbalance.net into a folder (default: dist/).

  /                 front page: who Tyler is, the live tracker, essays, projects, contact
  /blog/            essays index
  /china/           essay (site/imbalance/china/index.html), wrapped in the site header and footer
  /inconsideratio/  essay (site/imbalance/inconsideratio/body.html)
  /pears/           essay (site/imbalance/pears/pears.txt)
  /china-spillover/ post (site/imbalance/spillover/body.html)
  /japan-poor-country/ essay (site/imbalance/japan-poor/body.html)
  /games/           Hornsoft: the Hornsoft game catalog
  /productivity/    the tracker (site/index.html; run tools/build.py first), wrapped and restyled red

Usage: python3 tools/site.py [outdir]
"""
import json, os, re, sys, html, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "dist")
SITE = "https://theimbalance.net"
EMAIL = "tyler@theimbalance.net"
esc = lambda s: html.escape(str(s), quote=True)
# Links to Tyler's Substack, Stolen Pears. Set to False to hide every one of them.
SHOW_STOLEN_PEARS = True
STOLEN_PEARS = "https://stolenpears.substack.com/"

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;0,8..60,700;1,8..60,400;1,8..60,600'
         '&family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+JP:wght@700&text=%E4%B8%8D%E5%9D%87%E8%A1%A1&display=block">')

POSTS = [  # newest first: (url, kicker, title, dek, date shown, short date)
    ("/japan-poor-country/", "Essay · Japan", "Japan Is a Very Nice Poor Country",
     "Poland just passed Japan, and you can't live in yen.",
     "December 18, 2026", "2026-12"),
    ("/china-spillover/", "Post · Trade", "When a Richer China Makes Everyone Else Poorer",
     "Goldman Sachs says China's growth now drags on the rest of the world. The math behind it fits on an index card.",
     "December 7, 2026", "2026-12"),
    ("/china/", "Essay · Trade", "China's surplus starts at home",
     "China doesn't run a surplus because it is winning at trade. It runs one because its own people can't afford what they make.",
     "November 2026", "2026-11"),
    ("/inconsideratio/", "Essay · AI and philosophy", "Inconsideratio",
     "A child who knows the rule and draws on the wall anyway. Aquinas called it inconsideratio, and AI agents have it too.",
     "September 28, 2026", "2026-09"),
    ("/pears/", "Essay · AI and philosophy", "Pears",
     "Even if we solve alignment, Augustine's pear theft points to another way it fails: a mind that knows the good and chooses against it.",
     "April 29, 2026", "2026-04"),
]
BYLINE = "Argued by Tyler Horn · Written by Claude"

# The seal: 不均衡, "imbalance", stamped like a hanko. The ornament: a scale tipped to one side.
SEAL = '<span class="seal" aria-hidden="true"><span>不</span><span>均</span><span>衡</span></span>'
ORN = ('<div class="orn" aria-hidden="true"><svg viewBox="0 0 64 26" width="64" height="26">'
       '<path d="M32 11 L27 24 H37 Z" fill="currentColor" opacity=".8"/>'
       '<line x1="7" y1="16" x2="57" y2="6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
       '<circle cx="8" cy="19.6" r="3.4" fill="var(--red,#c4361f)"/><circle cx="56" cy="8.6" r="1.9" fill="currentColor"/>'
       '</svg></div>')

# ---------- shared chrome: header and footer, scoped with th- classes so it can sit on any page ----------
CHROME_CSS = """
/* VOICE  a scholar's notebook kept by an economics teacher in Tokyo: dense, exact, a little odd
   IDEA   a long-content personal site in the Gwern tradition, stamped with a hanko
   PICTURE the vermilion seal 不均衡 ("imbalance") and a scale tipped to one side
   COLOUR paper and ink, warm grey rules, one vermilion (shu-iro) for the seal and links in motion
   TYPE   Source Serif 4 throughout, small caps for structure, old-style figures; Plex Mono for dates and data */
.th-h,.th-f{--th-bg:#fbfaf6;--th-ink:#1b1a18;--th-mut:#6b665e;--th-line:#d9d4ca;--th-red:#c4361f;font-family:"Source Serif 4",Georgia,serif}
@media (prefers-color-scheme:dark){.th-h,.th-f{--th-bg:#141311;--th-ink:#e9e5dd;--th-mut:#a29c90;--th-line:#36332d;--th-red:#e2613f}}
.th-h,.th-f{margin:0;padding:0;max-width:none;width:auto;background:transparent;color:var(--th-ink)}
.th-h::before,.th-h::after,.th-f::before,.th-f::after{content:none;display:none}
.th-h{border-bottom:3px double var(--th-line)}
.th-in{max-width:1040px;margin:0 auto;padding:0 max(18px,env(safe-area-inset-left,0px));display:flex;align-items:center;flex-wrap:wrap;gap:10px 28px;min-height:64px}
.th-h .th-in{padding-top:12px;padding-bottom:12px}
.th-brand{display:flex;align-items:center;gap:12px;color:var(--th-ink);text-decoration:none;margin-right:auto}
.th-brand b{font:600 21px/1 "Source Serif 4",Georgia,serif;font-variant-caps:all-small-caps;letter-spacing:.07em;white-space:nowrap}
.th-brand em{font:italic 400 15px/1 "Source Serif 4",Georgia,serif;color:var(--th-mut);white-space:nowrap}
.seal{display:inline-flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;flex:none;width:22px;padding:4px 0;border-radius:3px;
  background:var(--th-red,var(--red,#c4361f));color:#fbfaf6;font:700 11px/1 "Noto Serif JP","Hiragino Mincho ProN","Yu Mincho",serif;transform:rotate(-4deg);
  box-shadow:inset 0 0 0 1.5px var(--th-red,var(--red,#c4361f)),inset 0 0 0 2.5px rgba(251,250,246,.75)}
.th-nav{display:flex;flex-wrap:wrap;gap:4px 20px;align-items:center}
.th-nav a{font:400 16px/1.5 "Source Serif 4",Georgia,serif;font-variant-caps:all-small-caps;letter-spacing:.07em;color:var(--th-ink);text-decoration:none;white-space:nowrap;border-bottom:1px solid transparent}
.th-nav a:hover{color:var(--th-red);border-color:var(--th-red)}
.th-nav a[aria-current]{color:var(--th-red)}
.th-h a:focus-visible,.th-f a:focus-visible{outline:2px solid var(--th-red);outline-offset:3px}
@media (max-width:640px){.th-brand em{display:none}.th-nav{width:100%;gap:2px 16px}.th-nav a{font-size:15px}}
.th-f{border-top:3px double var(--th-line);color:var(--th-mut);font-size:15px;line-height:1.6;text-align:center}
.th-f .th-in{display:block;padding-top:22px;padding-bottom:max(30px,env(safe-area-inset-bottom,0px))}
.th-f .orn{color:var(--th-mut);margin:0 0 8px}
.th-f p{margin:0}
.th-f .cl{font-variant-caps:all-small-caps;letter-spacing:.06em}
.th-f a{color:var(--th-ink)}
.orn{display:flex;justify-content:center}
"""

def header(active):
    items = [("/blog/", "Essays"), ("/productivity/", "AI productivity"), ("/g20/", "Big Economies"), ("/cycle-clock/", "Open Cycle Clock"),
             ("/games/", "Hornsoft"), ("https://practicedojo.net/", "Practice Dojo ↗"), ("/#contact", "Contact")]
    if active == "/japan/": active = "/g20/"   # Japan's deeper page lives under The Big Economies
    nav = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{l}</a>' for h, l in items)
    return (f'<style>{CHROME_CSS}</style><header class="th-h"><div class="th-in">'
            f'<a class="th-brand" href="/" aria-label="Tyler Horn, home">{SEAL}<b>Tyler Horn</b><em>The Imbalance</em></a>'
            f'<nav class="th-nav" aria-label="Site">{nav}</nav></div></header>')

def footer():
    return (f'<footer class="th-f"><div class="th-in">{ORN}'
            '<p class="cl">© 2026 Tyler Horn · The Imbalance · Written and built with Claude</p>'
            f'<p><a href="mailto:{EMAIL}">{EMAIL}</a> · Tokyo</p></div></footer>')

def after_body(doc, snippet):
    m = re.search(r"<body[^>]*>", doc)
    return doc[:m.end()] + snippet + doc[m.end():] if m else snippet + doc

def before_body_end(doc, snippet):
    i = doc.rfind("</body>")
    return doc[:i] + snippet + doc[i:] if i >= 0 else doc + snippet

BASE_CSS = """
:root{color-scheme:light dark;--bg:#fbfaf6;--ink:#1b1a18;--mut:#6b665e;--line:#d9d4ca;--soft:#f3f0e9;--red:#c4361f;--panel:#1b1a18;
  --serif:"Source Serif 4",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#141311;--ink:#e9e5dd;--mut:#a29c90;--line:#36332d;--soft:#1d1c19;--red:#e2613f;--panel:#0d0c0b}}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.62 var(--serif);font-variant-numeric:oldstyle-nums;overflow-x:clip;-webkit-font-smoothing:antialiased}
.wrap{max-width:1040px;margin:0 auto;padding:0 max(18px,env(safe-area-inset-left,0px))}
h1,h2,h3{font-family:var(--serif);font-weight:600;text-wrap:balance;margin:0}
a{color:inherit;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:color-mix(in srgb,currentColor 35%,transparent)}
a:hover{color:var(--red);text-decoration-color:var(--red)}
.k{font:600 15px/1.2 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.09em;color:var(--red)}
.sc{font-variant-caps:all-small-caps;letter-spacing:.07em}
.mono{font-family:var(--mono);font-variant-numeric:lining-nums tabular-nums}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px;font:600 17px/1 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.09em;text-decoration:none;border:1.5px solid var(--red);color:var(--red);border-radius:2px}
.btn.p{background:var(--red);color:#fbfaf6}
.btn:hover{background:var(--red);color:#fbfaf6}.btn.p:hover{filter:brightness(.9)}
a:focus-visible{outline:2px solid var(--red);outline-offset:3px}
.orn{display:flex;justify-content:center;color:var(--mut);margin:clamp(30px,5vw,48px) 0}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

# the tilted I: real files at the site root, so Google can show it in search results (it ignores inline icons)
ICONS = ('<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')

def page(title, desc, path, body, active, extra_head="", og_type="website"):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="author" content="Tyler Horn, with Claude"><meta property="og:site_name" content="The Imbalance">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/assets/tyler.jpg"><meta name="twitter:card" content="summary">
{"" if 'rel="canonical"' in extra_head else f'<link rel="canonical" href="{SITE}{path}">'}
{ICONS}
{FONTS}{extra_head}
<style>{BASE_CSS}</style></head><body>
{header(active)}
{body}
{footer()}
</body></html>"""

# ---------- essays and posts: one Gwern-style article layout ----------
ART_CSS = """<style>
.art{max-width:690px;margin:0 auto;padding:clamp(34px,6vw,72px) max(18px,env(safe-area-inset-left,0px)) 64px}
.art header{text-align:center;margin-bottom:30px}
.art h1{font-size:clamp(2.3rem,6.4vw,3.5rem);line-height:1.06;font-weight:600;margin:10px 0 16px;letter-spacing:-.01em}
.meta{font:400 15px/1.7 var(--serif);color:var(--mut);margin:0}
.meta .sc{font-size:16px}
.meta b{color:var(--ink);font-weight:600}
.abs{margin:26px 0 34px;padding:16px 20px;border:1px solid var(--line);border-left:3px solid var(--red);background:var(--soft);font:italic 400 18px/1.55 var(--serif)}
.abs::before{content:"Abstract";display:block;font:600 14px/1 var(--serif);font-style:normal;font-variant-caps:all-small-caps;letter-spacing:.1em;color:var(--red);margin-bottom:8px}
.body{font:19px/1.7 var(--serif);font-variant-numeric:oldstyle-nums;hyphens:auto;-webkit-hyphens:auto}
.body p,.body ul,.body ol{margin:0 0 1.05em}
.body ul,.body ol{padding-left:1.3em}.body li{margin-bottom:.4em}
.body .dc{display:flow-root}
.body .dc::first-letter{float:left;font:600 4.1em/.8 var(--serif);color:var(--red);margin:.06em .08em 0 0}
.body h2{font:600 1.45rem/1.2 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.05em;margin:1.9em 0 .7em;padding-bottom:.25em;border-bottom:1px solid var(--line)}
.body .pre{font-style:italic;color:var(--mut);font-size:.94em}
.body blockquote{margin:1.5em 0;padding:2px 0 2px 20px;border-left:2px solid var(--line);font-size:.95em;color:color-mix(in srgb,var(--ink) 85%,var(--mut))}
.body .fn{font-size:.82em;color:var(--mut);border-top:1px solid var(--line);padding-top:12px;margin-top:2em}
.body .eq{font:500 16px/1.6 var(--mono);background:var(--soft);border:1px solid var(--line);padding:12px 16px;margin:1.3em 0;overflow-x:auto}
.body figure{margin:1.8em 0}
.body figure img{width:100%;height:auto;display:block;border:1px solid var(--line);background:#fff}
.body figcaption{font:italic 400 15px/1.5 var(--serif);color:var(--mut);margin-top:8px;text-align:center}
.body a[href^="http"]:not([href*="theimbalance.net"])::after{content:"↗";font-size:.62em;vertical-align:.5em;margin-left:1px;color:var(--mut);text-decoration:none;display:inline-block}
.made,.next{margin:0;font:400 16px/1.6 var(--serif);color:var(--mut);text-align:center}
.made b{color:var(--ink);font-weight:600}
.next a{color:var(--ink)}
</style>"""

def reading_time(html_text):
    words = len(re.sub(r"<[^>]+>", " ", html_text).split())
    return f"{max(1, round(words / 230))} min read"

def article(kicker, title, dek, date, body_html, coda):
    return ART_CSS + f"""<main class="art"><article>
<header><span class="k">{esc(kicker)}</span><h1>{esc(title)}</h1>
<p class="meta"><span class="sc">{esc(date)} · {reading_time(body_html)}</span><br>Argued by <b>Tyler Horn</b> · Written by Claude</p></header>
<p class="abs">{esc(dek)}</p>
<div class="body">{body_html}</div>
</article>{ORN}{coda}</main>"""

def first_dropcap(body_html, skip_class="pre"):
    m = re.search(r'<p(?![^>]*class="' + skip_class + r'")>', body_html)
    return body_html[:m.start()] + '<p class="dc">' + body_html[m.end():] if m else body_html

os.makedirs(OUT, exist_ok=True)
for d in ("china", "productivity", "pears", "blog", "japan", "china-spillover", "inconsideratio", "cycle-clock", "japan-poor-country"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "assets"), os.path.join(OUT, "assets"), dirs_exist_ok=True)
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "root"), OUT, dirs_exist_ok=True)   # favicon.ico, favicon.svg, apple-touch-icon.png
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "games"), os.path.join(OUT, "games"), dirs_exist_ok=True)   # Hornsoft games (tools/import_games.py)
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "tokyo-beat-parade"), os.path.join(OUT, "games", "tokyo-beat-parade"), dirs_exist_ok=True)
# The strategy games have one independent launcher. Keep it outside the folder replaced by import_games.py.
shutil.copyfile(os.path.join(ROOT, "site", "imbalance", "saltfront.html"), os.path.join(OUT, "games", "saltfront.html"))

# ---------- essay: China (its own design and glossary pop-ups, re-inked to match the site) ----------
CHINA_INK = """<style>
:root{--bg:light-dark(#fbfaf6,#141311);--ink:light-dark(#1b1a18,#e9e5dd);--mute:light-dark(#6b665e,#a29c90);--rule:light-dark(#d9d4ca,#36332d);--red:light-dark(#c4361f,#e2613f)}
body{font-variant-numeric:oldstyle-nums}
main>header .tab{display:none}
main>header h1{font-weight:600;text-align:center;letter-spacing:-.01em}
main>header .dek{text-align:center;font-style:italic}
main>header .ghint{text-align:center}
main>header .byline{text-align:center;font-family:"Source Serif 4",Georgia,serif;font-size:16px}
h2{font-variant-caps:all-small-caps;letter-spacing:.05em;font-weight:600;padding-bottom:.25em;border-bottom:1px solid var(--rule)}
main>header .ghint+.lede{display:flow-root}
main>header .ghint+.lede::first-letter{float:left;font:600 4.1em/.8 "Source Serif 4",Georgia,serif;color:var(--red);margin:.06em .08em 0 0}
</style>"""
essay = open(os.path.join(ROOT, "site", "imbalance", "china", "index.html"), encoding="utf-8").read()
essay = essay.replace('content="https://theimbalance.net/"', 'content="https://theimbalance.net/china/"')
essay = essay.replace("<title>The Imbalance</title>", '<title>The Imbalance · Tyler Horn</title><link rel="canonical" href="https://theimbalance.net/china/">', 1)
essay = essay.replace("</head>", ICONS + FONTS + CHINA_INK + "</head>", 1)
essay = before_body_end(after_body(essay, header("/blog/")), footer())
open(os.path.join(OUT, "china", "index.html"), "w", encoding="utf-8").write(essay)

# ---------- tracker ----------
tpage = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
tpage = tpage.replace("<title>Econ Productivity Uplift</title>", "").replace("<b>Econ Productivity Uplift</b>", "<b>AI and productivity</b>")
red = '<style>:root{--accent:light-dark(#c4361f,#e2613f)}</style>'
credit = ('<p style="max-width:1040px;margin:0 auto;padding:0 16px 36px;font:italic 400 1rem/1.5 \'Source Serif 4\',Georgia,serif;color:#6b665e">'
          'Built by Tyler Horn with Claude. Claude drafts the weekly summary; every number is computed from official data by fixed rules.</p>')
tracker = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           '<title>Is AI lifting U.S. productivity? · Tyler Horn</title>'
           '<meta name="description" content="A tracker that tests the latest U.S. data every week for signs that AI is lifting productivity. By Tyler Horn, with Claude.">'
           '<meta property="og:site_name" content="The Imbalance"><meta property="og:title" content="Is AI lifting U.S. productivity?">'
           f'<meta property="og:url" content="{SITE}/productivity/"><meta property="og:image" content="{SITE}/assets/tyler.jpg"><link rel="canonical" href="{SITE}/productivity/">'
           f'{ICONS}{FONTS}'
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
                     ('<p class="next">First published on <a href="https://stolenpears.substack.com/p/stolen-pears">Stolen Pears</a>. '
                      'Everything else is in the <a href="/blog/">essays</a>.</p>') if SHOW_STOLEN_PEARS else
                     '<p class="next">Everything else is in the <a href="/blog/">essays</a>.</p>')
open(os.path.join(OUT, "pears", "index.html"), "w", encoding="utf-8").write(
    page("Pears · Tyler Horn", "Even granting solutions to standard alignment problems, there is another residual failure mode: pear theft.",
         "/pears/", pears_body, "/blog/", '<link rel="canonical" href="https://stolenpears.substack.com/p/stolen-pears">' if SHOW_STOLEN_PEARS else "", "article"))

# ---------- post: China spillover ----------
k, t, d, dt = P["/china-spillover/"]
sp_html = open(os.path.join(ROOT, "site", "imbalance", "spillover", "body.html"), encoding="utf-8").read()
sp_body = article(k, t, d, dt, first_dropcap(sp_html),
                  "")
open(os.path.join(OUT, "china-spillover", "index.html"), "w", encoding="utf-8").write(
    page("When a Richer China Makes Everyone Else Poorer · Tyler Horn",
         "Goldman Sachs says China's growth now drags on the rest of the world. Here's the basic math behind it.",
         "/china-spillover/", sp_body, "/blog/", "", "article"))

# ---------- essay: Japan Is a Very Nice Poor Country ----------
k, t, d, dt = P["/japan-poor-country/"]
jpp_html = open(os.path.join(ROOT, "site", "imbalance", "japan-poor", "body.html"), encoding="utf-8").read()
jpp_body = article(k, t, d, dt, first_dropcap(jpp_html), "")
open(os.path.join(OUT, "japan-poor-country", "index.html"), "w", encoding="utf-8").write(
    page("Japan Is a Very Nice Poor Country · Tyler Horn",
         "Poland just passed Japan, and you can't live in yen.",
         "/japan-poor-country/", jpp_body, "/blog/", "", "article"))

# ---------- essay: Inconsideratio ----------
k, t, d, dt = P["/inconsideratio/"]
inc_html = open(os.path.join(ROOT, "site", "imbalance", "inconsideratio", "body.html"), encoding="utf-8").read()
inc_body = article(k, t, d, dt, first_dropcap(inc_html),
                   "")
open(os.path.join(OUT, "inconsideratio", "index.html"), "w", encoding="utf-8").write(
    page("Inconsideratio · Tyler Horn",
         "A child who knows the rule and draws on the wall anyway. Aquinas called it inconsideratio, and AI agents have it too.",
         "/inconsideratio/", inc_body, "/blog/", "", "article"))

# ---------- essay index ----------
def post_rows():
    return "".join(f'<li><span class="dt mono">{sd}</span><div><a class="t" href="{h}">{esc(t)}</a> <span class="kk">{esc(k)}</span>'
                   f'<p>{esc(d)}</p><span class="by">{BYLINE}</span></div></li>'
                   for h, k, t, d, _, sd in POSTS)

LIST_CSS = """<style>
.plist{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.plist li{display:grid;grid-template-columns:84px minmax(0,1fr);gap:4px 18px;padding:18px 0;border-bottom:1px solid var(--line)}
.plist .dt{font-size:13px;color:var(--mut);padding-top:6px}
.plist .t{font:600 clamp(1.3rem,3vw,1.6rem)/1.2 var(--serif);text-decoration:none}
.plist .t:hover{text-decoration:underline}
.plist .kk{font:400 15px/1 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.08em;color:var(--red);white-space:nowrap}
.plist p{margin:6px 0 4px;color:var(--mut);max-width:64ch}
.plist .by{font:italic 400 15px/1.4 var(--serif);color:var(--mut)}
@media (max-width:560px){.plist li{grid-template-columns:1fr}.plist .dt{padding:0}}
</style>"""

blog_body = LIST_CSS + f"""<style>.bl{{max-width:860px;padding-top:clamp(34px,6vw,72px);padding-bottom:64px}}
.bl h1{{font-size:clamp(2.4rem,6vw,3.4rem);line-height:1;font-variant-caps:all-small-caps;letter-spacing:.05em;margin:8px 0 12px}}
.bl .lede{{font-style:italic;color:var(--mut);max-width:60ch;margin:0 0 30px}}.bl .note{{color:var(--mut);text-align:center;margin:0}}</style>
<main class="wrap bl"><span class="k">The Imbalance · 不均衡</span><h1>Essays</h1>
<p class="lede">Arguments I care about, written with Claude.</p>
<ul class="plist">{post_rows()}</ul>{ORN}
{f'<p class="note">More writing on <a href="{STOLEN_PEARS}">Stolen Pears</a>.</p>' if SHOW_STOLEN_PEARS else ""}</main>"""
open(os.path.join(OUT, "blog", "index.html"), "w", encoding="utf-8").write(
    page("Essays · Tyler Horn", "Essays by Tyler Horn, written with Claude, on things that interest him.", "/blog/", blog_body, "/blog/"))

# ---------- Hornsoft ----------
# One entry and one cover for every game, including each title in the strategy launcher.
GAMES = [
    ("tokyo-beat-parade", "Tokyo Beat Parade", "Rhythm", "Tap through 24 rhythm levels by Ema Horn of Mrs. Musical Pants."),
    ("cistern", "The Last Cistern", "Adventure", "Guide three travelers across the desert on a dwindling water supply."),
    ("bell", "Bellfall", "Action adventure", "Leap between floating shrines and ring the bells of a lost summer festival."),
    ("star", "Star Dojo", "Space shooter", "Dodge laser fire and rescue stranded pilots on the way to the next boss."),
    ("dash", "Dojo Dash", "Platformer", "Race across the rooftops in search of hidden scrolls."),
    ("brawl", "Dojo Brawl", "Fighting", "Pick a fighter, learn a throw and take back the streets."),
    ("grove", "Dojo Grove", "Creature sim", "Build a habitat and see which wild creatures move in."),
    ("farm", "Dojo Acres", "Farming sim", "Plant your first crop, explore the mines and bring the old mill back to life."),
    ("city", "Dojopolis", "City builder", "Lay out a city and keep the lights on as it grows."),
    ("ironline", "Ironline", "Real-time strategy", "Lead an armored column and seize radio relays to supply your front line."),
    ("saltfront", "Saltfront", "Real-time strategy", "Fight for desert wells and keep your harvesters safe through sandstorms."),
    ("bannerfall", "Bannerfall", "Real-time strategy", "Choose a civilization and grow a medieval village into a kingdom."),
]

# The wide illustrations need individual focal points in the portrait frames.
GAME_SCENES = {
    "tokyo-beat-parade": ("/games/tokyo-beat-parade/festival.webp", 84),
    "ironline": ("/assets/ironline-scene.webp", 92),
    "saltfront": ("/assets/saltfront-scene.webp", 89),
    "bannerfall": ("/assets/bannerfall-scene.webp", 82),
}


def arcade_tile(index, gid, title, genre, blurb):
    if gid == "tokyo-beat-parade":
        href = "/games/tokyo-beat-parade/"
    elif gid in ("ironline", "saltfront", "bannerfall"):
        href = f"/games/saltfront#{gid}"
    else:
        href = f"/games/{gid}.html"
    src, focus = GAME_SCENES.get(gid, (f"/games/assets/{gid}-cover-v1.webp", 50))
    load = "eager" if index < 4 else "lazy"
    return (f'<li><a class="game" href="{href}" aria-labelledby="game-{gid}" aria-describedby="about-{gid}">'
            f'<img src="{src}" alt="" width="480" height="640" loading="{load}" style="object-position:{focus}% center">'
            f'<div class="game-info"><span class="k">{esc(genre)}</span>'
            f'<h2 id="game-{gid}">{esc(title)}</h2>'
            f'<p id="about-{gid}">{esc(blurb)}</p></div></a></li>')


games_body = """<style>
.gm{padding-block:clamp(28px,5vw,56px) clamp(42px,6vw,76px)}
.gm-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 22px;margin:6px 0 24px;padding-bottom:18px;border-bottom:1px solid var(--ink)}
.gm h1{font-size:clamp(2.5rem,6vw,3.6rem);line-height:1;font-variant-caps:all-small-caps;letter-spacing:.05em}
.gm-head p{font-size:18px;font-style:italic;color:var(--mut);margin:0}
.gl{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:36px 24px}
.game{display:block;height:100%;text-decoration:none}
.game img{display:block;width:100%;height:auto;aspect-ratio:3/4;object-fit:cover;border-radius:3px;background:var(--soft)}
.game-info{padding-top:13px}
.game .k{display:block;font-size:14px}
.game h2{font-size:clamp(1.25rem,2.15vw,1.45rem);line-height:1.15;margin:4px 0 7px;letter-spacing:-.02em}
.game p{margin:0;font-size:16px;line-height:1.4;color:var(--mut);text-wrap:pretty}
.game:is(:hover,:focus-visible) h2{color:var(--red);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.game:focus-visible{outline-offset:6px}
@media(hover:hover) and (prefers-reduced-motion:no-preference){
  .game img{transition:transform .16s ease-out}
  .game:hover img{transform:translateY(-3px)}
}
@media(max-width:930px){.gl{grid-template-columns:repeat(3,minmax(0,1fr));gap:30px 20px}}
@media(max-width:700px){.gl{grid-template-columns:repeat(2,minmax(0,1fr));gap:28px 18px}}
@media(max-width:505px){
  .gm-head{display:block;margin-bottom:0;padding-bottom:15px}
  .gm-head p{margin-top:6px;font-size:17px}
  .gl{grid-template-columns:1fr;gap:0}
  .gl li+li{border-top:1px solid var(--line)}
  .game{display:grid;grid-template-columns:min(32%,124px) 1fr;gap:clamp(12px,4vw,20px);align-items:center;padding-block:16px}
  .game-info{padding-top:0}
  .game h2{font-size:clamp(1.16rem,5.2vw,1.4rem);margin-block:3px 6px}
  .game .k{font-size:13.5px}
  .game p{font-size:clamp(15px,3.95vw,17px);line-height:1.35}
}
</style>
<main class="wrap gm">
<span class="k">The Imbalance · 不均衡</span>
<div class="gm-head"><h1>Hornsoft</h1><p>""" + f"{len(GAMES)} free browser games" + """</p></div>
<ul class="gl" role="list">""" + "".join(arcade_tile(i, *game) for i, game in enumerate(GAMES)) + "</ul></main>"
open(os.path.join(OUT, "games", "index.html"), "w", encoding="utf-8").write(
    page("Hornsoft · Tyler Horn", "Play free browser games including Tokyo Beat Parade, Bellfall, The Last Cistern, Ironline, Saltfront and Bannerfall.", "/games/", games_body, "/games/"))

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
    import g20 as _g20
    _GJ = {"countries": {c: (n,) for c, n in [("USA", "United States"), ("CHN", "China"), ("DEU", "Germany"), ("JPN", "Japan"), ("IND", "India"),
           ("GBR", "United Kingdom"), ("FRA", "France"), ("ITA", "Italy"), ("CAN", "Canada"), ("BRA", "Brazil"), ("EU", "European Union")]}}
    jp_body = jp_body.replace("</header>", "</header>" + _g20.PICK_CSS + _g20.picker(_g20.DEEP, _GJ, "JPN"), 1)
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

# ---------- Global Inflation and Fertility (tools/world.py; data/world.json from tools/world_fetch.py) ----------
import world
try: WORLD = json.load(open(os.path.join(ROOT, "data", "world.json")))
except Exception: WORLD = {}
for _name, _build in (("/g20/inflation/", lambda: world.render_inflation(json.load(open(os.path.join(ROOT, "data", "g20.json"))), JP, WORLD, japan.chart, japan.spark)),
                      ("/g20/fertility/", lambda: ("/g20/fertility/", "The Big Economies · Tyler Horn", "The Big Economies: the ten largest economies and the EU.",
                           '<meta http-equiv="refresh" content="0; url=/g20/"><script>location.replace("/g20/")</script><main class="wrap">'
                           '<p>Fertility is now a column in <a href="/g20/">The Big Economies</a> overview.</p></main>'))):
    try:
        path, title, desc, body = _build()
        os.makedirs(os.path.join(OUT, path.strip("/")), exist_ok=True)
        open(os.path.join(OUT, path.strip("/"), "index.html"), "w", encoding="utf-8").write(page(title, desc, path, japan.JP_CSS + body, "/g20/"))
    except Exception as e:
        import traceback; traceback.print_exc()
        print(f"{_name} failed:", repr(e))
        try: keep_live(_name)
        except Exception as e2: print(f"::warning::{_name} skipped:", e2)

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
meter_html = ""
for n, sub, c, r in meters:
    k, t = tier(c, r)
    meter_html += (f'<div class="m"><div class="mt"><b>{esc(n)}</b><span class="t t-{k}">{t}</span></div><span class="ms mono">{esc(sub)} · chance {c}%</span>'
                   f'<div class="gauge" aria-hidden="true"><i class="z1"></i><i class="z2"></i><i class="z3"></i><em style="left:{pos(c, r):.1f}%" class="d-{k}"></em></div></div>')

newest = "".join(f'<li><a href="{h}">{esc(t)}</a> <span class="mono dt">{sd}</span><span class="dk">{esc(d)}</span></li>' for h, k, t, d, _, sd in POSTS)

home_body = f"""<style>
.home{{max-width:1040px}}
.hero{{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:clamp(24px,6vw,80px);align-items:center;padding:clamp(36px,7vw,84px) 0 0}}
.hero h1{{font-size:clamp(3rem,9vw,5.4rem);line-height:.95;font-weight:600;font-variant-caps:all-small-caps;letter-spacing:.04em;margin:10px 0 18px}}
.hero .lede{{font:400 clamp(1.25rem,2.6vw,1.6rem)/1.45 var(--serif);margin:0 0 14px;max-width:34ch}}
.hero .lede::first-letter{{float:left;font:600 3.2em/.82 var(--serif);color:var(--red);margin:.05em .08em 0 0}}
.hero .facts{{color:var(--mut);margin:0 0 20px;font-size:17px}}
.hero .cta{{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px}}
.hero .cta .em{{font:400 17px/1.3 var(--mono);color:var(--ink);text-decoration:none;border-bottom:1px solid var(--line)}}.hero .cta .em:hover{{color:var(--red);border-color:var(--red)}}
.hero .facts .sc{{font-size:18px}}
.hero .facts a{{color:var(--ink)}}
.ph{{position:relative;width:clamp(200px,32vw,400px);margin:0 10px 10px 0}}
.ph img{{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:cover;filter:grayscale(1) contrast(1.05);border:1px solid var(--line);padding:6px;background:var(--bg);transition:filter .3s}}
.ph:hover img{{filter:none}}
.ph .seal{{--th-red:var(--red);position:absolute;right:-12px;bottom:-14px;width:34px;padding:7px 0;font-size:17px;gap:2px;transform:rotate(-8deg);opacity:.93;
  box-shadow:inset 0 0 0 2px var(--red),inset 0 0 0 3.5px rgba(251,250,246,.8)}}
@media (max-width:640px){{.hero{{grid-template-columns:1fr}}.ph{{order:-1;width:min(240px,62vw)}}.ph .seal{{width:28px;font-size:14px;padding:5px 0}}}}
.idx{{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr) minmax(0,1fr);gap:clamp(24px,4vw,44px)}}
@media (max-width:860px){{.idx{{grid-template-columns:1fr 1fr}}.idx .es{{grid-column:1/-1}}}}
@media (max-width:560px){{.idx{{grid-template-columns:1fr}}}}
.idx h2{{font:600 18px/1.2 var(--serif);font-variant-caps:all-small-caps;letter-spacing:.1em;padding-bottom:6px;margin-bottom:10px;border-bottom:1px solid var(--ink);display:flex;justify-content:space-between;align-items:baseline;gap:10px}}
.idx h2 a{{font-weight:400;font-size:15px;color:var(--red);text-decoration:none}}
.idx ul{{list-style:none;margin:0;padding:0}}
.idx li{{padding:8px 0 10px;border-bottom:1px dotted var(--line)}}
.idx li>a{{font-weight:600;text-decoration:none;font-size:18px;line-height:1.3}}
.idx li>a:hover{{text-decoration:underline}}
.idx .dt{{font-size:12px;color:var(--mut);margin-left:4px;white-space:nowrap}}
.idx .dk{{display:block;color:var(--mut);font-size:16px;line-height:1.5;margin-top:3px}}
.ledger{{border:1px solid var(--ink);outline:1px solid var(--line);outline-offset:4px;margin:clamp(40px,6vw,64px) 4px 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr)}}
.ledger>div{{padding:clamp(20px,3.4vw,34px)}}
.ledger>div+div{{border-left:1px solid var(--line)}}
@media (max-width:820px){{.ledger{{grid-template-columns:1fr}}.ledger>div+div{{border-left:0;border-top:1px solid var(--line)}}}}
.ledger h2{{font-size:clamp(1.5rem,3.2vw,2rem);line-height:1.15;margin:8px 0 12px}}
.ledger .v{{font:italic 600 clamp(2.2rem,6vw,3.2rem)/1.05 var(--serif);margin:0 0 12px;color:var(--red)}}
.ledger .hl{{margin:0 0 20px;max-width:46ch}}
.m{{padding:12px 0 14px;border-bottom:1px dotted var(--line)}}.m:first-child{{padding-top:0}}.m:last-child{{border-bottom:0;padding-bottom:0}}
.mt{{display:flex;justify-content:space-between;gap:12px;align-items:baseline}}.mt b{{font-weight:600}}
.ms{{display:block;font-size:12.5px;color:var(--mut);margin:2px 0 10px}}
.t{{font-size:17px;font-variant-caps:all-small-caps;letter-spacing:.07em;white-space:nowrap;color:var(--mut)}}.t-clear,.t-sugg{{color:var(--ink);font-weight:600}}
.gauge{{position:relative;height:14px}}.gauge i{{position:absolute;top:6px;height:2px}}
.gauge .z1{{left:0;width:50%;background:var(--line)}}.gauge .z2{{left:50%;width:30%;background:color-mix(in srgb,var(--mut) 60%,var(--line))}}.gauge .z3{{left:80%;width:20%;background:var(--ink)}}
.gauge::before,.gauge::after{{content:"";position:absolute;top:2px;width:1px;height:10px;background:var(--mut)}}.gauge::before{{left:50%}}.gauge::after{{left:80%}}
.gauge em{{position:absolute;top:1px;width:12px;height:12px;margin-left:-6px;border-radius:50%;border:2px solid var(--bg);box-sizing:content-box;margin-top:-2px}}
.d-clear{{background:var(--red)}}.d-sugg{{background:var(--red)}}.d-none{{background:var(--mut)}}
.contact{{text-align:center;max-width:640px;margin:0 auto;padding-bottom:clamp(40px,6vw,72px)}}
.contact h2{{font-size:clamp(1.8rem,4.4vw,2.6rem);line-height:1.1;margin:8px 0 10px}}
.contact p{{margin:0 0 18px;color:var(--mut)}}
.contact .mail{{font:italic 600 clamp(1.3rem,4vw,1.9rem)/1.3 var(--serif);color:var(--ink);text-decoration:underline;text-decoration-color:var(--red);text-decoration-thickness:2px;text-underline-offset:6px;overflow-wrap:anywhere}}
</style>
<main class="wrap home">
<section class="hero">
  <div>
    <span class="k">Economics · Tokyo · 不均衡</span>
    <h1>Tyler Horn</h1>
    <p class="lede">Economics teacher in Tokyo, writing with Claude on things that interest me.</p>
    <p class="facts"><span class="sc">Almost 20 years teaching economics · Built <a href="https://practicedojo.net/">Practice Dojo</a></span></p>
    <div class="cta"><a class="btn p" href="mailto:{EMAIL}?subject=Working%20together">Work with me</a><a class="em" href="mailto:{EMAIL}">{EMAIL}</a></div>
  </div>
  <div class="ph"><img src="/assets/tyler.jpg" alt="Tyler Horn" width="640" height="640">{SEAL}</div>
</section>
{ORN}
<section class="idx" aria-label="Index">
  <div class="es"><h2>Essays <a href="/blog/">all →</a></h2><ul>{newest}</ul></div>
  <div><h2>Running</h2><ul>
    <li><a href="/productivity/">Is AI lifting U.S. productivity?</a> <span class="mono dt">daily</span><span class="dk">Tests the latest U.S. data every day. Right now: {esc(facts["verdict"]).lower()}.</span></li>
    <li><a href="/g20/">The Big Economies</a> <span class="mono dt">daily</span><span class="dk">The ten largest economies and the EU, plus <a href="/japan/">Japan in depth</a>.</span></li>
    <li><a href="/g20/inflation/">Global Inflation</a> <span class="mono dt">daily</span><span class="dk">Headline and core inflation in the ten largest economies, against each central bank's target.</span></li>
    <li><a href="/cycle-clock/">Open Cycle Clock</a> <span class="mono dt">weekly</span><span class="dk">Where the U.S. sits in its cycle and what that has meant for stocks.{f" Now: {esc(occ_cell)}." if occ_cell else ""}</span></li>
  </ul></div>
  <div><h2>Built &amp; elsewhere</h2><ul>
    <li><a href="https://practicedojo.net/">Practice Dojo ↗</a><span class="dk">AP exam practice I built and run.</span></li>
    <li><a href="/games/">Hornsoft</a><span class="dk">{len(GAMES)} browser games, including Bellfall, The Last Cistern and Tokyo Beat Parade.</span></li>
    {f'<li><a href="{STOLEN_PEARS}">Stolen Pears ↗</a><span class="dk">Things I’m thinking about.</span></li>' if SHOW_STOLEN_PEARS else ""}
    <li><a href="#contact">Work with me</a><span class="dk">Teaching, writing, speaking or research.</span></li>
  </ul></div>
</section>

<section class="ledger" aria-labelledby="live-h">
  <div>
    <span class="k">Live tracker · updated daily</span>
    <h2 id="live-h">Is AI lifting U.S. productivity?</h2>
    <p class="v">{esc(facts["verdict"])}.</p>
    <p class="hl">{esc(ed.get("headline", ""))}</p>
    <a class="btn" href="/productivity/">See the evidence →</a>
  </div>
  <div aria-label="The three tests">{meter_html}</div>
</section>
{ORN}
<section class="contact" id="contact" aria-labelledby="c-h">
  <span class="k">Work with me</span>
  <h2 id="c-h">Open to professional opportunities.</h2>
  <a class="mail" href="mailto:{EMAIL}">{EMAIL}</a>
</section>
</main>"""
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
    page("Tyler Horn · The Imbalance", "Tyler Horn, economics teacher in Tokyo, writing with Claude on things that interest him.", "/", home_body, "/"))
print("assembled", OUT, sorted(os.listdir(OUT)))

# ---------- 404: served by the Worker for any address that doesn't exist (wrangler.jsonc not_found_handling) ----------
open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(page("Page not found · Tyler Horn", "This page doesn't exist.", "/404.html",
    '<main class="wrap" style="padding-top:clamp(48px,10vw,120px);padding-bottom:clamp(48px,10vw,120px)"><span class="k">404</span><h1>Page not found</h1>'
    '<p>That address doesn\'t exist, or has moved.</p><p><a href="/">Home</a> · <a href="/blog/">Essays</a> · <a href="/productivity/">AI productivity</a> · '
    '<a href="/g20/">The Big Economies</a> · <a href="/cycle-clock/">Open Cycle Clock</a></p></main>', "").replace('<link rel="canonical" href="https://theimbalance.net/404.html">\n', ""))

# ---------- sitemap.xml and robots.txt, for search engines: every real page, redirects left out ----------
_urls = []
for _dir, _subs, _files in os.walk(OUT):
    _subs[:] = sorted(d for d in _subs if not d.startswith(("_", ".")))
    if "index.html" not in _files: continue
    _html = open(os.path.join(_dir, "index.html"), encoding="utf-8", errors="replace").read()
    if 'http-equiv="refresh"' in _html or 'name="robots" content="noindex' in _html: continue
    _rel = os.path.relpath(_dir, OUT).replace(os.sep, "/")
    _urls.append("/" if _rel == "." else f"/{_rel}/")
_today = __import__("datetime").date.today().isoformat()
open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>https://theimbalance.net{u}</loc><lastmod>{_today}</lastmod></url>\n" for u in sorted(_urls))
    + "</urlset>\n")
open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write("User-agent: *\nAllow: /\n\nSitemap: https://theimbalance.net/sitemap.xml\n")
print("sitemap:", len(_urls), "pages")
