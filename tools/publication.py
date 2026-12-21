"""The Imbalance's shared navigation, essay archive and economic previews.
Generate HTML and charts at build time using the snapshots served by the tools.
"""
import html
from datetime import datetime

esc = lambda s: html.escape(str(s), quote=True)
MAIL = 'tyler@theimbalance.net'
DOJO = 'https://practicedojo.net/'
DATA = [
    ('/productivity/', 'AI Productivity', 'How fast is U.S. output per hour growing? Compare earlier periods, industries and real pay.'),
    ('/g20/', 'The Big Economies', 'Compare growth, prices, jobs and markets across ten countries and the EU.'),
    ('/cycle-clock/', 'Market Cycle Clock', 'Follow U.S. growth and inflation pressure and see how stocks performed after similar readings.'),
    ('/china-surplus/', 'China Surplus Tracker', 'Compare trade in goods, manufacturing and the current account. See how gold, chips and energy change the picture.'),
    ('/g20/inflation/', 'Global Inflation', 'Compare inflation across countries, look inside the price index and check policy rates.'),
    ('/japan/', 'Japan in depth', 'Inspect Japanese wages, domestic demand, prices, trade and Bank of Japan data.'),
]
TOPICS = {'/japan-poor-country/':'Japan', '/china-spillover/':'Trade', '/china/':'Trade',
          '/pears/':'AI & philosophy', '/inconsideratio/':'AI & philosophy'}
COVERS = {'/japan-poor-country/':'tokyo', '/china-spillover/':'ship','/china/':'factory',
          '/inconsideratio/':'arm', '/pears/':'pears'}
PRINTS = {'tokyo':'tokyo-print','ship':'cargo','factory':'factories','arm':'robot','pears':'pears'}
DEKS = {
    '/japan-poor-country/': 'Tokyo has spotless trains, safe streets and remarkably low salaries. How did Poland catch up with Japan?',
    '/pears/': 'What can Augustine’s theft of a few pears tell us about AI alignment?',
}
MARK = '''<svg aria-hidden="true" width="44" height="42" viewBox="0 0 46 44">
<path fill="currentColor" d="M22 23 12 41h22zM1 24l42-12 1.5 5-42 12z"/>
<circle cx="12" cy="11.5" r="8" fill="#ed4824"/></svg>'''
ICONS = {
    'next':'M3 12h17m-7-7 7 7-7 7','outside':'M5 19 19 5M6 5h13v13',
    'down':'m5 9 7 7 7-7','menu':'M2 7h20M2 16h20','close':'M4 4l16 16M20 4 4 20',
    'search':'M16 16l5.5 5.5M18 10.4a7.6 7.6 0 1 1-15.2 0 7.6 7.6 0 0 1 15.2 0Z',
    'mail':'M2 5h20v14H2zM2 5l10 8L22 5','up':'M12 21V3M5 10l7-7 7 7'
}
def icon(which='next'):
    return f'<svg class="im-icon" aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[which]}"/></svg>'

def link(url, name, extra='', css=''):
    return f'<a class="{css}" href="{esc(url)}">{esc(name)}{icon(extra) if extra else ""}</a>'

def logo():
    return '<a href="/" aria-label="The Imbalance, home" class="im-logo">'+MARK+'<span>The Imbalance</span></a>'

def nav(active, letter):
    def a(key,label):
        current = ' aria-current="page"' if key==active else ''
        return f'<a href="{key}"{current}>{label}</a>'
    tools = ''.join(link(h,t) for h,t,_ in DATA)
    sel = ' class="selected"' if active=='/data/' or active in [h for h,_,_ in DATA] else ''
    return f'''<a class="im-skip" href="#im-content">Skip to content</a>
<header class="im-head" id="im-top"><div class="im-width">
{logo()}
<button aria-label="Main menu" id="im-toggle" aria-controls="im-nav" aria-expanded="false" hidden>{icon("menu")}{icon("close")}</button>
<nav aria-label="Main" id="im-nav">
{a('/blog/','Essays')}
<div id="im-data"{sel}>{a('/data/','Data tools')}
<button type="button" aria-expanded="false" aria-controls="im-links" aria-label="Data tools menu" hidden>{icon('down')}</button>
<div id="im-links" hidden>{tools}{link('/data/','All data tools','next')}</div></div>
{a('/games/','Games')}{a('/about/','About')}
{link(letter,'Newsletter','outside','im-letter') if letter else ''}
</nav>
<div class="im-actions">
<button aria-label="Search the site" title="Search" id="im-open" hidden>{icon("search")}</button>
{link(letter,'Newsletter','outside','im-letter') if letter else ''}
</div></div></header><div id="im-content" tabindex="-1"></div>'''

