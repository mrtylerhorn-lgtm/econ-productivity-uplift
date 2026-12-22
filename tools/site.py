"""Assemble theimbalance.net into a folder (default: dist/).

  /                 front page, featured writing, data snapshots and games
  /data/            tools directory and country links
  /about/           profile and contact
  /blog/            essays index
  /china/           essay (site/imbalance/china/index.html), wrapped in the site header and footer
  /inconsideratio/  essay (site/imbalance/inconsideratio/body.html)
  /pears/           essay (site/imbalance/pears/pears.txt)
  /china-spillover/ post (site/imbalance/spillover/body.html)
  /japan-poor-country/ essay (site/imbalance/japan-poor/body.html)
  /games/           Hornsoft: the Hornsoft game catalog
  /productivity/    the tracker (site/index.html; run tools/build.py first), wrapped in the shared header and footer

Usage: python3 tools/site.py [outdir]
"""
import json, os, re, sys, html, shutil, hashlib
from pathlib import Path
import publication as pub
import essay_charts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "dist")
SITE = "https://theimbalance.net"
EMAIL = "tyler@theimbalance.net"
esc = lambda s: html.escape(str(s), quote=True)
# Links to Tyler's Substack, Stolen Pears. Set to False to hide every one of them.
SHOW_STOLEN_PEARS = True
STOLEN_PEARS = "https://stolenpears.substack.com/"

LETTER = STOLEN_PEARS if SHOW_STOLEN_PEARS else ""
def asset(name, content):
    filename = name.replace(".", "-"+hashlib.sha256(content).hexdigest()[:12]+".")
    path = Path(OUT)/"assets"/filename
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(content)
    return "/assets/"+filename
CHART_SHEET = asset("essay-charts.css", (Path(ROOT)/"site/essay-charts.css").read_bytes())
CHART_JS = asset("essay-charts.js", (Path(ROOT)/"site/essay-charts.js").read_bytes())
CHART_ASSETS = (f'<link rel="stylesheet" href="{CHART_SHEET}">'
                f'<script defer src="{CHART_JS}"></script>')
SHEET = asset("publication.css",(Path(ROOT)/"site/publication.css").read_bytes())
FONTS = (f'<link rel="stylesheet" href="{SHEET}">'
         '<noscript><style>@media(max-width:900px){#im-nav:not(.im-expanded){display:flex}}</style></noscript>'
         '<link rel="preload" href="/assets/fonts/serif-normal.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="/assets/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>'
         '<script defer src="@@im-script@@"></script>')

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
def header(active):
    return pub.nav(active,LETTER)

def footer():
    return pub.footer(LETTER)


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
    cover = pub.COVERS.get(path)
    picture = (pub.PRINTS[cover]+".webp") if cover else {
        "/":"tokyo-print.webp","/china-surplus/":"cargo.webp","/blog/":"tokyo-print.webp","/games/":"bannerfall-scene.webp"
    }.get(path,"tyler.jpg")
    card = "summary_large_image" if picture.endswith("webp") else "summary"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta name="author" content="Tyler Horn"><meta property="og:site_name" content="The Imbalance">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/assets/{picture}"><meta name="twitter:card" content="{card}">
{"" if 'rel="canonical"' in extra_head else f'<link rel="canonical" href="{SITE}{path}">'}
{ICONS}
{FONTS}{extra_head}
<style>{BASE_CSS}</style></head><body>
{header(active)}
{body}
{footer()}
</body></html>"""

# ---------- essay body and charts ----------
ART_CSS = """<style>
.art{max-width:690px;margin:0 auto;padding:clamp(34px,6vw,72px) max(18px,env(safe-area-inset-left,0px)) 64px}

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
    text = re.sub(r"<(svg|script|style)\b[^>]*>.*?</\1>", "", html_text, flags=re.S)
    words = len(re.sub(r"<[^>]+>", " ", text).split())
    return f"{max(1, round(words / 230))} min read"

minutes = {}
def article_head(path, body_html):
    minutes[path] = reading_time(body_html)
    _,_,title,dek,day,_ = next(p for p in POSTS if p[0]==path)
    return (f'<header class="press im-width im-story"><div><span class="press-tag">{esc(pub.topic(path))}</span>'
            f'<h1>{esc(title)}</h1><p>{esc(dek)}</p><div class="press-meta">{esc(day)} · {minutes[path]}</div>'
            '<div class="press-meta">Argued by Tyler Horn · Written by Claude</div></div>'
            f'{pub.cover(path,True)}</header>')
