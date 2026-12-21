(() => {
'use strict';
const $ = id=>document.getElementById(id), $$ = query=>Array.from(document.querySelectorAll(query));
const D=JSON.parse($('vdata').textContent), countries=D.countries, code=D.code;
const codes=Object.keys(D.names),ten=codes.filter(c=>c!=='EU'), headings=D.columns, tabs=Object.keys(D.tabs);
const scr=$('screen'), params=new URLSearchParams(location.search);
const esc=v=>String(v??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const short={USA:'US',GBR:'UK',EU:'EU'}, path=c=>'/g20/'+(c?c.toLowerCase()+'/':'');
const months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const get=(c,k)=>countries[c]?.items[k], period=s=>s?Object.keys(s.data).at(-1):null;
const tick=p=>12*Number(p.slice(0,4))+(p[5]==='Q'?3*Number(p[6]):Number(p.slice(5,7)))-1;
const stamp=(p,compact=false)=>!p?'—':p[5]==='Q'?p.slice(5)+' '+p.slice(0,4):months[+p.slice(5,7)-1]+' '+(p.length>7?(+p.slice(8))+(compact?' ’'+p.slice(2,4):', '+p.slice(0,4)):p.slice(0,4));
const when=(item,p,mini=false)=>stamp(p===period(item)&&item.stamp?item.stamp:p,mini);
function shift(p,n){
  const q=p[5]==='Q',b=q?4:12,m=+p.slice(0,4)*b+Number(p.slice(q?6:5))-1+n;
  return Math.floor(m/b)+'-'+(q?'Q'+(m%b+1):String(m%b+1).padStart(2,'0'));
}
function num(v,d=1,signed=false){
  if(v==null||!Number.isFinite(v)) return '—';
  const a=(Math.abs(v)+1.e-10).toFixed(d);
  return (+a&&v<0?'−':+a&&signed?'+':'')+a;
}
const val=(t,p=period(t))=>t?.data[p]??null;
const unit=u=>u==='index'?'':u==='pp'?' pp':u;
const print=(s,v)=>v==null?'—':num(v,s.digits,s.unit==='k')+unit(s.unit);
const yearAgo=(s,p)=>shift(p,s.freq==='Q'?-4:-12);
const diff=(s,p)=>val(s,yearAgo(s,p))==null||val(s,p)==null?null:val(s,p)-val(s,yearAgo(s,p));

const media=matchMedia('(prefers-color-scheme:dark)');
const palette=()=>media.matches?['#87c9de','#ff947c','#c1adf6','#e4bc62','#75d2a3']:['#165c78','#b43822','#7052a0','#976218','#187657'];
const ink=k=>['cpi','core','energy','food','deflator','serv'].includes(k)?1:['policy','y10','debt','credit','house','dsr','stocks','fx','reer'].includes(k)?2:['unemp','earn','emp','part','jobs','realw','youth'].includes(k)?4:0;
const icon=(name)=>`<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${{
  export:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',compare:'M3 19h18M3 14l6-8 5 6 7-9M3 7l6 6 5-5 7 7',link:'M10 14l4-4M9 7l3-3a5 5 0 0 1 7 7l-3 3m-1 3-3 3a5 5 0 1 1-7-7l3-3',copy:'M8 8h12v13H8ZM4 17V4h12',back:'M5 12h15m-9-6-6 6 6 6',menu:'M3 6H21M3 12H21M3 18H21',arrow:'M3 12h17M14 6l6 6-6 6',grid:'M3 4h18v16H3ZM3 10h18M3 15h18M10 4v16',search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0ZM15 15l6 6',close:'M5 5l14 14M19 5 5 19'
}[name]}"/></svg>`;
function flag(c){
  // Tiny inline country markers keep the table's text aligned across platforms.
  const rect=(x,y,w,h,f)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"/>`;
  const disc=(x,y,r,f)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${f}"/>`;
  const star=(x,y,r)=>`<polygon fill="#ffdc4c" points="${Array.from({length:10},(_,i)=>[x+r*Math.sin(i*Math.PI/5)*(i%2?.4:1),y-r*Math.cos(i*Math.PI/5)*(i%2?.4:1)].join(',')).join(' ')}"/>`;
  const fill=f=>rect(0,0,30,20,f),red='#d32535',blue='#193b7b';
  const shapes={
    USA:fill('white')+Array.from({length:7},(_,i)=>rect(0,i*40/13,30,20/13,'#bb283d')).join('')+rect(0,0,13,10.76,blue)+Array.from({length:20},(_,i)=>disc(1.5+(i%5)*2.45,1.7+Math.floor(i/5)*2.35,.56,'white')).join(''),
    CHN:fill('#df2c22')+star(5.2,5.6,3.4)+[[10,2],[12,4.3],[12,7.2],[10,9.5]].map(([x,y])=>star(x,y,1.05)).join(''),
    DEU:fill('#efb718')+rect(0,0,30,13.33,'#cf2929')+rect(0,0,30,6.67,'#191919'),
    JPN:fill('white')+disc(15,10,6,'#c5173b'),IND:fill('white')+rect(0,0,30,6.67,'#ed902c')+rect(0,13.33,30,6.67,'#288437')+disc(15,10,2.8,blue)+disc(15,10,2,'white')+disc(15,10,1.1,blue),
    GBR:fill('#153575')+'<path d="M0 0L30 20M30 0L0 20" stroke="white" stroke-width="5"/><path d="M0 0L30 20M30 0L0 20" stroke="#ce2939" stroke-width="1.7"/>'+rect(0,6.5,30,7,'white')+rect(11.5,0,7,20,'white')+rect(0,8,30,4,red)+rect(13,0,4,20,red),
    FRA:fill('white')+rect(0,0,10,20,blue)+rect(20,0,10,20,red),ITA:fill('white')+rect(0,0,10,20,'#198458')+rect(20,0,10,20,red),
    CAN:fill('white')+rect(0,0,7.5,20,red)+rect(22.5,0,7.5,20,red)+'<path fill="#dc2136" d="M15 2l1.8 4 1.6-1-.8 4 3-1-.8 2.3 1.2.6-4 3 .5 1.5-2.1-.4v3h-.8v-3l-2.1.4.5-1.5-4-3 1.2-.6-.8-2.3 3 1-.8-4 1.6 1z"/>',
    BRA:fill('#15854c')+'<path d="M2 10L15 2L28 10L15 18Z" fill="#fdd33e"/>'+disc(15,10,4.8,blue)+'<path d="M10.4 9Q15 8 19.2 12" fill="none" stroke="white" stroke-width="1"/>',
    EU:fill('#143f92')+Array.from({length:12},(_,i)=>star(15+6.6*Math.sin(Math.PI*i/6),10-6.6*Math.cos(Math.PI*i/6),1.15)).join('')
  };
  return `<svg class="flag" viewBox="0 0 30 20" aria-hidden="true">${shapes[c]}</svg>`;
}
const flags=Object.fromEntries(codes.map(c=>[c,flag(c)]));
const flagName=c=>flags[c]+`<span>${esc(D.names[c])}</span>`;
const paired=(list,key)=>list.map(c=>[c,get(c,key)]).filter(([_,s])=>s);
let topic=tabs[+params.get('tab')]||tabs[0],mode=params.get('sync')==='1'?'same':'latest';
let sort=params.get('sort')||'',descending=params.get('dir')!=='asc',metric=params.get('compare'),range=[1,3,5].includes(+params.get('years'))?+params.get('years'):3;
if(params.get('years')==='0')range=0;
if(sort!=='name'&&!D.tabs[topic].includes(sort))sort='';
let picked=[],messageTimer;
function tell(text){
  clearTimeout(messageTimer);$('notice').textContent=text;
  messageTimer=setTimeout(()=>$('notice').textContent='',3300);
}
function pushQuery(obj,replace=false){
  const u=new URL(location.href);u.search='';if(!code)u.hash='';
  for(const [k,v] of Object.entries(obj))if(v!==''&&v!=null)u.searchParams.set(k,v);
  if(u.href!==location.href)history[replace?'replaceState':'pushState']({},'',u);
}
function csv(name,rows){
  const text=rows.map(row=>row.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n');
  const url=URL.createObjectURL(new Blob(['\ufeff',text+'\r\n'],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function exportData(rows,name,key){
  csv('the-imbalance-'+name,[
    ['Economy','Code','Measure','Definition','Period','Value','Unit','Source','URL','Status','Last verified'],
    ...rows.flatMap(([c,s])=>Object.entries(s.data).map(([p,v])=>[areaName(c,key||Object.keys(countries[c].items).find(k=>get(c,k)===s)),c,s.label,s.note,p===period(s)&&s.stamp?s.stamp:p,v,s.unit,s.source,s.url,s.status,s.verified]))
  ]);
}
function miniature(s,p,k){
  if(!s||!p)return '';
  const size=s.freq==='M'?24:8, arr=Array.from({length:size},(_,i)=>val(s,shift(p,i-size+1)));
  const vs=arr.filter(x=>x!=null);
  if(vs.length<2)return '';
  const min=Math.min(...vs),max=Math.max(...vs),y=n=>max===min?11:19-16*(n-min)/(max-min),x=i=>2+48*i/(size-1);
  let d='';
  arr.forEach((v,i)=>{if(v!=null)d+=(i&&arr[i-1]!=null?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)});
  return `<svg class="tiny c${ink(k)}" viewBox="0 0 53 22" aria-hidden="true"><path d="${d}" stroke="currentColor" stroke-width="1.45" stroke-linejoin="round" stroke-linecap="round" fill="none"/><circle cx="50" cy="${y(val(s,p))}" r="2" fill="currentColor"/></svg>`;
}
const banner=()=>{
 const lag=Date.now()-Date.parse(D.checked)>3*864e5;
 return `<div class="level kicker"><span class="rubric">${code?'<a href="/g20/">The Big Economies</a>':'World economy'}<i></i>${code?'Country dashboard':'Daily dashboard'}</span><span class="checked ${lag?'expired':''}">${lag?'Update overdue · ':''}Checked ${stamp(D.checked)}</span></div>`+
 (D.flagged?`<p class="caution">${D.flagged} retained ${D.flagged===1?'series uses':'series use'} an earlier download. Source details show the last check.</p>`:'');
};
const button=(id,iconName,text,cls='')=>`<button type="button" id="${id}" class="box ${cls}">${icon(iconName)}${text}</button>`;
// Exact period keys keep monthly, quarterly and provisional daily readings distinct.
const observed=(s,p)=>!!s&&(!p||(s.freq===(p[5]==='Q'?'Q':'M')&&val(s,p)!=null&&s.stamp?.slice(0,7)!==p));
function toCompare(k,cc,through){
  if(through===undefined&&D.inflation&&k==='cpi')through=Object.keys(D.inflation.median).at(-1);
  const list=through?cc.filter(c=>observed(get(c,k),through)):cc;
  return `/g20/?compare=${k}&amp;countries=${list.join(',')}${through?'&amp;through='+through:''}`;
}
function compareUrl(c,k,through=null){
  const peers=[...new Set([c,'USA','JPN','DEU','CHN','GBR',...ten])];
  return toCompare(k,peers.filter(x=>code||observed(get(x,k),through)).slice(0,3),through);
}
const byCountry=()=>`<select id="goCountry" aria-label="Open a country dashboard"><option value="">Choose economy</option>${codes.map(c=>`<option value="${c}" ${code===c?'selected':''}>${esc(D.names[c])}</option>`).join('')}</select>`;
const foot=()=>`<div class="end"><p>Inspired by Jason Furman’s <a href="https://econvitals.org/">Econvitals</a>. Compiled independently from public data. <a href="https://github.com/mrtylerhorn-lgtm/econ-productivity-uplift/blob/main/tools/vitals.py">Calculations ↗︎</a></p><a href="#vitals">Back to top ↑</a></div>`;
const empty=(c,k)=>c==='EU'&&k==='realrate'?'EU inflation and the euro-area policy rate cover different economies.':c==='BRA'&&k==='y10'?'Brazil’s TJLP is a lending rate. See the Brazil dashboard.':c==='IND'&&k==='core'?'No matching core measure in the official releases used here.':c==='USA'&&k==='fx'?'The dollar is the base currency.':'No recent comparable series available.';
const tags=s=>`${s.late?'<span class="old" title="Older observation">Older</span>':''}${s.status==='cached'?'<span class="old">Cached</span>':''}`;
function common(pairs,key){
  const economies=pairs.filter(([c])=>c!=='EU').map(([,s])=>s);
  if(!economies.length||new Set(economies.map(s=>s.freq)).size>1)return null;
  return Object.keys(economies[0].data).reverse().find(p=>economies.every(s=>observed(s,p)&&tick(period(s))-tick(p)<=12))||null;
}
function pickPeriod(c,k){
  const s=get(c,k);
  if(mode!=='same')return period(s);
  const p=common(paired(ten,k),k);
  return observed(s,p)?p:null;
}
function ranked(){
  const list=ten.slice();
  if(sort)list.sort((a,b)=>{
    if(sort==='name') return (descending?-1:1)*D.names[a].localeCompare(D.names[b]);
    const v=c=>val(get(c,sort),pickPeriod(c,sort));
    let x=v(a),y=v(b);
    return x==null?(y==null?0:1):y==null?-1:(x-y)*(descending?-1:1);
  });
  return [...list,'EU'];
}
const saveOverview=()=>pushQuery({years:D.inflation?String(range):'',tab:tabs.indexOf(topic)||'',sync:mode==='same'?1:'',sort,dir:sort&&!descending?'asc':''},true);
function matrix(){
  let keys=D.tabs[topic];
  const list=ranked();
  const head=(k,n,desc)=>`<th scope="col" ${sort===k?'aria-sort="'+(descending?'descending':'ascending')+'"':''}><button data-sort="${k}" title="Sort by ${n} ${desc}"><span>${k==='unemp'?'<span class="long-label">Jobless rate</span><span class="short-label">Jobless</span>':n} <b>${sort===k?(descending?'↓':'↑'):'↕'}</b></span><small>${k==='policy'&&mode==='same'?'Month end':desc}</small></button></th>`;
  const td=(c,k)=>{
    const s=get(c,k), p=pickPeriod(c,k),v=val(s,p);
    if(v==null)return `<td><span class="dash" title="${s?'No observation for the matching period':empty(c,k)}" aria-label="${esc(s?'No observation for the matching period':empty(c,k))}">—</span></td>`;
    const label=print(s,v),date=when(s,p,true),area=areaName(c,k);
    return `<td><a class="mark" href="${compareUrl(c,k,mode==='same'?p:null)}" aria-label="Compare ${esc(area)}, ${esc(s.label)}, ${label}, ${when(s,p)}" title="${esc(area)} · ${esc(s.label)} · ${esc(s.source)} · ${when(s,p)}">${miniature(s,p,k)}<span>${label}<small>${date}${s.status==='cached'?' †':s.late?' *':''}</small></span></a></td>`;
  };
  const contents=`<table class="atlas" aria-label="${topic}, ten economies and the EU"><thead><tr>${head('name','Economy','Open profile')}${keys.map(k=>head(k,...headings[k])).join('')}</tr></thead><tbody>${list.map(c=>
    `<tr class="${c==='EU'?'benchmark':''}"><th scope="row"><a href="${path(c)}">${flagName(c)}${icon('arrow')}</a></th>${keys.map(k=>td(c,k)).join('')}</tr>`).join('')}</tbody></table>`;
  $('matrix').innerHTML=contents;
  const selected=document.querySelector('#tabs button[value="'+tabs.indexOf(topic)+'"]');
  if(selected){
    const bound=$('tabs').getBoundingClientRect(),item=selected.getBoundingClientRect();
    if(item.left<bound.left||item.right>bound.right)$('tabs').scrollLeft+=item.left-bound.left-9;
  }
  $$('#matrix [data-sort]').forEach(b=>b.onclick=()=>{
    descending=sort===b.dataset.sort?!descending:b.dataset.sort!=='name';sort=b.dataset.sort;
    saveOverview();matrix();document.querySelector('[data-sort="'+sort+'"]').focus({preventScroll:true});
  });
  $$('#tabs button').forEach(b=>b.setAttribute('aria-pressed',tabs[b.value]===topic));
  const euro=keys.filter(k=>euroKey(k)&&get('EU',k)).map(k=>({
    policy:'policy rates',y10:'bond yields',stocks:'share prices',reer:'real exchange rates',fx:'the euro',house:'housing',credit:'private debt',debt:'public debt',dsr:'debt service'
  })[k]||headings[k][0]);
  $('tableNote').textContent=[
    mode==='same'?'Each column uses the latest shared period among reporting countries. Mixed frequencies and missing periods stay blank.':'Each cell gives its own observation date.',
    'Select any figure to compare trends.'+(window.innerWidth>1030?' Lines show two years on individual scales.':''),
    euro.length?'The EU row uses euro-area benchmarks for '+new Intl.ListFormat('en').format(euro)+'.':'',
    list.some(c=>keys.some(k=>get(c,k)?.late))?'* Older release.':'',list.some(c=>keys.some(k=>get(c,k)?.status==='cached'))?'† Prior download.':'',
    topic==='Key indicators'?'Core definitions vary. India lacks a matching core measure here. Brazil’s lending rate is excluded from bond yields.':'A dash marks unavailable data.',
    topic==='Activity'?'China reports nominal retail sales. Other economies report volume.':'',
    topic==='Jobs & pay'?'Wage coverage and age groups differ. Mixed monthly and quarterly pay figures cannot be aligned.':'',
  ].filter(Boolean).join(' ');
}
function crossQuestions(){
  return [['gdp','Which economies are growing fastest?'],['cpi','Where is inflation highest?'],['unemp','Where has unemployment risen?'],['policy','Where have rates fallen?']].map(([k,title],j)=>{
    const group=paired(ten,k),p=common(group,k);
    if(!p)return '';
    const entries=group.map(([c,s])=>[c,j>=2?diff(s,p):val(s,p)]).filter(x=>x[1]!=null).sort((a,b)=>j===3?a[1]-b[1]:b[1]-a[1]);
    if(entries.length<2)return '';
    const [a,x]=entries[0],[b,y]=entries[1];
    const message=j<2?`${['USA','GBR'].includes(a)?'The ':''}${D.names[a]} recorded ${num(x)}% and ${['USA','GBR'].includes(b)?'the ':''}${D.names[b]} ${num(y)}%.`:
      `${j===3?'Policy rates fell':'Unemployment rose'} in ${entries.filter(([c,n])=>j===3?n<0:n>0).length} of ${entries.length} economies over the year. ${j===3?x<0?'The biggest decline was':'The smallest rise was':x>0?'The biggest increase was':'The smallest decline was'} in ${['USA','GBR'].includes(a)?'the ':''}${D.names[a]} (${num(x,2,true)} percentage points).`;
    return `<a href="${toCompare(k,[a,b,...entries.slice(2,3).map(e=>e[0])],p)}"><div class="level"><h3>${title}</h3>${icon('arrow')}</div><p>${message}</p><small>${stamp(p)} · ${j===0?'Four-quarter growth':j===1?'Annual inflation':'Yearly change'}</small></a>`;
  }).join('');
}
function guide(){
  return `<details class="guide" id="guide"><summary>How to read the figures</summary><div class="guide-body">
   <p>We track a fixed group of ten large economies. The European Union is a separate benchmark and overlaps with France, Germany and Italy. The EU row uses euro-area benchmarks for interest rates, stocks, exchange rates, housing and debt. Brazil’s administered lending rate (TJLP) appears only on its country page.</p>
   <p>Real GDP compares the same quarter a year apart. The annualized column compounds the latest seasonally adjusted quarterly change four times. Inflation measures consumer prices over 12 months, using harmonised prices for the EU and its members here.</p>
   <p>National core inflation measures use different exclusions. Unemployment in China covers urban areas. India uses weekly employment status, and Brazil reports rolling quarters. Britain’s labor survey dates its three-month window to the middle month.</p>
   <p>Policy rates are monthly endpoints plus the most recent dated reading. The U.S. uses the midpoint of the Fed’s range, China the one-year loan prime rate, and the euro area the ECB deposit rate. Bond yields are monthly readings. National reporting conventions vary.</p>
   <p>“Same period” aligns each indicator to the latest month or quarter shared by the countries that report it, excluding provisional daily policy readings and the EU. It will look back up to one year. For a specific definition and source, select a number or open the country dashboard.</p>
  </div></details>`;
}
function population(){
 return `<details class="guide" id="population"><summary>Population reference · Fertility rates</summary><p>Births per woman, latest available estimates. The UK series covers England and Wales.</p>${D.fertility.map(([c,x,p,s,url])=>`<div class="pop"><a href="${path(c)}">${flagName(c)}</a><b>${num(x,2)}</b><span>${esc(p)}</span><a href="${esc(url)}">${esc(s)} ↗︎</a></div>`).join('')}</details>`;
}

// All search terms and labels stay on the page. Country-specific series can
// link straight to their observation, metadata and historical chart.
function finder(){
 const hint=code?'Find an indicator':'Find an economy or indicator';
 return `<div class="finder" role="search">${icon('search')}
   <input id="findSeries" type="search" role="combobox" aria-label="${hint}" autocomplete="off" spellcheck="false" placeholder="${hint}" aria-autocomplete="list" aria-controls="matches" aria-expanded="false">
   <div id="matches" role="listbox" aria-label="Indicators and economies" hidden></div>
 </div>`;
}
function bindFinder(){
 const field=$('findSeries'),list=$('matches');
 if(!field)return;
 const words=s=>s.toLowerCase().replace(/\./g,'').replace(/[^a-z0-9]+/g,' ').trim();
 const aliases={USA:'us america',GBR:'uk britain',EU:'euro area',DEU:'germany',CHN:'chinese',JPN:'japanese',FRA:'french',CAN:'canadian',BRA:'brazilian',ITA:'italian'};
 const keys={gdp:'gdp gross domestic product growth',ann:'annualized gdp pace',cpi:'cpi inflation consumer prices',cpi3:'cpi inflation 3 month',core:'core cpi inflation',core3:'core cpi inflation 3 month',
  unemp:'jobless unemployment',jobs:'employment growth jobs',policy:'policy rate central bank interest rates',realrate:'real rate interest rates',y10:'bonds 10 year yield interest rates',
  debt:'government public debt',credit:'private debt credit',ca:'current account',reer:'exchange currency',fx:'exchange currency dollar',dsr:'debt service',
  retail:'retail sales',house:'housing property',stocks:'equities stock market',earn:'wages earnings pay',realw:'real wages earnings pay',productivity:'productivity',ip:'industrial production'};
 const index=[];
 const add=(label,where,url,more='',c='')=>index.push({label,where,url,c,terms:words(label+' '+where+' '+more).split(' ')});
 if(!code){
   for(const c of codes)add(D.names[c],'Dashboard',path(c),c+' '+(aliases[c]||''),c);
   add('Global inflation','Dashboard','/g20/inflation/','world prices');
   for(const k of Object.keys(headings)){
     const cc=codes.filter(c=>get(c,k));
     if(cc.length)add(keyLabel(k),'Compare',toCompare(k,cc.slice(0,3)).replaceAll('&amp;','&'),keys[k]||k);
   }
 }
 for(const [c,row] of Object.entries(countries)){
   const items=D.index?.[c]||Object.fromEntries(Object.entries(row.items).map(([k,s])=>[k,s.label]));
   for(const [k,name] of Object.entries(items)){
     const label=areaName(c,k);
     add(name,code?D.sections[get(c,k)?.section]||label:label,(code?'':path(c))+'#series-'+k+'-'+c,[c,D.names[c],aliases[c],keys[k]||k].join(' '),c);
   }
 }
 let pos=-1,results=[];
 function highlight(n){
   pos=n;
   [...list.children].forEach((el,i)=>el.setAttribute('aria-selected',i===n));
   if(n<0){field.removeAttribute('aria-activedescendant');return}
   const el=list.children[n];
   field.setAttribute('aria-activedescendant',el.id);
   el.scrollIntoView({block:'nearest'});
 }
 function close(){
   list.hidden=true;field.setAttribute('aria-expanded','false');highlight(-1);
 }
 function draw(){
   const term=words(field.value),parts=term.split(' ').filter(Boolean);
   if(!term){close();return}
   results=index.filter(r=>parts.every(part=>r.terms.some(t=>t.startsWith(part))));
   // A named series outranks a synonym, e.g. government debt before private credit.
   const score=r=>parts.filter(p=>words(r.label).split(' ').includes(p)).length+(r.where==='Compare'||r.where==='Dashboard'?3:0)+(r.url.includes('#series-debt-')&&parts.includes('debt')?1:0);
   results.sort((a,b)=>score(b)-score(a));
   list.innerHTML=results.length?results.map(({label,where,c},i)=>`<a href="${esc(results[i].url)}" role="option" tabindex="-1" id="match-${i}">${code?'':flags[c]||icon('compare')}<span>${esc(label)}</span><small>${esc(where)}</small></a>`).join(''):'<span role="option" aria-disabled="true">No matches. Try another name.</span>';
   list.scrollTop=0;list.hidden=false;field.setAttribute('aria-expanded','true');
   pos=-1;field.removeAttribute('aria-activedescendant');
 }
 field.addEventListener('input',draw);
 field.addEventListener('focus',draw);
 field.addEventListener('click',()=>{if(list.hidden)draw()});
 field.addEventListener('keydown',e=>{
   if(e.isComposing)return;
   if(e.key==='Escape'){e.preventDefault();close();return}
   if(e.key==='Tab'){close();return}
   if(e.key==='ArrowDown'||e.key==='ArrowUp'){
     e.preventDefault();if(list.hidden)draw();
     if(results.length&&!list.hidden)highlight((pos<0&&e.key==='ArrowUp')?results.length-1:(pos+(e.key==='ArrowDown'?1:-1)+results.length)%results.length);
   }
   if(e.key==='Enter'&&!list.hidden&&results.length){e.preventDefault();list.children[Math.max(pos,0)].click()}
 });
 list.addEventListener('click',e=>{
   const target=e.target.closest('a');if(!target)return;
   close();field.value='';field.blur();

 });
 document.addEventListener('pointerdown',e=>{if(!e.target.closest('.finder'))close()});
 document.addEventListener('focusin',e=>{if(!e.target.closest('.finder'))close()});
}


function overview(){
 scr.innerHTML=banner()+`<div class="level mast"><h1>The Big <em>Economies</em></h1><div class="controls">${byCountry()}<a class="box dark" href="${toCompare('gdp',['USA','CHN','DEU','JPN'])}">${icon('compare')}Compare</a></div></div>
 <div class="tabs" id="tabs" role="group" aria-label="Dashboard topic">${tabs.map((t,i)=>`<button value="${i}">${t}</button>`).join('')}</div>
 <div class="level utility">${finder()}
 <div class="controls"><div class="switch" id="timing"><button value="latest">Latest</button><button value="same">Same period</button></div>
 ${button('saveTable','export','CSV')}</div></div>
 <div id="matrix" class="scroll" tabindex="0"></div>
 <p id="tableNote" class="note"></p>
 <div class="level section-title"><h2>Across the ten economies</h2><a href="/g20/inflation/">Global inflation →</a></div>
 <div class="questions">${crossQuestions()}</div>${guide()}${population()}${foot()}`;
 tableControls();bindFinder();
 if(location.hash==='#population'){$('population').open=true;$('population').scrollIntoView()}
}
function tableControls(){
 const matrixBox=$('matrix');
 matrixBox.addEventListener('focusin',e=>{
   const cell=e.target.closest('th,td');
   if(!cell||cell.cellIndex===0)return;
   const offset=matrixBox.querySelector('th').getBoundingClientRect().right-cell.getBoundingClientRect().left;
   if(offset>0)matrixBox.scrollLeft-=offset;
 });
 $('matrix').setAttribute('aria-label','Economic indicators by country. Scroll horizontally to see more columns.');
 $('matrix').setAttribute('role','region');
 const hint=document.createElement('span');hint.className='scroll-hint';hint.textContent='Swipe →';
 $('saveTable').before(hint);
 const positionHint=()=>{hint.hidden=matrixBox.scrollWidth-matrixBox.clientWidth-matrixBox.scrollLeft<4};
 matrixBox.addEventListener('scroll',positionHint,{passive:true});
 new ResizeObserver(positionHint).observe(matrixBox);

 $('timing').setAttribute('role','group');$('timing').setAttribute('aria-label','Observation dates');
 const refresh=()=>{saveOverview();
  $$('#timing button').forEach(b=>b.setAttribute('aria-pressed',b.value===mode));matrix();positionHint()};
 $$('#tabs button').forEach(b=>b.onclick=()=>{topic=tabs[+b.value];sort='';$('matrix').scrollLeft=0;refresh()});
 $$('#timing button').forEach(b=>b.onclick=()=>{mode=b.value;refresh()});
 $$('#timing button').forEach(b=>b.setAttribute('aria-pressed',b.value===mode));matrix();
 $('saveTable').onclick=()=>{
  const rows=ranked().flatMap(c=>D.tabs[topic].map(k=>{
    const s=get(c,k),p=pickPeriod(c,k);
    return [areaName(c,k),c,s?.label||headings[k][0],p&&s&&p===period(s)&&s.stamp?s.stamp:p,val(s,p),s?.unit,s?.source,s?.url,s?.note];
  }));
  csv('the-big-economies-'+D.checked,[['Economy','Code','Indicator','Observation','Value','Unit','Source','URL','Definition'],...rows]);
 };
 if($('goCountry'))$('goCountry').onchange=e=>{if(e.target.value)location.href=path(e.target.value)};
}

function ranges(){
 return `<div class="switch ranges" role="group" aria-label="Chart time span">${[1,3,5,0].map(n=>`<button value="${n}" aria-pressed="${range===n}">${n?n+'Y':'All'}</button>`).join('')}</div>`;
}
function plotTools(id){
 return `<div class="plot-tools">${[['png','export','PNG'],['copy','copy','Copy chart'],['url','link','Copy link']].map(([op,ic,name])=>`<button data-op="${op}" data-target="${id}">${icon(ic)}${name}</button>`).join('')}</div>`;
}
function bindPlotTools(){
  $$('[data-op]').forEach(b=>b.onclick=async()=>{
    const op=b.dataset.op,el=$(b.dataset.target);
    try{
      if(op==='url'){
        const url=new URL(location.href);
        if(code||D.inflation)url.hash=el.closest('article').id;
        await navigator.clipboard.writeText(url.href);tell('Link copied');
      }else{await VitalsPlot.export(el,op);tell(op==='copy'?'Chart copied':'Chart saved')}
    }catch{
      if(op==='url')window.prompt('Copy this link',location.href.split('#')[0]+(code||D.inflation?'#'+el.closest('article').id:''));
      else if(op==='copy'){try{await VitalsPlot.export(el,'png');tell('Clipboard unavailable. Saved PNG instead.')}catch{tell('Export unavailable in this browser.')}}
      else tell('Export unavailable in this browser.');
    }
  });
}
function paint(id,title,subtitle,lines){
  const el=$(id);if(!el)return;
  VitalsPlot.mount(el,{id,title,subtitle,years:range,lines:lines.map(([name,s,color])=>({name,color:palette()[color],unit:s.unit,digits:s.digits,source:s.source,data:s.data,stamp:s.stamp}))});
}
const euroKey=k=>['policy','r3m','y10','debt','credit','dsr','house','reer','stocks','fx'].includes(k);
const areaName=(c,k)=>c==='EU'&&euroKey(k)?'Euro area':D.names[c];
const source=s=>`<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.source)} ↗︎</a>${s.verified?' · Checked '+stamp(s.verified):''} ${tags(s)}`;
function detailsRow(c,k,s,comparing=false){
 const p=period(s),prev=shift(p,-1),ago=yearAgo(s,p);
 const cmp=!!headings[k]&&!comparing;
 return `<details class="data-item" id="series-${k}-${c}" data-key="${k}"><summary><span>${comparing?flags[c]+esc(areaName(c,k)):esc(s.label)+(c==='EU'&&euroKey(k)?' · Euro area':'')}<small>${when(s,p)}${s.late?' *':''}${s.status==='cached'?' †':''}</small></span>
   <b>${print(s,val(s,p))}</b><span>${print(s,val(s,prev))}</span><span>${print(s,val(s,ago))}</span></summary>
   <div class="inline-note"><p>${esc(s.note)}</p>
   <p>Previous period · ${stamp(prev)} &nbsp; / &nbsp; Year ago · ${stamp(ago)}</p>
   <div class="level"><div>${source(s)}</div>${cmp?`<a href="${compareUrl(c,k)}">Compare economies →</a>`:comparing?`<a href="${path(c)}">Full dashboard →</a>`:''}</div>${comparing?'':`<article class="detail-chart" id="trend-${k}"><div id="history-${k}"></div>${plotTools("history-"+k)}</article>`}</div></details>`;
}
const dataHead=(label,current='Latest')=>`<div class="data-head"><span>${label}</span><span>${current}</span><span>Previous</span><span>Year ago</span></div>`;
function keyLabel(k){
 const [label,duration]=headings[k];
 const more={
   cpi3:'Headline inflation · 3-month pace',core3:'Core inflation · 3-month pace',realrate:'Policy rate less inflation',
   gdp:'Real GDP growth · four quarters',ann:'Real GDP growth · quarterly annualized',cpi:'Consumer inflation',core:'Core inflation',
   unemp:'Unemployment rate',policy:'Policy rate',y10:'10-year bond yield',hh:'Household consumption',gov:'Government consumption',
   inv:'Fixed investment',ip:'Industrial production',mfg:'Manufacturing output',emp:'Employment rate',part:'Labor force participation',
   youth:'Youth unemployment',jobs:'Employment growth',realw:'Real earnings growth',ca:'Current account balance',
   debt:'Government debt',credit:'Private debt',reer:'Real effective exchange rate',fx:'Currency against the U.S. dollar',
   dsr:'Debt service ratio',imports:'Goods imports',exports:'Goods exports',cli:'Leading indicator',house:'Real house prices'
 };
 return more[k]||label+' · '+duration;
}
function compare(){
 const requested=[...new Set((params.get('countries')||'USA,CHN,DEU,JPN').split(',').filter(c=>codes.includes(c)))];
 let through=params.get('through')||'';
 if(!/^\d{4}-(0[1-9]|1[0-2]|Q[1-4])$/.test(through))through='';
 const eligible=c=>observed(get(c,metric),through);
 const defaults=()=>codes.filter(eligible).slice(0,3);
 picked=requested.filter(eligible).slice(0,5);
 if(!picked.length&&(!through||!requested.length))picked=defaults();
 scr.innerHTML=banner()+`<div class="level mast"><h1>Compare <em>economies</em></h1><a class="box" href="/g20/">${icon('grid')}Overview</a></div>
 <div class="compare-title"><label for="measure">Indicator<select id="measure">${Object.keys(headings).filter(k=>paired(codes,k).length).map(k=>`<option value="${k}" ${metric===k?'selected':''}>${esc(keyLabel(k))}</option>`).join('')}</select></label>
 <label for="through">Through<select id="through" aria-describedby="metricNote"></select></label>${ranges()}</div>
 <div class="choose" id="choices" role="group" aria-label="Select up to five economies"></div>
 <div class="level subtitle"><span id="metricNote" aria-live="polite"></span><button id="reset">Reset selection</button></div>
 <div id="legend" class="legend"></div><div id="wideChart"></div>
 <div class="level tools">${plotTools('wideChart')}${button('exportChart','export','CSV')}</div>
 <div class="section-title level"><h2>Underlying figures</h2><span>Expand a row for definitions and sources.</span></div>
 <div id="comparisons"></div><p class="note">Previous means the previous month or quarter. Missing observations stay blank. Rate cutoffs, survey coverage and definitions vary by economy. * Older release. † Previous download.</p>${guide()}${foot()}`;
 function dates(){
   // Offer only exact intersections. A March observation is distinct from Q1.
   const items=(picked.length?picked:codes).map(c=>get(c,metric)).filter(Boolean);
   const periods=items.map(s=>Object.keys(s.data).filter(p=>observed(s,p)));
   const list=picked.length?periods[0].filter(p=>items.every(s=>observed(s,p))):[...new Set(periods.flat())];
   list.sort((a,b)=>tick(b)-tick(a));
   const missing=through&&!list.includes(through);
   $('through').innerHTML='<option value="">Latest</option>'+
      (missing?`<option value="${through}" disabled>${stamp(through)}</option>`:'')+
      list.map(p=>`<option value="${p}">${stamp(p)}</option>`).join('');
   $('through').value=through;
   $('through').disabled=!list.length&&!through;
   return list.length;
 }
 const redraw=(updated=false)=>{
    if(updated)pushQuery({compare:metric,countries:(picked.length?picked:requested).join(','),through,years:range},true);
    const dateCount=dates(),colors=palette();
    const pairs=picked.map(c=>{
      const s=get(c,metric);
      if(!through)return [c,s];
      const data=Object.fromEntries(Object.entries(s.data).filter(([p])=>p<=through&&observed(s,p)));
      return [c,{...s,data,stamp:null,late:false}];
    });
    $('choices').innerHTML=codes.map(c=>{
      const ok=eligible(c),name=areaName(c,metric);
      const title=ok?name:!get(c,metric)?name+' · '+empty(c,metric):`${name} has no matching observation for ${stamp(through)}.`;
      return `<button data-choice="${c}" ${ok?'':'disabled'} aria-pressed="${picked.includes(c)}" aria-label="${esc(title)}" title="${esc(title)}">${flags[c]}${short[c]&&!(c==='EU'&&euroKey(metric))?short[c]:esc(name)}</button>`;
    }).join('');
    $$('#choices button').forEach(b=>b.onclick=()=>{
      const c=b.dataset.choice;
      if(picked.includes(c)){if(picked.length===1){tell('Keep one economy selected.');return}picked=picked.filter(t=>t!==c)}
      else if(picked.length>=5){tell('Remove one economy to add another.');return}
      else picked.push(c);
      redraw(true);document.querySelector('[data-choice="'+c+'"]').focus({preventScroll:true});
    });
    const def=({realrate:'Policy rate less 12-month inflation in the same completed month, in percentage points.',fx:'Yearly change against the U.S. dollar. Positive values indicate appreciation.',reer:'Yearly change in the real trade-weighted exchange rate. Positive values indicate appreciation.',core:'Core definitions differ by country.',unemp:'National survey definitions differ.',policy:through?'Month-end policy rates.':'Monthly endpoints and latest dated observations.',earn:'Wage coverage and frequency vary.',retail:'China reports nominal sales. Other series measure volumes.',gdp:'Change from the same quarter a year ago.',ann:'Growth from the previous quarter, compounded for four quarters.',y10:'Monthly benchmark yields. National reporting conventions vary.',youth:'Ages 15–24, except India where the range is 15–29.',cpi:'Change in consumer prices over 12 months.',cpi3:'Annualized three-month change. Seasonal adjustment is official for the U.S. and Japan and estimated elsewhere.',core3:'Annualized three-month change. Seasonal adjustment is official for the U.S. and Japan and estimated elsewhere.'})[metric]||headings[metric][1]+'.';
    const note=through?`Showing economies with data for ${stamp(through)}.`:dateCount?'Choose up to five economies.':'No shared period. Change your selection to align dates.';
    // Shared ECB rates and the euro exchange rate can be literally identical
    // for several selected countries. Display one line, keep all underlying rows.
    const plotted=[],eur=['DEU','FRA','ITA','EU'];
    for(const [c,s] of pairs){
      const same=['policy','fx'].includes(metric)&&eur.includes(c)&&plotted.find(g=>
        eur.includes(g.codes[0])&&g.s.stamp===s.stamp&&JSON.stringify(g.s.data)===JSON.stringify(s.data));
      if(same){same.codes.push(c);same.name=metric==='policy'?'ECB policy rate':'Euro against USD'}
      else plotted.push({name:areaName(c,metric),codes:[c],s});
    }
    const shared=plotted.find(g=>g.codes.length>1);
    const shareNote=shared?' '+new Intl.ListFormat('en').format(shared.codes.map(c=>areaName(c,metric)))+' share one line.':'';
    $('metricNote').textContent=pairs.length?def+' '+note+shareNote:`No matching readings for ${stamp(through)} in this selection. Choose another date or economy.`;
    $('legend').innerHTML=plotted.map(({name,s},i)=>`<span style="--swatch:${colors[i]}">${esc(name)} <b>${print(s,val(s))}</b><small>${when(s,period(s))}${s.late?' *':''}</small></span>`).join('');
    paint('wideChart',keyLabel(metric),def+shareNote,plotted.map(({name,s},i)=>[name,s,i]));
    $('comparisons').innerHTML=dataHead('Economy',through?'Selected':'Latest')+pairs.map(([c,s])=>detailsRow(c,metric,s,true)).join('');
    $$('.tools button').forEach(b=>b.disabled=!pairs.length);
    $('exportChart').onclick=()=>{
      const start=Math.max(...pairs.map(([,s])=>tick(period(s))))-range*12;
      const rows=pairs.map(([c,s])=>[c,{...s,data:Object.fromEntries(Object.entries(s.data).filter(([p])=>!range||tick(p)>=start))}]);
      exportData(rows,metric+(through?'-'+through:''),metric);
    };
 };
 $('measure').onchange=e=>{
    metric=e.target.value;
    if(through&&!picked.some(eligible)){through='';tell('No matching period for this selection. Showing latest readings.')}
    else if(picked.some(c=>!eligible(c)))tell('Economies missing this measure or date are excluded.');
    picked=picked.filter(eligible);if(!picked.length)picked=defaults();redraw(true);
 };
 $('through').onchange=e=>{
    through=e.target.value;
    picked=(picked.length?picked:requested).filter(eligible).slice(0,5);
    if(!picked.length)picked=defaults();
    redraw(true);
 };
 $('reset').onclick=()=>{if(!defaults().length)through='';picked=defaults();redraw(true)};
 bindRange(()=>redraw(true));bindPlotTools();redraw(true);media.addEventListener('change',()=>redraw(false));
}
function bindRange(fn){
 $$('.ranges button').forEach(b=>b.onclick=()=>{range=+b.value;$$('.ranges button').forEach(n=>n.setAttribute('aria-pressed',+n.value===range));fn()});
}
function question(k,label,distance){
 const s=get(code,k);if(!s)return '';
 const p=period(s),from=shift(p,-distance);
 const current=val(s),prior=val(s,from);
 let text=`${esc(s.label)} · ${stamp(p)}`;
 if(prior!=null){
    const a=num(current,s.digits),b=num(prior,s.digits);
    const v=a===b?'was unchanged at '+print(s,current):(current>prior?'rose':'fell')+' from '+print(s,prior)+' to '+print(s,current);
    text=`${esc(s.label)} ${v} between ${stamp(from)} and ${stamp(p)}.`;
 }else if(k==='unemp')text=`Unemployment stood at ${print(s,current)} in ${stamp(p)}. No comparable year-ago observation.`;
 return `<a href="#series-${k}-${code}"><div class="level"><h3>${label}</h3>${icon('arrow')}</div><p>${text}</p></a>`;
}
const panels={
 growth:[['Real GDP growth','gdp ann','Four-quarter change and the latest quarterly pace, annualized.'],['Domestic demand','hh inv gov','Real change over four quarters.']],
 labor:[['Unemployment','unemp','Share of the labor force.'],['Pay and prices','earn cpi','Annual growth in earnings and consumer prices.']],
 prices:[['Consumer prices','cpi core','Annual inflation, in percent.'],['Food and energy','food energy','Annual change in consumer prices by category.']],
 markets:[['Policy and long rates','policy y10','Policy rate and monthly benchmark bond yield.'],['Share prices','stocks','Change in the local index over 12 months.']],
 activity:[['Industry and retail','ip retail','Annual rates of change.'],['Confidence','cconf bconf','OECD indices, with 100 as the long-run reference.']],
 external:[['Current account','ca','Quarterly balance as a share of GDP.'],['Debt relative to GDP','debt credit','Public debt at nominal value and private credit at market value.']]
};
function profile(){
 const record=countries[code],data=record.items;
 const gids=D.tabs['Key indicators'].filter(k=>data[k]);
 const groups={};
 for(const [sec,name] of Object.entries(D.sections)){
   const rows=Object.entries(data).filter(([,s])=>s.section===sec);
   if(!rows.length)continue;
   let list=panels[sec].map(a=>a.slice());
   if(sec==='growth'&&code==='CHN')list[1]=['Real GDP from quarter to quarter','qoq','Change from the preceding quarter.'];
   if(sec==='labor'&&code==='USA')list[1]=['Nonfarm payrolls','payrolls','Monthly change, thousands of jobs.'];
   if(sec==='labor'&&!data.earn)list.pop();
   if(sec==='prices'&&code==='GBR')list[0][2]='Headline CPI and core CPIH, including owner-occupier housing in the core measure.';
   if(sec==='prices'&&code==='USA')list[1]=['PCE inflation','pce pce_core','Annual rate of change.'];
   if(sec==='prices'&&code==='JPN')list[1]=['Other core measures','cc xfe','Annual rate of change.'];
   if(sec==='prices'&&code==='CAN')list[1]=['Underlying inflation','trim median','Annual change, Bank of Canada measures.'];
   if(sec==='markets'&&code==='BRA')list[0]=['Policy and lending rates','policy tjlp','Selic target and the administered long-term financing rate.'];
   if(sec==='activity'&&code==='CHN')list[0][2]='Industrial value added and nominal retail sales, annual change.';
   const plots=list.map(([title,keys,sub],i)=>{
     const series=keys.split(' ').filter(k=>data[k]);
     if(!series.length)return null;
     if(series.length===1&&keys.includes(' ')){title=data[series[0]].label;sub=data[series[0]].note}
     return {title,sub,id:'plot-'+sec+'-'+i,series};
   }).filter(Boolean);
   groups[sec]={name,rows,plots};
 }
 function drawDetail(row){
   const k=row.dataset.key,s=data[k];
   if(row.open)paint('history-'+k,areaName(code,k)+' · '+s.label,s.note,[[s.label,s,ink(k)]]);
 }
 function drawFigures(){
    $$('.data-item[open]').forEach(drawDetail);
    for(const sec of Object.values(groups)){
       for(const p of sec.plots)paint(p.id,(code==='EU'&&p.series.every(euroKey)?'Euro area':record.name)+' · '+p.title,p.sub,p.series.map((k,i)=>[data[k].label,data[k],i]));
    }
 }
 const charts=p=>`<article class="figure" id="chart-${p.id}"><h3>${esc(p.title)}</h3><p class="sub">${code==='EU'&&p.series.every(euroKey)?'Euro area. ':''}${esc(p.sub)}</p>
   <div class="legend">${p.series.map((k,i)=>`<span style="--swatch:var(--color${i})">${esc(data[k].label)} <b>${print(data[k],val(data[k]))}</b><small>${when(data[k],period(data[k]))}</small></span>`).join('')}</div>
   <div id="${p.id}"></div>${plotTools(p.id)}</article>`;
 const section=([key,g])=>`<section class="chapter" id="${key}"><div class="level section-title"><h2>${g.name}</h2><a href="#vitals">Top ↑</a></div>
  <div class="figures ${g.plots.length===1?'single':''}">${g.plots.map(charts).join('')}</div>
  ${dataHead('Indicator · expand for details')}${g.rows.map(([k,s])=>detailsRow(code,k,s)).join('')}</section>`;
 scr.innerHTML=banner()+`<div class="level mast country-title"><h1>${flagName(code)}</h1><div class="controls">${byCountry()}${button('saveCountry','export','CSV')}</div></div>
 <div class="country-nav level"><a href="/g20/">${icon('back')} All economies</a>${finder()}<div class="controls">
 ${code==='JPN'?'<a href="/japan/">Japan in depth →</a>':code==='USA'?'<a href="/productivity/">AI productivity →</a>':''}
 <a href="${compareUrl(code,'gdp')}">Compare economies →</a></div></div>
 ${code==='EU'?'<p class="scope">The EU dashboard uses euro-area data for rates, stocks, currencies, house prices and debt.</p>':''}
 <div class="ribbon" style="--cols:${gids.length}">${gids.map(k=>{const s=data[k],p=period(s);return `<a href="#series-${k}-${code}"><span>${k==='ann'?'GDP, annualized':k==='gdp'?'GDP, 4 quarters':k==='core'?'Core inflation':k==='y10'?'10-year yield':headings[k][0]}</span><strong>${print(s,val(s))}</strong><small>${when(s,p,true)}${s.late?' *':''}</small>${miniature(s,p,k)}</a>`}).join('')}</div>
 <h2 class="question-title">What’s changing in ${code==='USA'||code==='GBR'||code==='EU'?'the ':''}${esc(record.name)}?</h2>
 <div class="questions">${question('gdp','Is growth picking up?',1)}${question('cpi','Is inflation easing?',3)}${question('unemp','How has the job market changed?',12)}${question(code==='BRA'?'tjlp':'y10','How have long-term rates changed?',12)}</div>
 <div class="level charts-head"><h2>Charts &amp; data</h2>${ranges()}</div>
 <nav class="tabs" aria-label="Jump to section">${Object.entries(groups).map(([id,g])=>`<a href="#${id}">${g.name}</a>`).join('')}</nav>
 <p class="note">Expand any row for a chart, definition and source. Previous refers to the prior month or quarter. A dash means unavailable. * Older observation. † Cached reading.</p>
 ${Object.entries(groups).map(section).join('')}${guide()}${foot()}`;
 $('goCountry').onchange=e=>location.href=path(e.target.value);
 bindFinder();
 $('saveCountry').onclick=()=>exportData(Object.values(data).map(s=>[code,s]),code);
 $$('.data-item').forEach(row=>row.ontoggle=()=>drawDetail(row));
 const openDetail=()=>{
   const target=$(location.hash.slice(1));
   const row=target?.closest('.data-item');
   if(row){row.open=true;drawDetail(row);requestAnimationFrame(()=>row.scrollIntoView())}
 };
 openDetail();window.addEventListener('hashchange',openDetail);
 bindRange(()=>{pushQuery({years:range},true);drawFigures()});bindPlotTools();drawFigures();
 media.addEventListener('change',drawFigures);
}
/*inflation*/
const nav=document.querySelector('.th-nav');
if(nav){
 const toggle=document.createElement('button');toggle.className='econ-menu';toggle.innerHTML='Menu '+icon('menu');
 toggle.setAttribute('aria-expanded','false');toggle.onclick=()=>toggle.setAttribute('aria-expanded',toggle.getAttribute('aria-expanded')!=='true');nav.before(toggle);
}
if(D.inflation)inflationPage();else if(code)profile();else if(Object.hasOwn(headings,metric)&&paired(codes,metric).length)compare();else overview();
// Repeated clicks on the same fragment should reopen a collapsed observation.
if(code)scr.addEventListener('click',e=>{
  const link=e.target.closest('a[href^="#series-"]');
  if(!link||e.ctrlKey||e.metaKey||e.shiftKey)return;
  const row=$(link.hash.slice(1));
  if(!row)return;
  row.open=true;row.querySelector('summary').focus({preventScroll:true});
});
if(location.hash&&$(location.hash.substring(1)))requestAnimationFrame(()=>$(location.hash.substring(1))?.scrollIntoView());
})();
