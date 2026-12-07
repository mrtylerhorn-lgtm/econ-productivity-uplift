"""Assemble theimbalance.net into a folder (default: dist/).

  /                 about page: Ty's bio, his work, contact (written here)
  /china/           the essay, from site/imbalance/china/index.html, with the site bar added
  /productivity/    the tracker, from site/index.html (run tools/build.py first), restyled red

Usage: python3 tools/site.py [outdir]
"""
import json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "dist")
SITE = "https://theimbalance.net"
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600;8..60,700&family=Inter:wght@400;500;600&display=swap">'

def bar(active):
    items = [("/", "About"), ("/blog/", "Blog"), ("/productivity/", "Productivity"), ("https://practicedojo.net/", "Practice Dojo")]
    links = "".join(f'<a href="{h}"{" class=ib-about" if h == "/" else ""}{" aria-current=page" if h == active else ""}>{t}</a>' for h, t in items)
    return ('<style>.ib-bar{font:500 14px/1.2 Inter,system-ui,sans-serif;background:#fff;border-bottom:1px solid #d7dadd;'
            'display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;padding:10px max(16px,env(safe-area-inset-left,0px))}'
            '.ib-bar b{font:700 17px/1 "Source Serif 4",Georgia,serif;color:#e3120b;margin-right:auto;text-decoration:none}'
            '.ib-bar a{color:#15181c;text-decoration:none;padding:6px 0}.ib-bar a[aria-current]{box-shadow:inset 0 -2px #e3120b}'
            '.ib-bar a:focus-visible{outline:2px solid #e3120b;outline-offset:2px}'
            '@media (max-width:600px){.ib-bar{gap:6px 14px}.ib-about{display:none}.ib-bar b{font-size:16px}}'
            '@media (prefers-color-scheme:dark){.ib-bar{background:#111315;border-color:#2c3135}.ib-bar a{color:#eceef0}}</style>'
            f'<nav class="ib-bar" aria-label="Site"><b><a href="/" style="color:inherit;padding:0">The Imbalance</a></b>{links}</nav>')

def after_body(doc, snippet):
    m = re.search(r"<body[^>]*>", doc)
    return doc[:m.end()] + snippet + doc[m.end():] if m else snippet + doc

os.makedirs(os.path.join(OUT, "china"), exist_ok=True)
os.makedirs(os.path.join(OUT, "productivity"), exist_ok=True)
os.makedirs(os.path.join(OUT, "pears"), exist_ok=True)
os.makedirs(os.path.join(OUT, "blog"), exist_ok=True)
import shutil
shutil.copytree(os.path.join(ROOT, "site", "imbalance", "assets"), os.path.join(OUT, "assets"), dirs_exist_ok=True)

# ---- essay ----
essay = open(os.path.join(ROOT, "site", "imbalance", "china", "index.html"), encoding="utf-8").read()
essay = essay.replace('content="https://theimbalance.net/"', 'content="https://theimbalance.net/china/"')
essay = after_body(essay, bar("/blog/"))
open(os.path.join(OUT, "china", "index.html"), "w", encoding="utf-8").write(essay)

# ---- tracker ----
page = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
red = '<style>:root{--accent:light-dark(#c8100a,#ff6b5e)}</style><p style="max-width:1040px;margin:0 auto;padding:0 16px 40px;font:400 .84rem/1.5 Inter,system-ui,sans-serif;color:#6b7178">Built by Tyler Horn with Claude. Claude writes the weekly summary; every number is computed from official data by fixed rules.</p>'
tracker = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1">'
           '<meta name="description" content="Is AI lifting U.S. productivity? A tracker that tests the latest data every week, by Tyler Horn.">'
           '<meta property="og:site_name" content="The Imbalance"><meta property="og:title" content="Is AI lifting U.S. productivity?">'
           f'<meta property="og:url" content="{SITE}/productivity/"><meta name="theme-color" content="#e3120b">'
           f'</head><body>{bar("/productivity/")}{page}{red}</body></html>')
