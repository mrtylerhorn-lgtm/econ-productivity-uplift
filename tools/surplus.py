"""Same-period comparisons for the China surplus dashboard. Money in USD billions."""
from datetime import datetime
import json
from pathlib import Path
from html import escape
from surplus_customs import annual_url

ROOT = Path(__file__).resolve().parents[1]
PATH = '/china-surplus/'
TITLE = 'China Surplus Tracker'
DESC = 'Track China’s trade surplus by product and partner, strip out gold, chips and energy, and compare volumes and the current account.'
TABS = {'overview':'Overview','adjustments':'Adjustments','products':'Products',
        'partners':'Partners','volumes':'Volumes & prices','account':'Current account'}


def read(name):
    return json.loads((ROOT/'data'/(name+'.json')).read_text())


def stamp(k):
    return datetime.strptime(k,'%Y-%m').strftime('%b %Y')


def last_year(k):
    return str(int(k[:4])-1)+k[4:]


def months(k):
    return [f'{k[:4]}-{i:02d}' for i in range(1,int(k[5:])+1)]


def pair(rows):
    return [round(sum(col),8) for col in zip(*rows)]


def net(row):
    return row[0]-row[1]


def gold_pair(g, period, cumulative):
    """Both flows from the same monthly reports. Never mix annual and monthly vintages."""
    needed = months(period) if cumulative else [period]
    if not all(k in g['monthly'] for k in needed):return None,None
    rows = [g['monthly'][k] for k in needed]
    return [sum(r[t] for r in rows)/1e9 for t in ('exports','imports')], 'monthly sum' if cumulative else 'monthly'


def details(src,field,kind,period,gold=None):
    r = src[field][period].copy()
    if kind=='partners':
        r['total']=r.pop('World')
    elif gold:
        v,how = gold_pair(gold,period,field=='ytd')
        if v is not None:
            r['gold']=v
            r['goldBasis']=how
    return r


def comparisons(source, kind, gold=None):
    result={}
    for field in ('ytd','rows'):
        sections = source[field]
        matches=[k for k in sorted(sections,reverse=True) if last_year(k) in sections]
        result[field]={k:[details(source,field,kind,p,gold) for p in (k,last_year(k))]
                       for k in matches[:12]}
        if not matches:raise ValueError('No annual comparison available for '+kind)
    return result


def rolling(rows):
    keys=sorted(rows)
    return [[keys[i],*pair([rows[k] for k in keys[i-11:i+1]])] for i in range(11,len(keys))]


def volume_series(v):
    # Remove China's contribution from the export index with the CPB base-year weights.
    b=v['baseValuesBillion']
    data=[]
    for (k,x,m,w,px,pm),wx in zip(v['rows'],v['worldExports'],strict=True):
        rest=(wx*b['worldX']-x*b['x'])/(b['worldX']-b['x'])
        data.append((k,x,m,rest,px,pm))
    means=[v/12 for v in pair([r[1:] for r in data if r[0][:4]=='2019'])]
    avg=[[r[0],*[v/3 for v in pair([s[1:] for s in data[i-2:i+1]])]]
         for i,r in enumerate(data) if i>=2]
    return [[r[0],*[round((a/b-1)*100,4) for base in (means,avg[i-12][1:])
                   for a,b in zip(r[1:],base)]] for i,r in enumerate(avg)
            if r[0]>='2017-01' and i>=12]


def shocks(v):
    """Compare two equal six-year windows before the financial crisis and after 2019."""
    b=v['baseValuesBillion']
    def values(y):
        rows=[(r[1],r[2],w) for r,w in zip(v['rows'],v['worldExports'],strict=True) if r[0].startswith(str(y))]
        if len(rows)!=12:raise ValueError('Incomplete CPB calendar year')
        return [n/12 for n in pair(rows)]
    def compare(start,end):
        x,m,w=values(start)
        x1,m1,w1=values(end)
        ratio=b['x']/b['worldX']
        if w1/w-1<.02:raise ValueError('Small denominator for export contribution')
        return [100*(x1/x-1),100*(m1/m-1),100*(w1/w-1),100*ratio*x/w,100*ratio*(x1-x)/(w1-w)]
    return [compare(2001,2007),compare(2019,2025)]


def geography(a):
    output=[]
    for k,t in sorted(a['ytd'].items()):
        if not k.endswith('-12') or k<'2018-12': continue
        us=net(t['United States'])
        output.append([k[:4],us,net(t['World'])-us])
    return output