def footer(letter):
    return f'''<footer class="im-foot"><div class="im-width"><div class="im-fnav">
<div>{logo()}<p>Economics, technology and games<br>by Tyler Horn in Tokyo.</p></div>
<div><b>Explore</b>{link('/blog/','Essays')}{link('/data/','Data tools')}{link('/games/','Hornsoft games')}{link('/about/','About Tyler')}</div>
<div><b>Elsewhere</b>{link(DOJO,'Practice Dojo','outside')}{link(letter,'Stolen Pears','outside') if letter else ''}{link('mailto:'+MAIL,'Email Tyler','outside')}</div>
<a href="#im-top" class="im-back" aria-label="Back to top">{icon('up')}</a></div>
<div class="im-copy"><span>© {datetime.now().year} Tyler Horn</span><span>Built with help from Claude and Codex</span></div></div></footer>'''

def cover(path,primary=False):
    slug = COVERS.get(path)
    if not slug:
        return ''
    load = 'fetchpriority="high"' if primary else 'loading="lazy"'
    return f'<img class="press-art" {load} alt="" width="760" height="480" src="/assets/{PRINTS[slug]}.webp">'

def topic(path):
    return TOPICS.get(path,'Essay')

def meta(post,minutes):
    path,_,_,_,day,_ = post
    if ',' in day:
        day=day[:3]+day[day.index(' '):]
    return f'<div class="press-meta">{esc(day)}<span>·</span>{minutes[path]}</div>'

def headline(post,minutes,lead=False):
    path,cat,title,dek,day,_ = post
    tag = 'h1' if lead else 'h2'
    category = f'<span class="press-tag">{esc(topic(path))}</span>'
    if lead:
        category = '<span class="press-tag press-featured">Latest essay</span><span class="press-sep"></span>'+category
    btn = f'<span class="press-read">Read essay {icon()}</span>' if lead else ''
    return f'''<a class="{"press-lead" if lead else "press-row"}" href="{path}">
    {cover(path,lead)}<div class="press-copy"><div class="press-type">{category}</div>
    <{tag}>{esc(title)}</{tag}><p>{esc(DEKS.get(path,dek))}</p>
    <div class="press-bottom">{btn}{meta(post,minutes)}</div></div></a>'''

def library(posts,minutes,full=False):
    items = ''.join(headline(p,minutes) for p in (posts if full else posts[1:]))
    if full:
        tabs = ''.join(f'<button type="button" aria-pressed="false">{esc(c)}</button>' for c in dict.fromkeys(topic(p[0]) for p in posts))
        return f'''<main class="press im-width press-archive"><div class="press-top"><h1>Essays</h1>
        <div class="press-filter" role="group" aria-label="Essay topic" hidden><button type="button" aria-pressed="true">All</button>{tabs}</div></div>
        <div class="press-list">{items}</div></main>'''
    return f'''<section class="press-writing"><div class="press-section"><h2>More essays</h2>{link('/blog/','All essays','next')}</div>
    <div class="press-list">{items}</div></section>'''

def related(posts,path,minutes):
    i=next(i for i,p in enumerate(posts) if p[0]==path)
    p=posts[(i+1)%len(posts)]
    return f'''<aside class="press im-width press-next"><div class="press-section"><h2>Read next</h2>
    {link('/blog/','All essays','next')}</div>{headline(p,minutes)}</aside>'''

def game_link(gid):
    if gid=='tokyo-beat-parade':
        return '/games/tokyo-beat-parade/'
    if gid in ('ironline','saltfront','bannerfall'):
        return '/games/saltfront#'+gid
    return '/games/'+gid

