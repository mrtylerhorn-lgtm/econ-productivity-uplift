/* The Imbalance · China surplus. All numbers come from the page's dated snapshot. */
(() => {
'use strict';
const $ = s => document.querySelector(s);
const D = JSON.parse($('#cs-series').textContent), S = D.source, view = $('#cs-view');
const tabs = Array.from(document.querySelectorAll('.cs-tabs a'));
const esc = t => String(t).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const keys = Object.keys, last = a => a[a.length-1], net = a => a[0]-a[1];
const diff = (r,k) => net(r[0][k])-net(r[1][k]);
const num = (v,d=1) => Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const sign = (v,plus=false) => v<0?'−':v>0&&plus?'+':'';
const money = (v,plus=false,d=1) => sign(v,plus)+'$'+num(v,d)+'B';
const big = v => Math.abs(v)>=1000?sign(v)+'$'+num(v/1000,3)+'T':money(v);
const pct = (v,d=1,plus=false) => sign(v,plus)+num(v,d)+'%';
const bn = (v,p=false) => sign(v,p)+num(v);
const period = k => k.length===4?k:k.includes('Q')?k.slice(5)+' '+k.slice(0,4):
  'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[Number(k.slice(5))-1]+' '+k.slice(0,4);
const prior = k => (Number(k.slice(0,4))-1)+k.slice(4);
const label = (k,f) => (f==='ytd'&&!k.endsWith('01')?'Jan–':'')+period(k);
const external = (url,name) => /^https?:\/\//.test(url)?`<a href="${esc(url)}" target="_blank" rel="noopener">${esc(name)} <svg aria-hidden="true" width="10" height="10" viewBox="0 0 10 10"><path d="M1 9 9 1 M1 1H9V9" fill="none" stroke="currentColor" stroke-width="1.2"/></svg></a>`:esc(name);
const note = body => `<p class="cs-note">${body}</p>`;
const stat = (name,v,subtitle,hot='') => `<div class="cs-stat ${hot}"><small>${name}</small><strong>${v}</strong><span>${subtitle}</span></div>`;
const stats = (...cells) => `<div class="cs-stats">${cells.join('')}</div>`;
const strip = (label,body) => `<div class="cs-insight"><b>${label}</b><div>${body}</div></div>`;
const change = v => money(v,true)+' year over year';
const latest = last(D.months)[0];
const color = k => getComputedStyle(document.documentElement).getPropertyValue('--im-'+k).trim();
const palette = ['red','blue','ink'];
let tab,params,chart,download,extra;
const extraFiles = () => `<div class="cs-export"><button data-action="extraChart">Save chart</button><button data-action="extraData">Download CSV</button></div>`;
const choice = (name,list,fallback=list[0]) => list.includes(params.get(name))?params.get(name):fallback;
function options(key,value,items) {
  return `<div class="cs-options" role="group" aria-label="${esc(key)}">${Object.entries(items).map(([id,name])=>
    `<button data-key="${key}" data-val="${id}" aria-pressed="${value===id}">${name}</button>`).join('')}</div>`;
}
const heading = (title,sub,controls='') => `<div class="cs-row"><div><h2>${title}</h2><p>${sub}</p></div>${controls}</div>`;
const tools = (image=true) => `<div class="cs-export">${image?'<button data-action="png">Save chart</button>':''}<button data-action="csv">Download CSV</button><button data-action="link">Copy link</button></div>`;
const srcLine = (src,buttons=tools()) => `<div class="cs-foot"><div>${src}</div>${buttons}</div>`;
const colors = () => palette.map(color);
function graph(spec) {
  chart=spec;
  const {rows,names,unit,source,title} = spec;
  download=[['Period',...names.map(n=>n+' ('+unit+')')],...rows];
  return `<figure><figcaption>${names.map((name,i)=>`<span><i style="background:var(--im-${palette[i]})"></i>${name}</span>`).join('')}</figcaption>
  <div id="cs-plot" tabindex="0" role="slider" aria-label="${esc(title)}. Use arrow keys to read observations" aria-valuemin="1" aria-valuemax="${rows.length}" aria-valuenow="${rows.length}"></div>
  ${srcLine(source)}</figure>`;
}
function tickStep(range,count) {
  const n=range/count,p=10**Math.floor(Math.log10(n||1));
  return p*([1,1.5,2,2.5,3,4,5,6,8,10].find(x=>x*p>=n)||10);
}
function plotSVG(width, height, output=false) {
  const {rows,unit,format}=chart,compact=width<550;
  const [rule,mut,paper]=output?['#cdd2d3','#515d65','#fdfcf8']:['rule','mut','paper'].map(color);
  const cols=output?['#c1361a','#146785','#101f2b']:colors();
  const fs=output?16:compact?11:12, left=output?94:compact?43:61, right=output?118:compact?56:84;
  const top=18,bottom=height-(output?42:33),end=width-right;
  let all=rows.flatMap(r=>r.slice(1)), min=Math.min(0,...all),max=Math.max(0,...all);
  const step=tickStep(max-min,compact?4:5);
  min=Math.floor(min/step)*step;max=Math.ceil(max/step)*step;
  if(min===max)max+=step;
  const x=i=>left+(end-left)*i/(rows.length-1),y=v=>top+(bottom-top)*(max-v)/(max-min);
  let svg=`<g font-family="Inter,Arial,sans-serif" font-size="${fs}" fill="${mut}">`;
  const title=(a,b,s,attrs='')=>`<text x="${a}" y="${b}" ${attrs}>${esc(s)}</text>`;
  for(let t=min;t<=max+step*.001;t+=step) {
    const v=Math.abs(t)<.0001?0:t;
    const txt=unit.startsWith('USD billions')?(Math.abs(v)>=1000?sign(v)+Number(num(v/1000,2))+'T':bn(v).replace('.0','')+'B'):Number(v.toFixed(2))+'%';
    svg+=`<line x1="${left}" x2="${end}" y1="${y(v)}" y2="${y(v)}" stroke="${v===0?mut:rule}" stroke-width="${v===0?1.2:0.8}"/>`+title(left-8,y(v)+4,txt,'text-anchor="end"');
  }
  const short=rows.length<=36 && rows[0][0].length===7;
  let prev=-200;
  rows.forEach(([k],i)=>{
    if(!short&&i&&k.slice(0,4)===rows[i-1][0].slice(0,4))return;
    if(short&&i&&!['01','04','07','10'].includes(k.slice(-2)))return;
    if(i===0&&rows.length>36&&k.endsWith('-12'))return;
    if(x(i)-prev<(output?75:compact?52:59))return;
    svg+=title(x(i),bottom+(output?30:24),short?period(k).slice(0,4)+'’'+k.slice(2,4):k.slice(0,4),'text-anchor="middle"');prev=x(i);
  });
  const ends=last(rows).slice(1).map((v,i)=>({i,v,a:y(v)})).sort((a,b)=>a.a-b.a);
  ends.forEach((t,i)=>{if(i)t.a=Math.max(t.a,ends[i-1].a+fs+7);});
  for(let j=ends.length-1;j>=0;j--)ends[j].a=Math.min(ends[j].a,j===ends.length-1?bottom:ends[j+1].a-fs-7);
  chart.names.forEach((name,i)=>{
    const points=rows.map((r,j)=>x(j).toFixed(2)+','+y(r[i+1]).toFixed(2)).join(' ');
    if(chart.names.length===1&&min>=0)svg+=`<defs><linearGradient id="cs-fill" x2="0%" y2="100%"><stop stop-color="${cols[i]}" stop-opacity=".14"/><stop offset="1" stop-color="${cols[i]}" stop-opacity=".01"/></linearGradient></defs><polygon points="${left},${bottom} ${points} ${end},${bottom}" fill="url(#cs-fill)"/>`;
    svg+=`<polyline points="${points}" fill="none" stroke="${cols[i]}" stroke-width="${output?3.8:compact?2.2:2.9}" stroke-linecap="round" stroke-linejoin="round" ${i===2?'stroke-dasharray="5 5"':''}/>`;
  });
  ends.forEach(({i,v,a})=>{
    const txt=format(v,compact);
    svg+=`<circle cx="${end}" cy="${y(v)}" r="4.5" fill="${cols[i]}" stroke="${paper}" stroke-width="1.5"/>`+
      title(end+(compact?6:10),a+4,txt,`fill="${cols[i]}" font-size="${fs+(compact?0:1)}" font-weight="650"`);
  });
  return {svg:svg+'</g>',x,y,left,end,top,bottom};
}
function draw() {
  const el=$('#cs-plot');
  if(!chart||!el)return;
  const w=el.clientWidth,h=el.clientHeight;
  if(w<100)return;
  const {svg,x,y,left,end,bottom,top}=plotSVG(w,h);
  el.innerHTML=`<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">${svg}<g id="cs-cross"></g></svg><div id="cs-tip" hidden></div>`;
  let index=chart.rows.length-1;
  const tip=$('#cs-tip'),cross=$('#cs-cross');
  function show(n,visible=true){
    index=Math.max(0,Math.min(n,chart.rows.length-1));
    const [k,...values]=chart.rows[index],a=x(index);
    const text=chart.names.map((s,i)=>s+' '+chart.format(values[i],false,true));
    el.setAttribute('aria-valuenow',index+1);
    el.setAttribute('aria-valuetext',[period(k),...text].join(', '));
    if(!visible)return;
    cross.innerHTML=`<line x1="${a}" x2="${a}" y1="${top}" y2="${bottom}" stroke="${color('mut')}" stroke-dasharray="3 3"/>`+
      values.map((v,i)=>`<circle cx="${a}" cy="${y(v)}" r="4" fill="${colors()[i]}" stroke="${color('paper')}"/>`).join('');
    tip.innerHTML=`<b>${period(k)}</b>`+chart.names.map((s,i)=>`<div><span>${s}</span><b style="color:var(--im-${palette[i]})">${chart.format(values[i],false,true)}</b></div>`).join('');
    tip.hidden=false;
    tip.style.left=Math.max(0,Math.min(w-tip.offsetWidth,a>w/2?a-tip.offsetWidth-13:a+13))+'px';
  }
  function hide(){tip.hidden=true;cross.innerHTML='';}
  show(index,false);
  el.onpointermove=el.onpointerdown=e=>show(Math.round((e.clientX-el.getBoundingClientRect().left-left)/(end-left)*(chart.rows.length-1)));
  el.onpointerleave=e=>{if(e.pointerType==='mouse')hide();};
  el.onfocus=()=>show(index);el.onblur=hide;
  el.onkeydown=e=>{
    const dirs={ArrowLeft:index-1,ArrowDown:index-1,ArrowRight:index+1,ArrowUp:index+1,Home:0,End:chart.rows.length-1};
    if(e.key==='Escape')hide();
    if(Object.hasOwn(dirs,e.key)){e.preventDefault();show(dirs[e.key]);}
  };
}
const dollars=(v,small,exact)=>exact?money(v,false,2):Math.abs(v)>=1000?sign(v)+(small?'':'$')+num(v/1000,2)+'T':money(v,false,small?0:1);
const percent=(v,small,exact)=>pct(v,exact?2:1);
const estimate=k=>k>D.through?' · Preliminary':'';
const linkTo = (k,name) => `<a href="#${k}">${name} →</a>`;
function vintage(k,pair){
  const values=[k,prior(k)].map(dt=>D.months.filter(r=>r[0].slice(0,4)===dt.slice(0,4)&&r[0]<=dt));
  const revised=values.map(a=>a.reduce((sum,[t,x,m])=>sum+x-m,0));
  const same=values.every(a=>a.length===Number(k.slice(5)));
  const dy=revised[0]-revised[1];
  const prefix='This comparison uses each year’s original product release.';
  return prefix+(same&&Math.abs(dy-diff(pair,'total'))>.1?' Revised monthly totals give '+money(dy,true)+' for the same months.':' Later revisions may differ.');
}
function manufacturing(end,pair){
  const gold=pair.every(r=>r.gold);
  const factory=diff(pair,'manufactures'),total=diff(pair,'total');
  const outside=[['Nonfood raw materials',diff(pair,'2')],['Fuels & power',diff(pair,'3')],
    ['Nonferrous metals',diff(pair,'68')],['Food, drinks, tobacco & fats',diff(pair,'0')+diff(pair,'1')+diff(pair,'4')]];
  if(gold)outside.push(['Gold (estimate)',diff(pair,'gold')]);
  outside.push([gold?'Other goods & rounding':'Other goods incl. gold',total-factory-outside.reduce((s,r)=>s+r[1],0)]);
  outside.sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]));
  const rows=[['Manufactures',factory,0,factory]];
  let v=factory;
  outside.forEach(([name,amount])=>{rows.push([name,amount,v,v+amount]);v+=amount;});
  rows.push(['All goods',total,0,total]);
  const hi=Math.max(...rows.flatMap(r=>r.slice(2))),lo=Math.min(...rows.flatMap(r=>r.slice(2))),w=hi-lo||1;
  const bars=rows.map(([name,value,a,b],i)=>{
    const main=!i||i===rows.length-1;
    return `<div class="cs-walk ${main?'total':''}"><div>${name}</div>
       <div class="cs-bar"><i style="left:${-100*lo/w}%"></i><b style="background:var(--im-${main?'ink':value<0?'blue':'red'});left:${100*(Math.min(a,b)-lo)/w}%;width:${100*Math.abs(a-b)/w}%"></b></div>
       <strong>${bn(value,true)}</strong></div>`;
  }).join('');
  extra={type:'bridge',title:'China’s surplus, from manufacturing to all goods',
    sub:label(end,'ytd')+' vs. '+label(prior(end),'ytd')+' · Change in balance, US$ billions',
    items:rows,credit:'China Customs · original releases'+(gold?' and monthly gold estimates':''),
    data:[['Group',label(end,'ytd')+' vs '+label(prior(end),'ytd')+' change in USD billions','Bar start','Bar end'],...rows]};
  const top=outside[0],second=outside[1];
  const text=top[1]<0&&second[1]<0?`${top[0].replace(' (estimate)','')} and ${second[0].replace(' (estimate)','').toLowerCase()} together offset <strong>${money(Math.abs(top[1]+second[1]))}</strong> of the increase.`:'';
  return `<section class="cs-mfg">${heading('From manufacturing to all goods',label(end,'ytd')+' vs. '+label(prior(end),'ytd')+' · Change in balance, US$ billions')}
     <p>The manufacturing surplus reached <b>${big(net(pair[0].manufactures))}</b>, against <b>${big(net(pair[0].total))}</b> for all goods. Manufacturing ${factory>=0?'added':'subtracted'} <b>${money(Math.abs(factory))}</b> ${factory>=0?'to':'from'} the surplus. ${factory>0?text:''}</p>
     <div class="cs-bridge">${bars}</div>${srcLine(external(S.products[end],'China Customs')+(gold?' · Monthly gold estimates':''),extraFiles())}${note(vintage(end,pair))}<div class="cs-cta">${linkTo('adjustments','Choose which products to exclude')}</div></section>`;
}
function overview(){
  const modes={ttm:'12 months',monthly:'Monthly',flows:'Exports & imports',gdp:'Share of GDP'};
  const mode=choice('series',keys(modes)),flows=mode==='flows',monthly=mode==='monthly';
  const nav=options('series',mode,modes);
  if(mode==='gdp')return structural(nav);
  const raw=monthly?D.months:D.ttm,[k,x,m]=last(raw),[,oldX,oldM]=raw.at(-13);
  const rows=flows?raw:raw.map(([t,a,b])=>[t,a-b]);
  const names=flows?['Exports','Imports']:['Goods balance'];
  const title=flows?'China’s goods exports and imports':'China’s goods surplus';
  const sub=(monthly?'':'12 months to ')+period(k)+estimate(k)+' · Current US dollars';
  const current=stats(stat('Goods surplus',monthly?money(x-m,false,2):big(x-m),change(x-m-oldX+oldM),'hot'),
        stat('Exports',big(x),change(x-oldX)),stat('Imports',big(m),change(m-oldM)));
  const end=keys(D.products.ytd)[0],pair=D.products.ytd[end];
  const shockFirst=D.shocks[0][4],shockSecond=D.shocks[1][4];
  const [yr,us,rest]=last(D.geography),[start,a,b]=D.geography[0];
  const story=`<div class="cs-read">
    <div><h3>How large is the second China shock?</h3>
      <p>China accounted for <b>${pct(shockSecond)}</b> of world export volume growth in 2019–25, up from ${pct(shockFirst)} in 2001–07. World trade grew more slowly in the later period.</p>
      ${linkTo('volumes','Compare the two shocks')}</div>
    <div><h3>How much is outside the US?</h3>
      <p>China’s surplus with the rest of the world rose from <b>${money(b)}</b> in ${start} to <b>${money(rest)}</b> in ${yr}. The direct US surplus ${us<a?'fell':'rose'} by ${money(Math.abs(us-a))}.</p>
      ${linkTo('partners?view=history','Compare destinations')}</div></div>`;
  return heading(title,sub,nav)+current+
    graph({rows,names,title,sub,unit:'USD billions, '+(monthly?'monthly':'rolling 12 months'),format:dollars,
           source:external(S.customs,'China Customs')+' · Monthly reports',credit:'China Customs'})+
    note((monthly?'Holiday timing shifts trade between January and February. Compare the two months together. ':'Rolling sums smooth the Lunar New Year swings. ')+
    'The monthly series is unadjusted for seasonality. Revisions can leave small differences from published year-to-date figures.')+
    manufacturing(end,pair)+story;
}
function structural(nav){
  const scale=choice('scale',['world','china']),broad=choice('scope',['standard','broad'])==='broad';
  const denom=scale==='world'?5:4;
  const rows=D.annual.map(r=>[r[0],100*r[broad?2:1]/r[denom],100*r[3]/r[denom]]);
  const [y,m,g]=last(rows),title='China’s surplus in global perspective';
  const unit='Share of '+(scale==='world'?'world GDP':'China’s GDP');
  const sub=unit+' · Calendar years '+rows[0][0]+'–'+y;
  const name=broad?'Broad measure (5–9)':'Manufactures';
  const latest=last(D.annual);
  const years=['2001','2007','2019',y];
  const table=years.map(t=>rows.find(r=>r[0]===t)).filter(Boolean);
  const credit='UN Comtrade and IMF World Economic Outlook';
  return heading(title,sub,nav)+
    stats(stat(name,pct(m,2),big(latest[broad?2:1])+' in '+y,'hot'),stat('All goods',pct(g,2),big(latest[3])+' in '+y,'cool'))+
    `<div class="cs-row lite">${options('scale',scale,{world:'World GDP',china:'China GDP'})}
    ${options('scope',broad?'broad':'standard',{standard:'Manufactures',broad:'SITC 5–9'})}</div>`+
    graph({rows,names:[name,'All goods'],title:'China’s trade surplus',sub,unit:unit+' (%)',format:(v,a,b)=>pct(v,2),
           source:external(S.comtrade,'UN Comtrade')+' · '+external(S.gdp,'IMF GDP'),credit})+
    note((broad?'The broader measure used in '+external('https://www.cfr.org/articles/chinas-record-manufacturing-surplus','this CFR comparison')+' includes nonferrous metals and section 9, which contains nonmonetary gold and other transactions.':
     'Manufactures are SITC sections 5–8 less nonferrous metals. Switch to sections 5–9 to see how the wider definition changes the picture.')+
     ' All goods includes the deficits in fuels, food and raw materials. Annual UN data can differ from the original monthly Customs releases.')+
    `<section class="cs-mfg">${heading('Before and after the two shocks',unit+' · China entered the WTO in 2001')}
    <table class="cs-table shocks"><thead><tr><th>Year</th><th>${name}</th><th>All goods</th></tr></thead><tbody>
    ${table.map(([t,a,b])=>`<tr><td>${t}</td><td>${pct(a,2)}</td><td>${pct(b,2)}</td></tr>`).join('')}</tbody></table>
    ${note('2007 precedes the global financial crisis. 2019 is the last full year before the pandemic. GDP and trade are both measured in current US dollars.')}</section>`;
}