def accounts(bop,ttm):
    series=[]
    names=['goods','services','primary','secondary','current','travel','transport']
    by_month={k:x-m for k,x,m in ttm}
    keys=sorted(bop['rows'])
    for i,q in enumerate(keys):
        end=f'{q[:4]}-{int(q[-1])*3:02}'
        if end not in by_month or i<3:continue
        rows=[bop['rows'][t] for t in keys[i-3:i+1]]
        vals=pair([[r[n] for n in names] for r in rows])
        if abs(sum(vals[:4])-vals[4])>.5:raise ValueError('Current account does not reconcile')
        series.append([q,round(by_month[end],4),*vals])
    return series


def build():
    c,p,a,v,g,b=map(read,['surplus_customs','china_products','partners','volume','gold','bop'])
    ttm=rolling(c['rows'])
    annual=[]
    for y,row in sorted(c['structural'].items()):
        if int(y)!=1992+len(annual):raise ValueError("Gap in annual trade")
        core=sum(net(row[n]) for n in '5678')
        annual.append([y,core-net(row['68']),core+net(row['9']),net(row['TOTAL']),*c['gdp'][y]])
    ac=accounts(b,ttm)
    products=comparisons(p,'products',g)
    history={}
    for k in sorted(p['rows'])[-40:]:
        row=details(p,'rows','products',k,g)
        history[k]={n:r for n,r in row.items() if n in ('total','manufactures','chips','gold','32','33','34','28','68')}
    data={'months':[[k,*c['rows'][k]] for k in sorted(c['rows'])],'ttm':ttm,'annual':annual,
          'through':c['through'],'products':products,'history':history,
          'partners':comparisons(a,'partners'),'geography':geography(a),
          'shocks':shocks(v),'base':v['base'],'volumes':volume_series(v),'account':ac,
          'prelim':b['rows'][ac[-1][0]]['preliminary'],
          'goldEnd':max(g['monthly']),'chipEnd':max(p['chipUrls']),
          'latestProducts':max(p['ytd']),'latestPartners':max(a['ytd']),
          'source':{'customs':c['sources'][max(c['rows'])],'gdp':c['gdpUrl'],'comtrade':annual_url(annual[-1][0]),
                    'bulletin':c['sources'][c['through']],'products':p['urls'],
                    'partners':a['urls'],'links':p['chipUrls'],'extraChip':p.get('chipYtdExportUrls',{}),'gold':g['urls'],
                    'volume':v['url'],'bop':b['source'],'flash':b.get('preliminary_source'),
                    'derived':a.get('derivedYtd',{})}}
    return data


def preview(data):
    rows=data['ttm']
    k,x,m=rows[-1]
    vals=[x-m for _,x,m in rows]
    lo,hi=min(vals),max(vals)
    coords=' '.join(f'{4+136*i/(len(vals)-1):.2f},{64-(v-lo)*55/max(hi-lo,.01):.2f}' for i,v in enumerate(vals))
    svg=f'''<svg viewBox="0 0 146 72" role="img" aria-label="China’s goods surplus, rolling 12 months since 2017">
    <polyline points="{coords}" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" fill="none"/>
    <circle cx="140" cy="{coords.split(',')[-1]}" r="4" fill="currentColor"/></svg>'''
    return f'${(x-m)/1000:.2f}T','Goods surplus','12 months to '+stamp(k),svg


def render(d):
    nav=''.join(f'<a href="#{k}" data-tab="{k}">{t}</a>' for k,t in TABS.items())
    encoded=json.dumps(d,separators=(',',':'),allow_nan=False,ensure_ascii=False).replace('<',r'\u003c')
    v,_,label,_=preview(d)
    latest=d['months'][-1]
    return f'''<main id="surplus" class="im-width">
    <header class="cs-heading"><a href="/data/">Data tools</a><h1>China’s trade surplus</h1>
    <p>What China sells, what it buys and how much of the gap comes from manufacturing.</p></header>
    <nav class="cs-tabs" aria-label="Trade measures">{nav}</nav>
    <section id="cs-view" aria-label="Trade data"><h2>{escape(label)} · {v}</h2>
    <p>China exported ${latest[1]:,.2f} billion and imported ${latest[2]:,.2f} billion in {stamp(latest[0])}.</p>
    <noscript>Enable JavaScript to compare series, adjust the surplus and download the data.</noscript></section>
    <details id="cs-method"><summary>Sources, definitions and latest periods</summary><div></div></details>
    <div class="cs-more"><span>Related essays</span><a href="/china-spillover/">When a Richer China Makes Everyone Else Poorer ↗︎</a><a href="/china/">China’s Surplus Starts at Home ↗︎</a></div>
    </main><script type="application/json" id="cs-series">{encoded}</script>'''