def gallery(games,scenes,full=False):
    tiles=[]
    for gid, title, genre, blurb in games:
        if not full and gid not in ('tokyo-beat-parade','cistern','bell','city'):
            continue
        src,x=scenes.get(gid,(f'/games/assets/{gid}-cover-v1.webp',50))
        load='eager' if full and len(tiles)<4 else 'lazy'
        style='strategy' if 'strategy' in genre else 'sim' if 'sim' in genre or gid=='city' else 'adventure' if 'adventure' in genre.lower() else 'arcade'
        tiles.append(f'''<a class="press-game" href="{game_link(gid)}" data-genre="{style}">
        <div><img alt="" loading="{load}" width="480" height="640" src="{src}" style="object-position:{x}% center"></div>
        <span class="press-tag">{esc(genre)}</span><h2>{esc(title)} {icon("outside")}</h2>
        {f'<p>{esc(blurb)}</p>' if full else ''}</a>''')
    grid='<div class="press-grid">'+''.join(tiles)+'</div>'
    if full:
        filters=''.join(f'<button type="button" data-filter="{k}" aria-pressed="{str(k=="all").lower()}">{v}</button>' for k,v in (
            ('all','All games'),('arcade','Arcade'),('adventure','Adventure'),('sim','Simulation'),('strategy','Strategy')))
        return f'''<main class="press im-width press-catalog"><div class="press-top"><div><h1>Hornsoft</h1><p>{len(games)} free browser games</p></div>
        <div class="press-filter" role="group" aria-label="Game genre" hidden>{filters}</div></div>{grid}</main>'''
    return f'''<section class="press-games"><div class="press-section"><h2>Hornsoft games</h2>{link('/games/','All games','next')}</div>{grid}</section>'''

def preview_ai(facts,series):
    from productivity import read_series, START, path
    data=read_series(series)
    points=path(data,START,max(data))
    ref=facts['baseline']
    trend=[100*((1+ref/100)**(n/4)-1) for n in range(len(points))]
    low,high=min(*points,*trend),max(*points,*trend)
    def xy(values):
        return ' '.join(f'{4+i*136/(len(values)-1):.2f},{67-(v-low)*58/max(high-low,.001):.2f}' for i,v in enumerate(values))
    coords=xy(points)
    chart=f'''<svg viewBox="0 0 146 72" role="img" aria-label="Output per hour since Q4 2023. The dashed line shows the 2004–19 trend.">
    <defs><linearGradient id="press-area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".22"/><stop offset="1" stop-color="currentColor" stop-opacity=".02"/></linearGradient></defs>
    <polygon points="4,69 {coords} 140,69" fill="url(#press-area)"/>
    <polyline points="{xy(trend)}" fill="none" stroke="var(--im-faint)" stroke-dasharray="4 4" stroke-width="1.6"/>
    <polyline points="{coords}" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round"/>
    <circle cx="140" cy="{coords.split(',')[-1]}" r="4" fill="currentColor"/></svg>'''
    return f"{facts['pace']:.2f}%",'U.S. output per hour','Annual growth · Q4 2023 – '+facts['latest'],chart

def preview_world(countries):
    series={c:v['items']['gdp']['data'] for c,v in countries.items() if c!='EU'}
    if len(series)!=10:
        raise ValueError('Expected ten economies')
    periods=set.intersection(*(set(s) for s in series.values()))
    if not periods:
        return '10','Major economies','Compare GDP, jobs and prices',''
    p=max(periods)
    ranked=sorted([(s[p],countries[c]['name']) for c,s in series.items()])
    lo,hi=min(0,ranked[0][0]),max(0,ranked[-1][0])
    def y(n):return 68-(n-lo)*62/max(.001,hi-lo)
    bars=[]
    for i,(v,name) in enumerate(ranked):
        bars.append(f'<rect x="{i*14+4}" width="10" y="{min(y(0),y(v)):.2f}" height="{abs(y(v)-y(0)):.2f}" fill="currentColor" opacity="{.5+i*.05:.2f}"><title>{esc(name)} {v:.1f}%</title></rect>')
    chart=f'''<svg viewBox="0 0 146 72" role="img" aria-label="Real GDP growth across the ten economies, lowest to highest">{''.join(bars)}
    <path d="M2 {y(0)}h141" stroke="var(--im-rule)"/></svg>'''
    v,c=ranked[-1]
    label=c+' leads in GDP growth' if v>ranked[-2][0] else 'Highest GDP growth'
    return f'{v:.1f}%',label,f'Real GDP · Year to {p[-2:]} {p[:4]}',chart