const goods={'gold':'Gold','chips':'Integrated circuits','33':'Petroleum products','32':'Coal & coke','34':'Gas','28':'Metal ores & scrap','68':'Nonferrous metals'};
const order=['gold','chips','33','34','32','28','68'];
function windowData(name,adjust=false){
  const field=choice('window',['ytd','rows']),list=D[name][field],dates=keys(list);
  const both=dates.find(t=>list[t].every(r=>r.gold&&r.chips));
  const k=choice('end',dates,(adjust&&both)||dates[0]),pair=list[k];
  const controls=`<div class="cs-filters">${options('window',field,{ytd:'Year to date',rows:'Month'})}
    <select aria-label="Period ending" data-key="end">${dates.map(t=>`<option value="${t}" ${t===k?'selected':''}>${period(t)}</option>`).join('')}</select></div>`;
  const l=label(k,field),old=label(prior(k),field);
  const links=[k,prior(k)].map(t=>{
    const release=field==='ytd'&&name==='partners'&&S.derived[t]||t;
    return external(S[name][release],period(t)+(release===t?'':' (from '+period(release)+')'));
  }).join(' · ');
  return {k,field,pair,l,old,controls,links,sub:l+' vs. '+old+' · US$ billions'};
}
const adjusted=(r,base,excluded)=>r[base].map((v,j)=>excluded.reduce((a,n)=>a-r[n][j],v));
function adjustmentRows(pair,base,excluded){
  const calc=pair.map(t=>adjusted(t,base,excluded));
  const b=pair.map(t=>net(t[base])),a=calc.map(net);
  const result=[['Starting balance',...b,b[0]-b[1]],['After exclusions',...a,a[0]-a[1]]];
  const ratio=Math.max(...a.concat(b).map(Math.abs),1);
  let chart=`<div class="cs-compare">${result.map(([title,now,old,dy])=>`<div class="cs-comparison"><div>${title}<b>${money(dy,true)} <small>YoY</small></b></div>
    <div class="cs-stick"><i style="width:${100*Math.abs(now)/ratio}%"></i></div><strong>${big(now)}</strong>
    <div class="cs-stick old"><i style="width:${100*Math.abs(old)/ratio}%"></i></div><span>${big(old)}</span></div>`).join('')}</div>`;
  return {chart,calc,a,b,result};
}
function adjustments(){
  const {k,field,l,old,sub,pair,controls,links}=windowData('products',true);
  const base=choice('base',['total','manufactures']),factory=base==='manufactures',name=factory?'Manufactures':'All goods';
  const can=key=>(!factory||key==='chips')&&pair.every(r=>r[key]);
  const wanted=(params.get('remove')??'gold,chips').split(',');
  const excluded=order.filter(key=>can(key)&&wanted.includes(key));
  const {chart:compare,calc,a,b}=adjustmentRows(pair,base,excluded);
  const history=[];
  let month=k;
  while(D.history[month]&&excluded.every(x=>D.history[month][x])){
    const r=D.history[month];
    history.unshift([month,net(r[base]),net(adjusted(r,base,excluded))]);
    const n=Number(month.slice(5));
    month=n===1?prior(month).slice(0,4)+'-12':month.slice(0,5)+String(n-1).padStart(2,'0');
  }
  const trend=history.slice(2).map(([t],i)=>[t,...[1,2].map(j=>(history[i][j]+history[i+1][j]+history[i+2][j])/3)]);
  const graphOK=trend.length>=3&&excluded.length;
  const show=graphOK?choice('chart',['compare','trend']):'compare';
  const source='Customs · '+links;
  const csv=[['Product','Excluded','Period','Exports USD bn','Imports USD bn','Balance USD bn','Change in balance USD bn']];
  function csvPair(title,flag,values){
    [l,old].forEach((dt,i)=>csv.push([title,flag,dt,...values[i],net(values[i]),i===0?net(values[0])-net(values[1]):'']));
  }
  csvPair(name,'',pair.map(r=>r[base]));
  const ex=excluded.map(key=>goods[key].toLowerCase());
  const rows=order.filter(n=>!factory||n==='chips').map(n=>{
    const check=excluded.includes(n);
    if(!can(n))return `<tr><td>${goods[n]}</td><td colspan="4">Both periods required</td></tr>`;
    csvPair(goods[n],check?'yes':'no',pair.map(t=>t[n]));
    const [x,m]=pair[0][n],d=diff(pair,n);
    return `<tr class="${check?'chosen':''}"><td><label><input type="checkbox" data-exclude="${n}" ${check?'checked':''}>${goods[n]}</label></td>
     <td>${bn(x)}</td><td>${bn(m)}</td><td>${bn(m-x,true)}</td><td><strong>${bn(-d,true)}</strong></td></tr>`;
  }).join('');
  csvPair('After exclusions','',calc);download=csv;
  const today=pair[0],yesterday=pair[1];
  const caption=excluded.length?'Excluding '+new Intl.ListFormat('en').format(ex):'No exclusions';
  const example=excluded.includes('chips')?'chips':excluded[0];
  let insight='';
  if(example){
    const dx=today[example][0]-yesterday[example][0],dm=today[example][1]-yesterday[example][1];
    insight=strip(goods[example],`Exports changed by <strong>${money(dx,true)}</strong> and imports by <strong>${money(dm,true)}</strong>. The net contribution to the change in the surplus was <strong>${money(dx-dm,true)}</strong>.`);
  }
  if(factory&&excluded.includes('chips')){
    const [x,m]=calc[0],[u,v]=calc[1];
    insight=strip('Beyond chips',`Manufactured exports excluding chips changed by <strong>${money(x-u,true)}</strong> (${pct(100*(x/u-1),1,true)}). Imports changed by <strong>${money(m-v,true)}</strong> (${pct(100*(m/v-1),1,true)}).`);
  }
  const scope=factory?'Manufactures include chemicals, machinery, transport and other factory goods. This definition already excludes nonmonetary gold, fuels, ores and nonferrous metals.':
   'Each tick removes that product’s exports and imports in both years. A positive effect means the surplus rises when the product is removed.';
  const caveat=!factory&&today.gold&&yesterday.gold?' Monthly gold estimates cover two nonmonetary codes.':'';
  const adjTitle='China’s '+(factory?'manufacturing':'goods')+' surplus';
  chart={type:'rank',title:adjTitle,sub:l+' vs. '+old+' · Change in US$ billions',
     credit:'China Customs'+(excluded.includes('gold')?' and monthly trade reports':''),
     items:[[name,b[0]-b[1]],...excluded.map(n=>['Remove '+goods[n].toLowerCase(),-diff(pair,n)]),['After exclusions',a[0]-a[1]]]};
  const mini=graphOK?options('chart',show,{compare:'Compare',trend:'Trend'}):'';
  const summary=`<div class="cs-row cs-comparer"><div class="cs-legend"><i></i>${l}<i></i>${old}</div>${mini}</div>`+compare;
  const visual=show==='trend'?`<div class="cs-row cs-comparer"><h3>Monthly balance · 3-month average</h3>${mini}</div>`+
    graph({rows:trend,names:[name,'After exclusions'],title:adjTitle,sub:caption+' · 3-month average through '+period(k)+' · US$ billions',unit:'USD billions',format:dollars,source,credit:chart.credit})+
    note('The trend uses monthly values and ends in '+period(k)+'. The table compares '+l+' with '+old+'.'):summary;
  return heading('What changes the surplus?',sub,controls)+
    `<div class="cs-switch">${options('base',base,{total:'All goods',manufactures:'Manufactures'})}<div>${caption}</div></div>`+
    visual+
    `<div class="cs-row lite"><h3>Remove products</h3><button data-key="remove" data-val="">Clear exclusions</button></div>`+
    `<table class="cs-table adj"><thead><tr><th>Product</th><th>Exports</th><th>Imports</th><th>Effect on<br>balance</th><th>Effect on<br>YoY change</th></tr></thead><tbody>${rows}</tbody></table>`+
    note(scope+caveat+' All other flows are held fixed.'+(field==='ytd'?' '+vintage(k,pair):''))+(show==='compare'?srcLine(source):'')+insight;
}
const groups=[
  ['Road vehicles','78'],['Telecom & audiovisual','76'],['Electrical equipment','77'],
  ['Computers & office machines','75'],['Other machinery & transport','7','-75','-76','-77','-78'],
  ['Chemicals','5'],['Iron & steel','67'],['Nonferrous metals','68'],
  ['Other goods by material','6','-67','-68'],['Misc. manufactures','8'],
  ['Food, drinks, tobacco & fats','0','1','4'],['Metal ores & scrap','28'],['Other raw materials','2','-28'],
  ['Petroleum products','33'],['Other mineral fuels & power','3','-33'],['Other goods incl. gold','9']
];
function groupTable(row) {
  return Object.fromEntries(groups.map(([title,...ids])=>[title,[0,1].map(j=>ids.reduce((a,k)=>a+(k[0]==='-'?-row[k.slice(1)][j]:row[k][j]),0))]));
}
function geoChart(){
  const rows=D.geography;
  const [y,us,rest]=last(rows),[start,u0,r0]=rows[0];
  const title='China’s surplus with the US and the rest of the world';
  const sub='Calendar years · '+start+'–'+y+' · Current US dollars';
  return heading(title,sub,options('view','history',{ranked:'Partners',history:'US vs. rest of world'}))+
    stats(stat('United States',big(us),money(u0)+' in '+start,'hot'),stat('Rest of world',big(rest),money(r0)+' in '+start,'cool'))+
    graph({rows,names:['United States','Rest of world'],format:dollars,title,sub,unit:'USD billions',source:external(S.partners[y+'-12'],'China Customs · Table 2'),credit:'China Customs, annual partner reports'})+
    note('The rest of the world is the world balance less the bilateral US balance. Values use the original annual reports. Trade through Hong Kong and other hubs can obscure the final destination.')+
    strip('US share',`The direct US balance accounted for <strong>${pct(100*u0/(u0+r0))}</strong> of China’s goods surplus in ${start} and <strong>${pct(100*us/(us+rest))}</strong> in ${y}. Bilateral figures alone cannot establish whether goods were rerouted.`);
}
function breakdown(partners){
  if(partners&&params.get('view')==='history')return geoChart();
  const key=partners?'partners':'products';
  const {k,field,l,old,sub,pair,controls,links}=windowData(key);
  const metric=choice('rank',['change','balance','exports','imports']);
  const sets=partners?pair:pair.map(groupTable);
  const splitChips=!partners&&pair.every(t=>t.chips);
  if(splitChips)sets.forEach((r,i)=>{
    r['Integrated circuits']=pair[i].chips;
    r['Other electrical equipment']=r['Electrical equipment'].map((v,j)=>v-r['Integrated circuits'][j]);
    delete r['Electrical equipment'];
  });
  const columns={change:'Change in balance',balance:'Balance',exports:'Exports',imports:'Imports'};
  const items=keys(sets[0]).filter(n=>n!=='total').map(n=>{
    const [x,m]=sets[0][n],[u,v]=sets[1][n];
    return {n,change:x-m-u+v,balance:x-m,exports:x,imports:m,u,v};
  }).sort((a,b)=>b[metric]-a[metric]);
  const most=Math.max(0,...items.map(t=>t[metric])),least=Math.min(0,...items.map(t=>t[metric]));
  const width=most-least||1,origin=-100*least/width;
  const title=partners?'Where does China run a surplus?':'Which products drive the surplus?';
  const fmt=n=>bn(n,metric==='change');
  const body=items.map(t=>{
    const size=t[metric]*100/width;
    return `<details class="cs-item"><summary><span>${esc(t.n)}</span><span class="cs-bar" aria-hidden="true"><i style="left:${origin}%"></i><b style="left:${origin+Math.min(0,size)}%;width:${Math.abs(size)}%;background:var(--im-${size<0?'blue':'red'})"></b></span>
    <strong>${fmt(t[metric])}</strong></summary>
    <table class="cs-table"><thead><tr><th>US$ bn</th><th>Exports</th><th>Imports</th><th>Balance</th></tr></thead>
    <tbody><tr><td>${l}</td><td>${bn(t.exports)}</td><td>${bn(t.imports)}</td><td>${bn(t.balance)}</td></tr>
    <tr><td>${old}</td><td>${bn(t.u)}</td><td>${bn(t.v)}</td><td>${bn(t.u-t.v)}</td></tr>
    <tr><td>Change</td><td>${bn(t.exports-t.u,true)}</td><td>${bn(t.imports-t.v,true)}</td><td>${bn(t.change,true)}</td></tr></tbody></table></details>`;
  }).join('');
  download=[[partners?'Partner':'Product group','Exports '+l,'Imports '+l,'Balance '+l,'Exports '+old,'Imports '+old,'Balance '+old,'Change in balance USD billions'],
    ...items.map(t=>[t.n,t.exports,t.imports,t.balance,t.u,t.v,t.u-t.v,t.change])];
  const sum=items.reduce((a,t)=>a+t[metric],0);
  const credit=partners?'China Customs, Table 2':'China Customs, Table 3 (SITC)';
  chart={type:'rank',title:'China’s goods trade by '+(partners?'partner':'product'),sub:columns[metric]+' · '+(metric==='change'?sub:l+' · US$ billions'),items:items.map(t=>[t.n,t[metric]]),credit};
  const description=partners?'Customs records the destination of exports and the origin of imports. Hong Kong re-exports many of the goods it receives, so the figures cannot identify the final buyer. China-origin imports are goods returning to China.':
    'Groups are mutually exclusive. '+(splitChips?'Integrated circuits are shown separately from other electrical equipment.':'Electrical equipment includes integrated circuits.')+' Other goods includes nonmonetary gold alongside unrelated transactions.';
  return (partners?heading(title,sub,options('view','ranked',{ranked:'Partners',history:'US vs. rest of world'}))+`<div class="cs-row lite">${controls}</div>`:heading(title,sub,controls))+
    `<div class="cs-switch">${options('rank',metric,columns)}<b>${partners?'World':'All goods'} &nbsp; ${money(sum,metric==='change')}</b></div>`+
    note('Select any row to compare exports, imports and balances for both periods.')+
    `<div class="cs-ranking">${body}</div>`+srcLine('China Customs · '+links)+note(description)+
    (partners?'':strip('Manufactures',`${big(net(pair[0].manufactures))} surplus in ${l}, ${change(diff(pair,'manufactures'))}. ${linkTo('adjustments?base=manufactures&remove=chips','Remove integrated circuits')}`));
}