tracker = tracker.replace("<title>Econ Productivity Uplift</title>", "<title>AI and productivity · The Imbalance</title>").replace("<b>Econ Productivity Uplift</b>", "<b>AI and productivity</b>")
open(os.path.join(OUT, "productivity", "index.html"), "w", encoding="utf-8").write(tracker)


# ---- Pears (from site/imbalance/pears/pears.txt, Ty's Stolen Pears post of Apr 29, 2026) ----
raw = open(os.path.join(ROOT, "site", "imbalance", "pears", "pears.txt"), encoding="utf-8").read().strip().split("\n")
paras = [x.strip() for x in raw if x.strip()]
parts = []
for x in paras:
    e = html.escape(x, quote=False)
    if x.startswith("Preface:"):
        parts.append(f'<p class="pre"><i>{e}</i></p>')
    elif x.startswith("\u201c") and len(x) > 120:
        parts.append(f"<blockquote>{e}</blockquote>")
    elif x.startswith("*"):
        parts.append(f'<p class="fn">{e}</p>')
    else:
        parts.append(f"<p>{e}</p>")
pears = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pears · The Imbalance</title>
<meta name="description" content="Even granting solutions to standard alignment problems, there is another residual failure mode: pear theft.">
<meta name="author" content="Tyler Horn, with Claude"><meta property="og:site_name" content="The Imbalance"><meta property="og:type" content="article">
<meta property="og:title" content="Pears"><meta property="og:url" content="{SITE}/pears/">
<link rel="canonical" href="https://stolenpears.substack.com/p/stolen-pears">
<meta name="theme-color" content="#e3120b">{FONTS}
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#111315);--ink:light-dark(#15181c,#eceef0);--muted:light-dark(#5b6168,#a9b0b7);--line:light-dark(#d7dadd,#2c3135);--red:light-dark(#e3120b,#ff6b5e)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:19px/1.65 "Source Serif 4",Georgia,serif;overflow-x:clip}}
article{{max-width:680px;margin:0 auto;padding:clamp(28px,6vw,64px) max(18px,env(safe-area-inset-left,0px)) 64px}}
.tab{{display:inline-block;background:var(--red);color:#fff;font:600 13px/1 Inter,system-ui,sans-serif;padding:6px 10px}}
h1{{font-size:clamp(2.6rem,8vw,3.6rem);line-height:1.02;margin:14px 0 6px}}
.by{{font:500 .9rem/1.4 Inter,system-ui,sans-serif;color:var(--muted);margin:0 0 28px}}
.by a{{color:var(--red)}}
p{{margin:0 0 1.05em}}
.pre{{color:var(--muted);border-left:3px solid var(--red);padding-left:14px}}
blockquote{{margin:1.4em 0;padding:0 0 0 18px;border-left:3px solid var(--line);font-style:italic}}
.fn{{font-size:.85em;color:var(--muted);border-top:1px solid var(--line);padding-top:12px;margin-top:2em}}
.end{{font:500 .9rem/1.5 Inter,system-ui,sans-serif;color:var(--muted);margin-top:28px}}
.end a{{color:var(--red)}}
</style></head><body>
{bar("/blog/")}
<article>
<span class="tab">Stolen Pears</span>
<h1>Pears</h1>
<p class="by">By Tyler Horn, written with Claude · April 29, 2026 · first published on <a href="https://stolenpears.substack.com/p/stolen-pears">Stolen Pears</a></p>
{"".join(parts)}
<p class="end">Subscribe to <a href="https://stolenpears.substack.com/">Stolen Pears</a> for the next essay.</p>
</article></body></html>'''
open(os.path.join(OUT, "pears", "index.html"), "w", encoding="utf-8").write(pears)


# ---- blog index ----
POSTS = [  # newest first
    ("/china/", "China's surplus starts at home", "China doesn't run a surplus because it is winning at trade. It runs one because its own people can't afford what they make."),
    ("/pears/", "Pears", "Even if we solve alignment, Augustine's pear theft points to another way it fails: a mind that knows the good and chooses against it."),
]
items_html = "".join(f'<li><a href="{h}"><h2>{html.escape(t)}</h2><p>{html.escape(d)}</p><p class="cr">Tyler Horn with Claude</p></a></li>' for h, t, d in POSTS)
blog = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blog · The Imbalance</title>
<meta name="description" content="Essays by Tyler Horn on trade, productivity, philosophy, economics and AI.">
<meta property="og:site_name" content="The Imbalance"><meta property="og:url" content="{SITE}/blog/"><meta name="theme-color" content="#e3120b">{FONTS}
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#111315);--ink:light-dark(#15181c,#eceef0);--muted:light-dark(#5b6168,#a9b0b7);--line:light-dark(#d7dadd,#2c3135);--red:light-dark(#e3120b,#ff6b5e)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Source Serif 4",Georgia,serif;overflow-x:clip}}
main{{max-width:760px;margin:0 auto;padding:clamp(28px,6vw,64px) max(18px,env(safe-area-inset-left,0px)) 64px}}
.tab{{display:inline-block;background:var(--red);color:#fff;font:600 13px/1 Inter,system-ui,sans-serif;padding:6px 10px}}
h1{{font-size:clamp(2.4rem,7vw,3.4rem);line-height:1.05;margin:14px 0 24px}}
ul{{list-style:none;margin:0;padding:0;border-top:3px solid var(--ink)}}
li a{{display:block;padding:18px 0;border-bottom:1px solid var(--line);color:inherit;text-decoration:none}}
li a:hover h2,li a:focus-visible h2{{color:var(--red)}}
li h2{{font-size:1.5rem;line-height:1.15;margin:0 0 6px}}
li p{{margin:0;color:var(--muted)}}li p.cr{{font:500 .8rem/1.4 Inter,system-ui,sans-serif;margin-top:6px}}
.sub{{margin-top:24px;font:500 .9rem/1.5 Inter,system-ui,sans-serif;color:var(--muted)}}.sub a{{color:var(--red)}}
</style></head><body>
{bar("/blog/")}
<main><span class="tab">The Imbalance</span><h1>Blog</h1><ul>{items_html}</ul>
<p class="sub">Every piece here is written with Claude: I bring the argument and edit; Claude researches and drafts.</p>
<p class="sub">Philosophy essays also go out on <a href="https://stolenpears.substack.com/">Stolen Pears</a>.</p></main></body></html>'''
open(os.path.join(OUT, "blog", "index.html"), "w", encoding="utf-8").write(blog)

# ---- about (front page) ----
facts = json.load(open(os.path.join(ROOT, "data", "facts.json")))
ed = json.load(open(os.path.join(ROOT, "data", "editorial.json")))["copy"]
verdict = html.escape(facts["verdict"])
headline = html.escape(ed.get("headline", ""))
about = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tyler Horn · The Imbalance</title>
<meta name="description" content="Tyler Horn, economics teacher in Tokyo, writing with Claude on trade, productivity, philosophy, economics and AI.">
<meta name="author" content="Tyler Horn"><meta property="og:site_name" content="The Imbalance">
<meta property="og:title" content="Tyler Horn · The Imbalance"><meta property="og:url" content="{SITE}/"><meta property="og:image" content="{SITE}/assets/tyler.jpg">
<meta name="theme-color" content="#e3120b">{FONTS}
<style>
/* VOICE a newspaper's author page: plain, exact, a little warm
   IDEA the red-tab leader page the essay already uses, turned into a masthead for one writer
   PICTURE the two pieces of work as front-page panels, the tracker's live verdict in large type
   COLOUR white, ink, the essay's red #e3120b as the one accent
   TYPE Source Serif 4 for names and figures, Inter for labels and links; one column to 760px */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#111315);--ink:light-dark(#15181c,#eceef0);--muted:light-dark(#5b6168,#a9b0b7);--line:light-dark(#d7dadd,#2c3135);--red:light-dark(#e3120b,#ff6b5e)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Source Serif 4",Georgia,serif;overflow-x:clip}}
main{{max-width:760px;margin:0 auto;padding:clamp(28px,6vw,64px) max(18px,env(safe-area-inset-left,0px)) 64px}}
.tab{{display:inline-block;background:var(--red);color:#fff;font:600 13px/1 Inter,system-ui,sans-serif;padding:6px 10px}}
h1{{font-size:clamp(2.4rem,7vw,3.4rem);line-height:1.05;margin:14px 0 6px}}
.who{{display:flex;align-items:center;gap:clamp(16px,4vw,28px);margin-bottom:26px}}.who img{{width:clamp(104px,24vw,168px);height:auto;aspect-ratio:1;border-radius:50%;object-fit:cover;flex:none;box-shadow:0 0 0 4px var(--bg),0 0 0 5px var(--line)}}.who .role{{margin:0}}
.role{{font:500 1rem/1.4 Inter,system-ui,sans-serif;color:var(--muted);margin:0 0 26px}}
.bio p{{margin:0 0 14px;max-width:62ch}}.hire{{font:600 1rem/1.5 Inter,system-ui,sans-serif;border-left:3px solid var(--red);padding:2px 0 2px 12px}}.hire a{{white-space:nowrap}}.bio a{{color:var(--red)}}
h2{{font:600 .85rem/1 Inter,system-ui,sans-serif;color:var(--muted);margin:44px 0 12px;padding-top:12px;border-top:3px solid var(--ink)}}
.work{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}}
.card{{display:grid;gap:8px;align-content:start;border:1px solid var(--line);border-top:4px solid var(--red);padding:16px 18px 18px;color:inherit;text-decoration:none}}
.card:hover,.card:focus-visible{{border-color:var(--red);outline:none}}
.card .k{{font:600 .78rem/1.2 Inter,system-ui,sans-serif;color:var(--red)}}
.card h3{{margin:0;font-size:1.35rem;line-height:1.15}}
.card p{{margin:0;font-size:.98rem;color:var(--muted)}}
.card .v{{font-weight:700;font-size:2rem;line-height:1;color:var(--ink)}}
.card .go{{font:600 .9rem/1 Inter,system-ui,sans-serif;color:var(--red);margin-top:4px}}
.contact a{{font:600 1.15rem/1.4 Inter,system-ui,sans-serif;color:var(--red)}}
.contact p{{margin:0 0 8px}}
footer{{margin-top:48px;font:400 .82rem/1.5 Inter,system-ui,sans-serif;color:var(--muted)}}
@media (max-width:600px){{.work{{grid-template-columns:1fr}}}}
</style></head><body>
{bar("/")}
<main>
<div class="who"><img src="/assets/tyler.jpg" alt="Tyler Horn" width="640" height="640"><div>
<span class="tab">The Imbalance</span>
<h1>Tyler Horn</h1>
<p class="role">Economics teacher in Tokyo</p></div></div>
<section class="bio">
<p>I've taught economics for almost 20 years. Here I write with Claude on trade, productivity, philosophy, economics and AI. I also built <a href="https://practicedojo.net/">Practice Dojo</a>.</p>
<p class="hire">Open to professional opportunities: <a href="mailto:tyler@theimbalance.net">tyler@theimbalance.net</a></p>
</section>
<h2>Work</h2>
<div class="work">
<a class="card" href="/productivity/"><span class="k">Live tracker · updated weekly</span><h3>Is AI lifting U.S. productivity?</h3><span class="v">{verdict}.</span><p>{headline}</p><span class="go">See the evidence →</span></a>
<a class="card" href="/china/"><span class="k">Essay</span><h3>China's surplus starts at home</h3><p>China doesn't run a surplus because it is winning at trade. It runs one because its own people can't afford what they make.</p><span class="go">Read the essay →</span></a>
<a class="card" href="/pears/"><span class="k">Essay · Stolen Pears</span><h3>Pears</h3><p>Even if we solve alignment, Augustine's pear theft points to another way it fails: a mind that knows the good and chooses against it.</p><span class="go">Read the essay →</span></a>
</div>
<h2>Contact</h2>
<div class="contact">
<p>For jobs, teaching, writing and speaking:</p>
<p><a href="mailto:tyler@theimbalance.net">tyler@theimbalance.net</a></p>
</div>
<footer>© Tyler Horn. Everything here is written and built with Claude. Tracker data come from BLS, BEA, the Federal Reserve and FRED.</footer>
</main></body></html>'''
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(about)
print("assembled", OUT, sorted(os.listdir(OUT)))