def article(kicker, title, dek, date, body_html, coda):
    path=next(post[0] for post in POSTS if post[2]==title)
    return (ART_CSS + article_head(path,body_html)
            + f'<main class="art"><article><div class="body">{body_html}</div></article>{coda}</main>')


def first_dropcap(body_html, skip_class="pre"):
    m = re.search(r'<p(?![^>]*class="' + skip_class + r'")>', body_html)
    return body_html[:m.start()] + '<p class="dc">' + body_html[m.end():] if m else body_html

os.makedirs(OUT, exist_ok=True)
for d in ("china", "productivity", "pears", "blog", "japan", "china-spillover", "inconsideratio", "cycle-clock", "japan-poor-country","data","about"):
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
essay = essay.replace("<title>The Imbalance</title>", "<title>China’s surplus starts at home · The Imbalance</title>"
    '<link rel="canonical" href="https://theimbalance.net/china/"><meta property="og:image" content="https://theimbalance.net/assets/factories.webp">',1)
essay = essay.replace('property="og:title" content="The Imbalance"', 'property="og:title" content="China’s surplus starts at home"')
essay = essay.replace('name="twitter:card" content="summary"', 'name="twitter:card" content="summary_large_image"')
essay = re.sub(r'<link [^>]*fonts\.google[^>]*>', '',essay)
essay = essay.replace("</head>", ICONS + FONTS + CHINA_INK + "</head>", 1)
essay = re.sub(r'<span class="tab".*?<p class="ghint">','<p class="ghint">',essay,count=1,flags=re.S)
essay = essay.replace("<main>",article_head("/china/",essay.split("<main>",1)[1].split("</main>",1)[0])+'<main>',1)
essay = before_body_end(after_body(essay, header("/blog/")), footer())
open(os.path.join(OUT, "china", "index.html"), "w", encoding="utf-8").write(essay)

# ---------- tracker ----------
tpage = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
tracker = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           '<title>Is AI raising U.S. productivity? · Tyler Horn</title>'
           '<meta name="description" content="Whether U.S. productivity growth is up and whether any of it can be attributed to AI, tracked with official data, growth accounting and published research.">'
           '<meta property="og:site_name" content="The Imbalance"><meta property="og:title" content="Is AI raising U.S. productivity?">'
           f'<meta property="og:url" content="{SITE}/productivity/"><meta property="og:image" content="{SITE}/assets/tyler.jpg"><link rel="canonical" href="{SITE}/productivity/">'
           f'<meta name="author" content="Tyler Horn">{ICONS}{FONTS}'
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
for post in POSTS:
    path=post[0]
    location=Path(OUT)/path.strip("/")/"index.html"
    doc=location.read_text()
    location.write_text(doc.replace('<footer class="im-foot">',pub.related(POSTS,path,minutes)+'<footer class="im-foot">',1))
blog_body = pub.library(POSTS,minutes,True)
(Path(OUT)/"blog/index.html").write_text(page("Essays · The Imbalance",
    "Tyler Horn on Japan, trade, economics and artificial intelligence.", "/blog/",blog_body,"/blog/"))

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


games_body = pub.gallery(GAMES,GAME_SCENES,True)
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
    # A retained page needs the current navigation bundle too. Old hashed URLs expire.
    html_live = re.sub(r"/assets/publication-[a-f0-9]+[.]css", SHEET,html_live)
    html_live = re.sub(r"/assets/publication-[a-f0-9]+[.]js", "@@im-script@@",html_live)
    open(os.path.join(OUT, path.strip("/"), "index.html"), "w", encoding="utf-8").write(html_live)
    print(f"::warning::{path} kept the live copy because its source failed")
try:
    jp_body, jp_asof = japan.render(JP)
    jp_body = jp_body.replace('The Big Economies · <a href="/g20/" style="color:inherit">overview</a> · 日本経済',
                              '<a href="/g20/">The Big Economies</a> / <a href="/g20/jpn/">Japan</a> / 日本経済',1)
    open(os.path.join(OUT, "japan", "index.html"), "w", encoding="utf-8").write(
        page("Japan in depth · The Big Economies · Tyler Horn", "Japan's economy on one page: growth, jobs, wages, prices, the Bank of Japan and markets, refreshed daily from official sources. Inspired by Jason's Econvitals.",
             "/japan/", jp_body, "/japan/"))