function shocks(){
  const [first,second]=D.shocks;
  const labels=['China’s export volume','China’s import volume','World export volume','China’s initial share of exports','China’s share of export growth'];
  const rows=labels.map((name,i)=>[name,first[i],second[i]]);
  extra={type:'shocks',title:'China’s share of world export growth',
    sub:'Goods volumes at fixed '+D.base+' prices · Change between annual averages',
    credit:'CPB World Trade Monitor · The Imbalance calculations',items:rows,
    data:[['Measure, percent at fixed '+D.base+' prices','2001–2007','2019–2025'],...rows]};
  return `<section class="cs-mfg">${heading('Two China shocks, six years each','Change in goods volumes between calendar-year averages')}
    <p>China accounted for <b>${pct(first[4])}</b> of the increase in world exports in the first period and <b>${pct(second[4])}</b> in the second. Global trade grew much more slowly the second time.</p>
    <table class="cs-table shocks"><thead><tr><th>Volume measure</th><th>2001–07</th><th>2019–25</th></tr></thead><tbody>
    ${rows.map(([name,a,b],i)=>`<tr><td>${name}</td><td>${pct(a,1,i<3)}</td><td>${pct(b,1,i<3)}</td></tr>`).join('')}</tbody></table>
    ${srcLine(external(S.volume,'CPB World Trade Monitor'),extraFiles())}${note('The last row divides the change in Chinese exports by the change in world exports at fixed '+D.base+' prices. The windows start in China’s WTO accession year and the last year before the pandemic. These figures do not measure job losses or displacement.')}</section>`;
}
function volumes(){
  const type=choice('measure',['volumes','prices']),base=choice('compare',['2019','year']);
  const prices=type==='prices',yoy=base==='year',start=(prices?4:1)+(yoy?5:0);
  const names=prices?['Export prices','Import prices']:['China exports','China imports','Rest of world exports'];
  const rows=D.volumes.map(r=>[r[0],...r.slice(start,start+names.length)]);
  const [k,...vals]=last(rows),benchmark=yoy?'vs. a year ago':'vs. 2019 average';
  const title=prices?'China’s trade prices in dollars':'How much more is China shipping?';
  const sub='Three months to '+period(k)+' · '+benchmark;
  const amount=vals.map((v,i)=>stat(names[i],pct(v,1,true),benchmark,i===0?'hot':i===1?'cool':''));
  const relative=vals[0]-vals[1],terms=((100+vals[0])/(100+vals[1])-1)*100;
  const message=prices?'These indices track US dollar prices per traded unit. Product mix and the exchange rate can move them.':
    'The rest of the world series removes China from world exports using CPB’s '+D.base+' weights. All goods, including chips and gold, are covered. Changes in product mix and delayed price updates can affect estimates.';
  return heading(title,sub,options('measure',type,{volumes:'Volumes',prices:'Prices'}))+
    stats(...amount)+`<div class="cs-row lite"><h3>${prices?'Unit values':'Trade volumes'}</h3>${options('compare',base,{'2019':'Since 2019',year:'Year over year'})}</div>`+
    graph({title:prices?title:'China’s trade volumes',sub,rows,names,unit:'percent, 3-month average '+benchmark,format:percent,source:external(S.volume,'CPB World Trade Monitor'),credit:'CPB World Trade Monitor'})+
    note('Three-month averages of seasonally adjusted indices. '+message)+
    (prices?strip('Terms of trade',`The ratio of export to import prices changed by <strong>${pct(terms,1,true)}</strong> ${benchmark}. ${linkTo('volumes?measure=volumes&compare='+base,'Compare volumes')}`):
    strip('Volume gap',`China’s export volume growth was <strong>${num(relative)} percentage points ${relative>=0?'above':'below'}</strong> its import volume growth ${benchmark}. ${linkTo('volumes?measure=prices&compare='+base,'Compare prices')}`)+shocks());
}
function account(){
  const source=external(S.bop,'SAFE')+(D.prelim?' · '+external(S.flash,'Preliminary release'):'')+' · '+external(S.bulletin,'China Customs');
  const title='From trade in goods to the current account';
  const [q,c,g,services,primary,secondary,current,travel,transport]=last(D.account);
  const sub='Four quarters to '+period(q)+(D.prelim?' · Preliminary':'')+' · US$ billions';
  const mode=choice('show',['bridge','history']);
  let body;
  if(mode==='history'){
    body=graph({title:'China’s external balances',sub,names:['Customs goods','SAFE goods','Current account'],
      rows:D.account.map(r=>[r[0],r[1],r[2],r[6]]),format:dollars,unit:'USD billions',source,credit:'China Customs and SAFE'});
  }else{
    const lines=[
      ['Customs goods surplus',c,0,c,'Goods crossing the border'],
      ['Coverage and valuation',g-c,c,g,'Difference between the two goods balances'],
      ['Balance of payments goods',g,0,g,'Goods changing ownership, on SAFE’s basis'],
      ['Services',services,g,g+services,'Includes travel ('+money(travel,true)+') and transport ('+money(transport,true)+')'],
      ['Primary income',primary,g+services,g+services+primary,'Investment income and compensation'],
      ['Secondary income',secondary,g+services+primary,g+services+primary+secondary,'Current transfers, including remittances'],
      ['Current account',current,0,current,'Official balance reported by SAFE']];
    const hi=Math.max(...lines.flatMap(a=>a.slice(2,4))),lo=Math.min(...lines.flatMap(a=>a.slice(2,4))),width=hi-lo||1;
    const bodyRows=lines.map(([name,v,start,stop,description],i)=>{
      const total=[0,2,6].includes(i);
      return `<div class="cs-walk ${total?'total':''}"><div>${name}<small>${description}</small></div>
        <div class="cs-bar"><b style="background:var(--im-${total?'ink':v<0?'blue':'red'});left:${100*(Math.min(start,stop)-lo)/width}%;width:${100*Math.abs(stop-start)/width}%"></b></div>
        <strong>${bn(v,!total)}</strong></div>`;
    }).join('');
    download=[['Four quarters ending','Customs goods USD bn','SAFE goods','Services','Primary income','Secondary income','Current account','Travel (within services)','Transport (within services)'],...D.account];
    chart={type:'rank',title:'China’s current account',sub,items:lines.map(([n,v])=>[n,v]),credit:'China Customs and SAFE'};
    body=`<div class="cs-bridge">${bodyRows}</div>`+srcLine(source);
  }
  return heading(title,sub,options('show',mode,{bridge:'Breakdown',history:'History'}))+
    stats(stat('Customs goods',big(c),'Border records'),stat('Current account',big(current),'Goods, services and income','hot'),stat('Difference',money(current-c,true),'Current account less customs'))+
    body+note('SAFE tracks transfers of ownership. Customs records goods crossing the border and includes freight and insurance in imports. The difference also reflects coverage and timing. SAFE changed its goods reporting method in 2022. Components may differ slightly from the published total due to rounding.')+
    strip('Travel',`China received ${num(travel)} billion dollars ${travel<0?'less':'more'} from nonresidents than its residents spent abroad. Travel is already counted in services.`);
}
function methods(){
  const y=keys(D.products.ytd).find(k=>D.products.ytd[k].every(t=>t.chips));
  const periods=tab==='adjustments'||tab==='products'?windowData('products',tab==='adjustments'):null;
  const ck=periods?.k||y;
  const chipUrls=ck?[ck,prior(ck)].flatMap(k=>(S.links[k]||[]).map((url,i)=>external(i===0&&periods?.field==='ytd'&&S.extraChip[k]||url,period(k)+' · '+(i?'imports':'exports')))):[];
  const dates=[['Goods',latest],['Products',D.latestProducts],['Partners',D.latestPartners],['Gold',D.goldEnd],['Chips',D.chipEnd],['Trade indices',last(D.volumes)[0]],['Current account',last(D.account)[0]]];
  $('#cs-method div').innerHTML=`<dl>${dates.map(([t,k])=>`<div><dt>${t}</dt><dd>${period(k)}</dd></div>`).join('')}</dl>
  <p>Each source is checked separately. A failed check leaves the previous observations in place. Month and year-to-date comparisons need the same period in both years.</p>
  <h3>Goods and GDP</h3>
  <p>Exports less imports, in current US dollars. The headline uses ${external(S.bulletin,'China Customs monthly totals')} and the ${external(S.customs,'latest release')}. Observations after ${period(D.through)} are preliminary. If January and February arrive together, January equals the two-month total less February when both are published. For GDP shares, annual exports and imports are from ${external(S.comtrade,'UN Comtrade')} with China as reporter and the world as partner. We use SITC Revision 3 through 2006 and Revision 4 from 2007. Calendar-year GDP shares use ${external(S.gdp,'IMF World Economic Outlook')} nominal GDP.</p>
  <h3>What gets removed?</h3>
  <p>${external('https://www.cfr.org/articles/is-chinas-surplus-really-shrinking','Brad Setser’s analysis')} inspired these comparisons. We use our own definitions. Removing a product adds its imports back and subtracts its exports. This measures its direct contribution in dollars. It cannot isolate a price shock or predict how trade would change without that product.</p>
  <p>Manufactures use Standard International Trade Classification sections 5–8 less division 68. They exclude nonmonetary gold, which is in section 9. Petroleum includes oil and related products (33). The other filters use coal and coke (32), gas (34), ores and scrap (28), and nonferrous metals (68). Product and partner views use the cumulative or monthly figures from Customs tables 3 and 2. Later revisions to the headline series can differ.</p>
  <p>Integrated circuits use Customs tables 13 and 14. For 2025 we also use Huajing’s customs reports and WIND via Hualian Futures. Some amounts are rounded. ${chipUrls.join(' · ')}</p>
  <p>Gold covers unwrought and semi-manufactured nonmonetary gold (HS 710812 and 710813). It excludes powder, ore, jewelry and monetary gold. We use ${external(S.gold.annual,'UN Comtrade')} calendar years as a check. The adjustments use monthly customs figures from ${external(S.gold.CD[0],"ChinaData")} through September 2025, then ${S.gold.HS.map((s,i)=>external(s,'HSGuiLei '+(i?'710813':'710812'))).join(', ')} and ${S.gold.GT.map((s,i)=>external(s,'GTradeData '+(i?'710813':'710812'))).join(', ')}. The data provider changes in October 2025. Some months are rounded and sums can differ from the annual figures.</p>
  <h3>Partners and real trade</h3>
  <p>EU-27 excludes the UK and ASEAN-10 excludes Timor-Leste throughout. Africa and Latin America follow Customs definitions. Other is the remainder. For missing cumulative cells we use the following month’s cumulative figure less its monthly flow, or sum eight regional and residual rows for total imports when available.</p>
  <p>${external(S.volume,'CPB')} volume and unit-value indices are averaged over three months, then compared with the same period a year earlier or the full 2019 average. Rest of world exports are estimated using fixed ${D.base} export weights. These comparisons use different units from the dollar balances.</p>
  <h3>Balance of payments</h3>
  <p>Four-quarter sums from China’s ${external(S.bop,'State Administration of Foreign Exchange')}. SAFE ${external('https://www.safe.gov.cn/en/2026/0717/2441.html','changed how it measures goods trade')} in 2022. Customs and SAFE goods are alternative starting points. Services and income are added only to SAFE goods.</p>`;
}