def preview_clock(d):
    if not d:
        return '9 zones','Growth and inflation','Explore market history',''
    z=d['current']['z']
    rects=[]
    for j in range(3):
        for i in range(3):
            k=f'{2-j}{i}'
            rects.append(f'<rect x="{i*32+3}" y="{j*24+2}" width="29" height="21" fill="currentColor" opacity="{1 if z==k else (.14 if j!=1 else .24)}"/>')
    chart=f'''<svg viewBox="0 0 99 74" aria-hidden="true">{''.join(rects)}</svg>'''
    latest=datetime.strptime(d['latest_month'],'%Y-%m').strftime('%b %Y')
    stats=d['outcomes']['all']['12'][z]
    mean=stats.get('mean')
    caption=f'Stocks averaged {mean:+.1f}% over the next year' if mean is not None and stats.get('spells',0)>=10 else 'U.S. cycle zone'
    return d['zones'][z]['name'],caption,latest+' · U.S. cycle zone',chart

def dashboards(facts,series,countries,clock,surplus_reading,full=False):
    html=''
    for i,(v,caption,period,chart) in enumerate((preview_ai(facts,series),preview_world(countries),preview_clock(clock),surplus_reading)):
        href,title,desc=DATA[i]
        html+=f'''<a class="press-tool pt{i}" href="{href}"><div class="press-tt"><h3>{title}</h3>{icon()}</div>
        <div class="press-reading"><div><strong>{esc(v)}</strong><span>{esc(caption)}</span></div>{chart}</div>
        <div class="press-stamp">{esc(period)}</div>{f'<p>{desc}</p>' if full else ''}</a>'''
    title='<div class="press-top"><h1>Data tools</h1></div>' if full else '<div class="press-section"><h2>Economic dashboards</h2>'+link('/data/','All data tools','next')+'</div>'
    return f'<section class="press-tools">{title}<div class="press-shelf">{html}</div></section>'

def directory(countries):
    shortcuts=''.join(f'<a href="/g20/{c.lower()}/">{esc(row["name"])} {icon()}</a>' for c,row in countries.items())
    extras=''.join(f'<a href="{u}"><h3>{n} {icon()}</h3><p>{d}</p></a>' for u,n,d in DATA[4:])
    return f'''<section><div class="press-section"><h2>Country dashboards</h2>{link('/g20/?compare=gdp','Compare economies','next')}</div>
    <div class="press-country">{shortcuts}</div></section><section><div class="press-section"><h2>More data</h2></div><div class="press-extra">{extras}</div></section>'''

def about(letter,full=False):
    if not full:
        return f'''<aside class="press-by" id="contact"><img src="/assets/tyler.jpg" loading="lazy" width="96" height="96" alt="">
        <div><h2>Tyler Horn</h2><p>I teach economics in Tokyo and built {link(DOJO,"Practice Dojo")} for students preparing for AP exams.</p></div>
        {link('/about/','About & contact','next','press-read')}</aside>'''
    return f'''<main class="press im-width press-bio"><div><span class="press-tag">About The Imbalance</span><h1>Tyler Horn</h1>
    <p>I teach economics in Tokyo. I’ve spent nearly twenty years in the classroom, and I built {link(DOJO,"Practice Dojo")} for students preparing for AP exams.</p>
    <p>The Imbalance is where I write about economics and technology, build {link('/data/','tools for exploring the data')} and publish {link('/games/','browser games')} under the Hornsoft name.</p>
    {f'<p>You can also read my work on {link(letter,"Stolen Pears")}, my Substack newsletter.</p>' if letter else ''}
    <h2 id="contact">Work with me</h2><p>I’m open to teaching, writing, speaking and research opportunities.</p>{link("mailto:"+MAIL,MAIL,"next","press-read")}</div>
    <img src="/assets/tyler.jpg" width="640" height="640" alt="Tyler Horn"></main>'''

def search_catalog(posts,games,names,letter):
    rows=[(t,h,'Data tools',d) for h,t,d in DATA]
    rows.extend((t,h,'Essay',topic(h)+' '+d) for h,k,t,d,_,_ in posts)
    rows.extend((s,game_link(g),'Game',k+' '+b) for g,s,k,b in games)
    rows.extend((name,f'/g20/{c.lower()}/','Economy',c+' GDP growth prices inflation labor jobs policy') for c,name in names.items())
    rows.extend([('Compare economies','/g20/?compare=gdp','Data tools','GDP countries'),
                 ('About Tyler Horn','/about/','About','Tokyo work with me contact email'),
                 ('Practice Dojo',DOJO,'Teaching','AP exams classroom')])
    if letter:
        rows.append(('Stolen Pears',letter,'Newsletter','Substack subscribe'))
    return rows