except Exception as e:
    print("Japan page failed:", repr(e)); keep_live("/japan/")

# ---------- international dashboards ----------
import g20, vitals
G20 = json.load(open(os.path.join(ROOT, "data", "g20.json")))
# Stop on broken dashboard generation. Deploying only the overview would orphan the country links.
economies = vitals.payload(G20,JP)
home_countries = economies["countries"]
for path, title, desc, body, assets in vitals.pages(G20, JP, OUT, data=economies):
    os.makedirs(os.path.join(OUT, path.strip("/")), exist_ok=True)
    doc = page(title, desc, path, body, path if path=='/g20/inflation/' else '/g20/', extra_head=assets)
    open(os.path.join(OUT, path.strip("/"), "index.html"), "w", encoding="utf-8").write(doc)
for code, record in G20["countries"].items():
    if code in vitals.COUNTRIES:
        continue
    path, title, desc, body = g20.redirect_page(code, record[0])
    os.makedirs(os.path.join(OUT, path.strip("/")), exist_ok=True)
    open(os.path.join(OUT, path.strip("/"), "index.html"), "w", encoding="utf-8").write(page(title,desc,path,body,"/g20/"))

# The inflation page is generated from the same country items as the overview.
os.makedirs(os.path.join(OUT, "g20", "fertility"),exist_ok=True)
open(os.path.join(OUT, "g20", "fertility", "index.html"), "w", encoding="utf-8").write(
    page("Fertility · The Big Economies · Tyler Horn", "Fertility in ten economies and the EU.",
         "/g20/fertility/", '<meta http-equiv="refresh" content="0; url=/g20/#population">'
         '<script>location.replace("/g20/#population")</script><main class="wrap">'
         '<p><a href="/g20/#population">See the population reference in The Big Economies.</a></p></main>', "/g20/"))

# ---------- market cycle clock (built weekly by its own repo; the deploy clones it into occ/) ----------
OCC = os.environ.get("OCC_DIR", os.path.join(ROOT, "occ"))
cj = None
try:
    frag = open(os.path.join(OCC, "output", "cycle_clock.html"), encoding="utf-8").read()
    cj = json.load(open(os.path.join(OCC, "output", "clock.json")))
    if cj.get("model") == "prior-ranks-1":
        assert 'id="instrument"' in frag and cj["latest_month"] in frag, "missing cycle clock or date"
    else:  # Older built editions used global body and heading selectors.
        frag = re.sub(r"<title>.*?</title>", "", frag, flags=re.S)
        frag = frag.replace("\nbody{", "\n.occ{").replace("\nheader{", "\n.occ header{").replace("\nheader p{", "\n.occ header p{").replace("\nfooter{", "\n.occ footer{")
        assert ".occ{" in frag and ".occ header{" in frag, "cycle clock template changed shape"
    open(os.path.join(OUT, "cycle-clock", "index.html"), "w", encoding="utf-8").write(
        page("Market Cycle Clock · Tyler Horn", "Track U.S. growth and inflation pressure month by month since 1973. Compare stock returns, declines and shifts between nine economic zones.",
             "/cycle-clock/", f'<main class="occ">{frag}</main>', "/cycle-clock/"))
except Exception as e:
    cj=None
    print("Cycle clock page failed:", repr(e))
    try: keep_live("/cycle-clock/")
    except Exception as e2:
        raise RuntimeError("No publishable cycle clock. Keep the last deployment.") from e2

# ---------- trade ----------
import surplus
trade = surplus.build()
trade_css = asset("surplus.css",(Path(ROOT)/"site/surplus.css").read_bytes())
trade_js = asset("surplus.js",(Path(ROOT)/"site/surplus.js").read_bytes())
trade_dir = Path(OUT)/surplus.PATH.strip("/")
trade_dir.mkdir(exist_ok=True)
(trade_dir/"index.html").write_text(page(surplus.TITLE+" · The Imbalance",
    surplus.DESC, surplus.PATH, surplus.render(trade), surplus.PATH,
    f'<link rel="stylesheet" href="{trade_css}"><script defer src="{trade_js}"></script>'))