function save(blob,ext){
  if(!blob)throw Error('Download unavailable');
  const a=document.createElement('a'),url=URL.createObjectURL(blob);
  a.download='china-surplus-'+tab+'.'+ext;
  a.href=url;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function saveCSV(values=download){
  const csv=values.map(row=>row.map(v=>typeof v==='number'?Number(v.toFixed(6)):'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n');
  save(new Blob(['\uFEFF'+csv],{type:'text/csv;charset=utf-8'}),'csv');
}
async function saveChart(spec=chart){
  const chart=spec,ranked=chart.type==='rank'||chart.type==='bridge';
  const w=1200,h=ranked?Math.max(530,260+chart.items.length*49):810;
  const cn=document.createElement('canvas');cn.width=2*w;cn.height=2*h;
  const ctx=cn.getContext('2d');ctx.scale(2,2);
  const red='#c1361a',blue='#146785',ink='#101f2b',mut='#515d65',rule='#d0d3d1';
  function word(s,x,y,font,color=ink,limit=w-104,right=false){
    ctx.textAlign=right?'right':'left';ctx.fillStyle=color;ctx.font=font;ctx.fillText(s,x,y,limit);
  }
  function rect(x,y,width,height,fill){ctx.fillStyle=fill;ctx.fillRect(x,y,width,height);}
  rect(0,0,w,h,'#fdfcf8');rect(52,33,32,4,red);
  word('THE IMBALANCE',98,42,'650 19px Inter',red);
  word(chart.title,50,105,'600 48px "Source Serif 4"');
  word(chart.sub,52,145,'22px Inter',mut);
  if(chart.type==='shocks'){
    ['2001–07','2019–25'].forEach((when,i)=>{
      const amount=chart.items[4][i+1],top=194+105*i;
      word(when,52,top+45,'600 30px Inter');
      rect(237,top,782,57,'#e8e8e1');
      rect(237,top,782*amount/100,57,i?red:blue);
      word(pct(amount),1145,top+44,'600 42px "Source Serif 4"',i?red:blue,123,true);
    });
    rect(52,409,w-104,1,rule);
    word('Changes in export volumes',52,454,'600 26px "Source Serif 4"');
    word('2001–07',880,454,'600 21px Inter',blue,140,true);
    word('2019–25',1145,454,'600 21px Inter',red,140,true);
    [0,2,3].forEach((j,i)=>{
      const [label,a,b]=chart.items[j];
      word(label,52,507+i*55,'500 22px Inter');
      word(pct(a,1,i<2),880,507+i*55,'600 23px Inter',ink,165,true);
      word(pct(b,1,i<2),1145,507+i*55,'600 23px Inter',ink,165,true);
    });
    word('China’s increase in goods exports divided by the increase in world goods exports.',52,694,'20px Inter',mut);
  }else if(chart.type==='bridge'){
    const hi=Math.max(...chart.items.flatMap(a=>a.slice(2))),lo=Math.min(...chart.items.flatMap(a=>a.slice(2)));
    const coord=v=>401+610*(v-lo)/(hi-lo||1);
    const step=(h-255)/chart.items.length;
    chart.items.forEach(([n,v,a,b],i)=>{
      const y=175+step*(i+.5),main=i===0||i===chart.items.length-1;
      word(n,53,y+7,'500 22px Inter',ink,333);
      rect(coord(0),y-step/2,1,step,rule);
      rect(coord(Math.min(a,b)),y-10,Math.abs(coord(b)-coord(a)),20,main?ink:v<0?blue:red);
      word(bn(v,true),1145,y+7,'600 22px Inter',ink,120,true);
    });
  }else if(ranked){
    const mx=Math.max(0,...chart.items.map(t=>t[1])),mn=Math.min(0,...chart.items.map(t=>t[1])),range=mx-mn||1;
    const origin=423-585*mn/range;
    const step=(h-255)/chart.items.length;
    chart.items.forEach(([n,v],i)=>{
      const y=175+step*(i+.5),bar=v*585/range;
      word(n,53,y+7,'500 22px Inter',ink,349);
      rect(origin-1,y-step/2,2,step,rule);
      rect(origin+Math.min(0,bar),y-10,Math.abs(bar),20,v<0?blue:red);
      word(bn(v),1145,y+7,'600 22px Inter',ink,122,true);
    });
  }else{
    let dx=52;
    chart.names.forEach((n,i)=>{
      rect(dx,182,27,4,[red,blue,ink][i]);word(n,dx+36,191,'500 19px Inter');
      dx+=ctx.measureText(n).width+88;
    });
    const {svg}=plotSVG(1110,496,true);
    const image=new Image();
    image.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="2220" height="992" viewBox="0 0 1110 496">${svg}</svg>`);
    await image.decode();ctx.drawImage(image,40,215,1110,496);
  }
  rect(52,h-65,w-104,1,rule);
  word('Source · '+chart.credit,52,h-28,'18px Inter',mut,760);
  word('theimbalance.net/china-surplus',w-52,h-28,'500 18px Inter',ink,325,true);
  save(await new Promise(resolve=>cn.toBlob(resolve,'image/png')),'png');
}
const renderers={overview,adjustments,products:()=>breakdown(false),partners:()=>breakdown(true),volumes,account};
function render(focus){
  const [hash,q]=location.hash.slice(1).split('?');
  params=new URLSearchParams(q);
  tab=Object.hasOwn(renderers,hash)?hash:'overview';
  tabs.forEach(a=>{if(a.dataset.tab===tab)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  chart=download=extra=null;
  view.innerHTML=renderers[tab]();
  methods();
  draw();
  if(focus)$(focus)?.focus({preventScroll:true});
}
function update(key,value,focus){
  params.set(key,value);
  history.replaceState(null,'','#'+tab+'?'+params.toString());
  render(focus);
}
view.addEventListener('change',e=>{
  const t=e.target;
  if(t.matches('select'))update(t.dataset.key,t.value,'select[data-key="end"]');
  if(t.matches('input[data-exclude]')){
    const checked=Array.from(view.querySelectorAll('input:checked'),el=>el.dataset.exclude);
    update('remove',checked.join(','),`input[data-exclude="${t.dataset.exclude}"]`);
  }
});
view.addEventListener('click',async e=>{
  const b=e.target.closest('button');
  if(!b)return;
  const {action,key,val}=b.dataset;
  if(key){update(key,val,`button[data-key="${key}"][data-val="${val}"]`);return;}
  const initial=b.textContent;
  try{
    if(action==='link'){await navigator.clipboard.writeText(location.href);b.textContent='Link copied';}
    if(action==='extraChart')await saveChart(extra);
    if(action==='extraData')saveCSV(extra.data);
    if(action==='png')await saveChart();
    if(action==='csv')saveCSV();
  }catch(error){
    if(action==='link')window.prompt('Copy this link',location.href);
    else b.textContent='Export failed';
  }
  setTimeout(()=>{b.textContent=initial;},1800);
});
const nav=$('.cs-tabs');
window.addEventListener('hashchange',()=>{
  render();
  if(nav.getBoundingClientRect().top<0)nav.scrollIntoView({block:'start'});
});
new ResizeObserver(()=>draw()).observe(view);
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',draw);
document.fonts.ready.then(draw);
render();
})();