# ---------- front page ----------
facts = json.load(open(os.path.join(ROOT, "data", "facts.json")))
oph = json.load(open(os.path.join(ROOT,"data","data.json")))["series"]["oph"]
def tools(full=False):
    return pub.dashboards(facts,oph,home_countries,cj,surplus.preview(trade),full)

home_body = ('<main class="press im-width press-home">'+pub.headline(POSTS[0],minutes,True)+tools()
             +pub.library(POSTS,minutes)+pub.gallery(GAMES,GAME_SCENES)+pub.about(LETTER)+'</main>')
(Path(OUT)/"index.html").write_text(page("The Imbalance · Tyler Horn",
    "Essays, interactive economic data and browser games by Tyler Horn, an economics teacher in Tokyo.", "/",home_body,"/"))
(Path(OUT)/"data/index.html").write_text(page("Data tools · The Imbalance",
    "Explore Is AI raising U.S. productivity?, the market cycle, China’s trade surplus and economic indicators for ten major economies.", "/data/",
    '<main class="press im-width press-data">'+tools(True)+pub.directory(home_countries)+'</main>',"/data/"))
(Path(OUT)/"about/index.html").write_text(page("About Tyler Horn · The Imbalance",
    "Teaching, writing, research and contact information for Tokyo economics teacher Tyler Horn.",
    "/about/",pub.about(LETTER,True),"/about/"))
search_rows=pub.search_catalog(POSTS,GAMES,{c:r["name"] for c,r in home_countries.items()},LETTER)
assert all(isinstance(value,str) for row in search_rows for value in row)
script=(Path(ROOT)/"site/publication.js").read_text().replace("/*catalog*/[]",json.dumps(search_rows,ensure_ascii=False))
script_url=asset("publication.js",script.encode())
print("assembled", OUT, sorted(os.listdir(OUT)))


# ---------- 404: served by the Worker for any address that doesn't exist (wrangler.jsonc not_found_handling) ----------
open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(page("Page not found · Tyler Horn", "This page doesn't exist.", "/404.html",
    '<main class="wrap" style="padding-top:clamp(48px,10vw,120px);padding-bottom:clamp(48px,10vw,120px)"><span class="k">404</span><h1>Page not found</h1>'
    '<p>That address doesn\'t exist, or has moved.</p><p><a href="/">Home</a> · <a href="/blog/">Essays</a> · <a href="/productivity/">Productivity &amp; AI</a> · '
    '<a href="/g20/">The Big Economies</a> · <a href="/cycle-clock/">Market Cycle Clock</a></p></main>', "").replace('<link rel="canonical" href="https://theimbalance.net/404.html">\n', ""))

# ---------- sitemap.xml and robots.txt, for search engines: every real page, redirects left out ----------
_urls = []
for _dir, _subs, _files in os.walk(OUT):
    _subs[:] = sorted(d for d in _subs if not d.startswith(("_", ".")))
    if "index.html" not in _files: continue
    _html = open(os.path.join(_dir, "index.html"), encoding="utf-8", errors="replace").read()
    if 'http-equiv="refresh"' in _html or 'name="robots" content="noindex' in _html: continue
    _rel = os.path.relpath(_dir, OUT).replace(os.sep, "/")
    url="/" if _rel == "." else f"/{_rel}/"
    canonical=re.search(r'<link\b[^>]*rel=["\']canonical["\'][^>]*href=["\']([^"\']+)',_html,re.I)
    if canonical and canonical[1].rstrip("/")!=(SITE+url).rstrip("/"):
        continue
    _urls.append(url)
for file in [Path(OUT)/"404.html", *Path(OUT).rglob("index.html")]:
    content=file.read_text()
    if "@@im-script@@" in content:
        if re.search(r"<!--\s*chart:",content):
            content = essay_charts.expand(content).replace("</head>", CHART_ASSETS+"</head>",1)
        file.write_text(content.replace("@@im-script@@",script_url))
for destination,_,_ in pub.DATA:
    if not (Path(OUT)/destination.strip("/")/"index.html").is_file():
        raise RuntimeError("Missing dashboard "+destination)
open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>https://theimbalance.net{u}</loc></url>\n" for u in sorted(_urls))
    + "</urlset>\n")
open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write("User-agent: *\nAllow: /\n\nSitemap: https://theimbalance.net/sitemap.xml\n")
print("sitemap:", len(_urls), "pages")
