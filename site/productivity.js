(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const data = JSON.parse($('tracker-data').textContent);
  const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  const tabs = {
    productivity:['Productivity','Productivity'],
    comparison:['Output, hours & pay','Related data'],
    drivers:['Growth accounting','Accounting'],
    industries:['Industries','Industries'],
    adoption:['AI use survey','AI survey']
  };
  const views=Object.keys(tabs);
  const ranges={'5y':'5 years','10y':'10 years','20y':'20 years',all:'Full history',custom:'Custom dates'};
  const growth={annual:'Year over year',quarter:'Quarterly rate',three:'3-year rate',total:'Cumulative'};
  const pairs={
    ...(data.coherent?{inputs:'Output & hours'}:{}),
    pay:'Compensation',business:'Sector coverage',investment:'IT investment'
  };
  const defaultSpan=data.defaultYears+'y';
  const config={
    productivity:[['from','Chart range',ranges,defaultSpan]],
    comparison:[['pair','Series',pairs],['span','Chart range',{'5y':'5 years','10y':'10 years','20y':'20 years',all:'Full history'},'10y']],
    drivers:[['length','Length of each period',Object.fromEntries(Object.keys(data.drivers).map(y=>[y,y==='1'?'1 year':y+' years']))]],
    industries:[['sector','Industry measure',{activity:'Value added per hour',use:'Reported AI use'}]],
    adoption:[['measure','Survey question',{use:'Use at work',saved:'Estimated time saved'}]]
  };
  const num = (v, digits=2) => (Math.abs(v)<0.5*10**(-digits)?0:v).toFixed(digits).replace('-','−');
  const pct = (v, d=2) => num(v,d)+'%';
  const sign = (v,d=2) => (v>=0.5*10**(-d)?'+':'')+num(v,d);
  const pp = (v,d=2) => sign(v,d)+' pp';
  const src = (k,text) => `<a class="external" href="${data.sources[k].url}">${text}</a>`;
  const metric = (name, v, context='') => `<div class="metric"><div class="eyebrow">${name}</div><strong>${v}</strong>${context?`<p>${context}</p>`:''}</div>`;
  const item = (name,v) => `<div class="entry"><span>${name}</span><b>${v}</b></div>`;
  const explanation = text => `<p class="insight">${text}</p>`;
  const seriesRows = r => r.labels.map((l,i)=>[l,...r.series.map(s=>s[i])]);
  const last=a=>a[a.length-1];
  const rate=(a,b,n=4)=>100*Math.expm1(Math.log(b/a)*4/n);
  const qcode=l=>l.slice(3)+l.slice(0,2);
  const getIndex=(labels,q)=>labels.findIndex(l=>qcode(l)===q);
  const codeList=labels=>Object.fromEntries(labels.map(q=>[qcode(q),q]));
  const select=(id,title,options,current)=>`<label><select id="${id}" aria-label="${title}" title="${title}">${Object.entries(options).map(([key,name])=>`<option value="${key}" ${current===key?'selected':''}>${name}</option>`).join('')}</select>${svg('m6 9 6 6 6-6')}</label>`;
  const filters = Object.values(config).flat();
  let view, state, table, figure, query;
  function urlFor(name,options={}){
    const params=new URLSearchParams({view:name,...state,...options,...(table?{display:'table'}:{})});
    return '?'+params.toString()+'#views';
  }
  function drawView(){
    query=location.search;
    const params=new URLSearchParams(query);
    view=views.includes(params.get('view'))?params.get('view'):'productivity';
    state={};
    for(const [key,,choices] of filters){
      if(Object.hasOwn(choices,params.get(key)))state[key]=params.get(key);
    }
    if(Object.hasOwn(growth,params.get('growth')))state.growth=params.get('growth');
    // Old saved links can request a particular date. No date is an AI event marker.
    const old=params.get('from');
    if(/^(2019|2022|2023)$/.test(old)){
      state.from='custom';state.start=old+'Q4';state.growth??='total';
    }else if(old==='year'){
      state.from='custom';state.start=qcode(data.productivity.labels.at(-5));state.growth??='total';
    }
    for(const k of ['start','end'])if(getIndex(data.productivity.labels,params.get(k))>=0)state[k]=params.get(k);
    state.growth??='annual';
    table=params.get('display')==='table';
    $('views').innerHTML=views.map(k=>`<a href="${urlFor(k)}" data-tab="${k}" ${k===view?'aria-current="page"':''}><span class="wide">${tabs[k][0]}</span><span class="narrow">${tabs[k][1]}</span></a>`).join('');
    $('options').innerHTML=config[view].map(([id,title,options,initial])=>{
      state[id]??=initial||Object.keys(options)[0];
      return select(id,title,options,state[id]);
    }).join('');
    update();
  }
  function remember(){
    const params=new URLSearchParams({view,...state,...(table?{display:'table'}:{})});
    query='?'+params.toString();
    history.replaceState(null,'',query);
  }
  for(const area of ['options','dates']){
    $(area).addEventListener('change',e=>{
      const {id,value}=e.target;
      state[id]=value;
      if(id==='from'){
        if(value==='custom'){
          state.start=qcode(figure.r.labels[0]);
          state.end=qcode(last(figure.r.labels));
        }else{delete state.start;delete state.end;}
      }
      update();remember();
      if(area==='dates')$(id).focus({preventScroll:true});
    });
  }
  $('trend-type').onclick=e=>{
    const button=e.target.closest('button');
    if(!button)return;
    state.growth=button.value;
    update();remember();
  };
  $('display').onclick=()=>{table=!table;update();remember()};
  $('app').addEventListener('click',e=>{
    const link=e.target.closest('a[data-tab]');
    if(!link||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.button)return;
    e.preventDefault();
    const move=link.closest('#related,#cross-checks');
    history.pushState(null,'',link.href.split('#')[0]);
    drawView();
    $('views').querySelector('[aria-current]').focus({preventScroll:true});
    if(move||$('views').getBoundingClientRect().top<0)$('views').scrollIntoView({block:'start'});
  });
  window.addEventListener('popstate',()=>{if(location.search!==query)drawView()});

  // A stale build cannot regenerate its own server-side warning. Collection
  // dates are calendar days in Tokyo, independent of the reader's time zone.
  const checked=Date.parse(data.checked+'T00:00:00+09:00');
  $('collection-delay').hidden=!(Date.now()-checked>=5*86400000);
  const releases=$('releases');
  if(releases){
    // A reader may open a cached page after a listed U.S. release date.
    const parts=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts();
    const {year,month,day}=Object.fromEntries(parts.map(p=>[p.type,p.value]));
    const eastern=`${year}-${month}-${day}`;
    releases.querySelectorAll('time').forEach(t=>{if(t.dateTime<eastern)t.closest('li').remove()});
    releases.hidden=!releases.querySelector('li')||!$('collection-delay').hidden;
  }
  function openSources(industry=false){
    $('registry').open=true;
    const area=$('registry').querySelector('.scroll');
    area.scrollLeft=0;
    const first=area.querySelector('[id^="source-ai_ind_"]');
    area.scrollTop=industry && first? first.offsetTop-area.querySelector('thead').offsetHeight : 0;
  }
  document.querySelectorAll('a[href="#sources"]').forEach(a=>a.onclick=()=>openSources());
  if(location.hash==='#sources')openSources();

  function pace(){
    const {labels,levels}=data.productivity, mode=state.growth;
    const lag={annual:4,three:12,quarter:1,total:0}[mode];
    const custom=state.from==='custom';
    let end=custom?getIndex(labels,state.end):-1;
    if(end<lag+1)end=levels.length-1;
    const span=state.from==='all'?levels.length:(custom?data.defaultYears:parseInt(state.from,10))*4;
    let begin=custom?getIndex(labels,state.start):-1;
    if(begin<0)begin=end-span;
    begin=Math.max(lag,Math.min(begin,end-1));
    if(custom){
      state.start=qcode(labels[begin]);state.end=qcode(labels[end]);
      $('dates').hidden=false;
      $('dates').innerHTML=`<span>From</span>${select('start','First quarter shown',codeList(labels.slice(lag,end)),state.start)}<span>through</span>${select('end','Last quarter shown',codeList(labels.slice(begin+1)),state.end)}`;
    }
    const values=labels.slice(begin,end+1).map((q,i)=>{
      const k=begin+i;
      if(mode==='annual')return data.annualGrowth.rates[q];
      return lag?rate(levels[k-lag],levels[k],lag):100*(levels[k]/levels[begin]-1);
    });
    const r={labels:labels.slice(begin,end+1),series:[values]};
    const current=last(values), b=labels[end], a=labels[begin], years=mode==='three';
    const description={
      annual:'Change from the same quarter one year earlier',
      quarter:'Change from the previous quarter at an annual rate',
      three:'Annualized change over the preceding 12 quarters',
      total:'Total change from '+a
    }[mode];
    const names=[{annual:'Four-quarter growth',quarter:'Quarterly growth, annualized',three:'Three-year growth, annualized',total:'Cumulative change'}[mode]];
    const prior=end>=lag*2&&lag?rate(levels[end-2*lag],levels[end-lag],lag):null;
    const interval=lag?labels[end-lag]+' – '+b:a+' – '+b;
    const format=v=>pct(v);
    const comparison=prior===null?'':item('Period ending '+labels[end-lag],format(prior))+item('Difference',pp(current-prior));
    const annual=rate(levels[begin],levels[end],end-begin);
    const stat=lag?metric(mode==='annual'?'Four-quarter growth':'Annualized growth',format(current),interval)+comparison:
      metric('Total change',format(current),interval)+item('Annualized rate',pct(annual))+item('Quarters',end-begin);
    const head=lag?
      `${mode==='annual'?'Four-quarter growth':years?'Annualized three-year growth':'Annualized quarterly growth'} in output per hour was ${format(current)} in ${b}${prior===null?'':` and ${format(prior)} in ${labels[end-lag]}`}.`:
      `From ${a} to ${b}, output per hour changed by ${format(current)}, or ${pct(annual)} at an annual rate.`;
    return {
      headline:head,title:'Output per hour',units:`U.S. nonfarm businesses · ${description} · ${a} – ${b}`,
      r,names,rows:seriesRows(r),
      rail:stat+explanation('The BLS measures real output per hour worked. This series does not identify the contribution of AI.'),
      foot:`${src('oph','Bureau of Labor Statistics')} via FRED · OPHNFB · Seasonally adjusted · Calculated from published index levels.`
    };
  }
  function survey(){
    const use=state.measure==='use',r=data.adoption[state.measure];
    const y=r.yoy.map(v=>v===null?'Unavailable':pp(v,1));
    return {
      headline:use?'The Real-Time Population Survey asks employed adults about their use of generative AI at work.':'Survey respondents estimate how much longer the same tasks would have taken without generative AI.',
      title:use?'Reported use of generative AI':'Estimated time saved',
      precision:1,units:`${use?'Share of employed U.S. adults aged 18–64':'Share of total work hours, including nonusers'} · Survey waves from ${r.labels[0]} to ${r.end}`,
      r,names:use?['Use in current job','Every workday last week']:['Self-reported time saved'],rows:seriesRows(r),
      rail:metric(use?'Use in current job':'Reported time saved',pct(last(r.series[0]),1),r.end+' survey')
        +item('Change over a year',y[0])
        +(use?item('Every workday',pct(last(r.series[1]),1))+item('Daily use over a year',y[1]):'')
        +explanation(use?'Both percentages use all employed adults aged 18–64 as the denominator. The daily question refers to the preceding week.':'The estimate includes zero hours for nonusers. The survey does not measure changes in actual output.'),
      foot:`Real-Time Population Survey via FRED · ${use?src('ai_use_work','Current use')+' · '+src('ai_daily_work','Daily use'):src('ai_timesave','Estimated time saved')} · Self-reported, without seasonal adjustment.`
    };
  }
  function industries(){
    const r=data.sectors,use=state.sector==='use';
    const [end,prior]=use?[r.surveyEnd,r.surveyPrior]:[r.end,r.prior];
    const rows=use?r.use:r.rows;
    return {
      headline:use?'Survey estimates show the share of employed adults who report using generative AI in their current job.':
        'These estimates divide real value added by an index of paid payroll hours. Industry coverage and hours differ from the national BLS productivity measure.',
      title:use?'AI use by industry':'Real value added per paid hour',
      units:use?`Employed adults aged 18–64 · Survey waves in ${end} and ${prior}`:
        `Industry estimates · Four-quarter changes ending in ${end} and ${prior}`,
      names:use?[end,prior]:[end,prior,'Real value added, '+end,'Payroll hours, '+end],
      rows,type:'sectors',precision:use?1:2,
      rail:`<div class="industry-note"><h3>${use?'Survey coverage':'Industry coverage'}</h3><p>${use?
        'The survey samples workers. It does not link their responses to business output. Estimates for individual industries may vary across waves.':
        'These six categories are available in all three sources. Payroll hours include paid leave and exclude self-employed work.'}</p>
        <p>${use?'Each bar shows reported use in one survey wave.':'Each bar compares the indicated quarter with the same quarter one year earlier.'}</p></div>`,
      foot:`${use?'Real-Time Population Survey':'BEA real value added and BLS payroll hours'} via FRED · Most recent common quarter across six industries. <a href="#sources">Source series ↓</a>`
    };
  }
  function accounting(){
    const r=data.drivers[state.length];
    const current=r.start+' – '+r.end,prior=r.priorStart+' – '+r.priorEnd;
    return {
      headline:'The San Francisco Fed’s growth accounts separate business-sector labor productivity growth into four components.',
      title:'Contributions to growth in output per hour',
      units:`Business sector · Percentage points per year · ${current} compared with ${prior}`,
      type:'drivers',names:[current,prior,'Difference'],unitsByColumn:['pp','pp','pp'],rows:r.rows,
      rail:metric('Business productivity',pct(r.total),current)+item(prior,pct(r.prior))
        +item('Difference',pp(r.total-r.prior))
        +explanation('Adjusted total factor productivity (TFP) is the residual after accounting for capital, labor composition and utilization. It includes multiple influences and measurement error.'),
      foot:`${src('tfp','John Fernald, San Francisco Fed')} · Mean annualized quarterly log changes. This business-sector series combines output and income data and differs from the BLS nonfarm measure.`
    };
  }
  function comparison(){
    const k=state.pair, raw=data.compare[k];
    const [title,keys,names,note]={
      pay:['Productivity and compensation',['oph','pay_nfb'],['Output per hour','Real hourly compensation'],'Hourly compensation includes benefits. Compensation uses consumer prices, while real output uses output prices.'],
      inputs:['Real output and hours worked',['output_nfb','hours_nfb'],['Real output','Hours worked'],'Output per hour equals real output divided by hours worked. The productivity growth rate is calculated from the published index.'],
      investment:['Real business investment',['ipe_real','software_real'],['Information processing equipment','Software'],'These broad investment categories include many technologies. The data do not separately identify AI spending.'],
      business:['Output per hour by sector',['oph','ophnfc'],['Nonfarm business','Nonfinancial corporations'],'The nonfarm series covers all workers in that sector. The nonfinancial corporate series covers employees only.']
    }[k];
    const begin=state.span==='all'?4:Math.max(4,raw.labels.length-1-parseInt(state.span,10)*4);
    const r={labels:raw.labels.slice(begin),series:raw.levels.map(s=>s.slice(begin).map((x,i)=>100*(x/s[begin+i-4]-1)))};
    const [first,second]=r.series.map(last);
    const productivity=data.annualGrowth.rates[raw.end];
    return {
      headline:note,
      title,units:`Four-quarter change · ${k==='investment'?'Real private fixed investment':k==='business'?'United States':'Nonfarm businesses'} · ${r.labels[0]} – ${raw.end}`,
      r,names,rows:seriesRows(r),
      rail:metric(names[0],pct(first),'Year ending '+raw.end)+item(names[1],pct(second))
        +(k==='inputs'?item('Output per hour',pct(productivity)):'')
        +explanation('Each rate compares the same two quarters. Series are seasonally adjusted.'),
      foot:`${k==='investment'?'Bureau of Economic Analysis':'Bureau of Labor Statistics'} via FRED · ${keys.map((key,i)=>src(key,names[i])).join(' · ')}`
    };
  }
  function crossChecks(){
    const time=(a,b)=>`<span>${a} – ${b}</span>`;
    const value=(from,to,v)=>`<a data-tab="productivity" href="${urlFor('productivity',{growth:'total',from:'custom',start:qcode(from),end:qcode(to)})}">${pct(v)}${time(from,to)}</a>`;
    return `<section class="checks-grid" aria-labelledby="check-dates"><h3 id="check-dates">Growth over equal periods</h3>
      <p>Annualized growth in output per hour through ${data.annualGrowth.end}. Select a rate to inspect the period.</p>
      <table><thead><tr><th scope="col">Length</th><th scope="col">Latest period</th><th scope="col">Preceding period</th></tr></thead>
      <tbody>${data.horizons.map(r=>`<tr><th scope="row">${r.years} year${r.years===1?'':'s'}</th><td>${value(r.start,r.end,r.current)}</td><td>${value(r.priorStart,r.start,r.prior)}</td></tr>`).join('')}</tbody></table></section>
      <section class="checks-notes"><h3>How to read the comparison</h3>
      <p>Each row compares two consecutive periods of the same length. The periods in different rows overlap.</p>
      <p>Changes in output, hours, industry mix and business conditions can all affect the growth rate. These comparisons do not measure what growth would have been without AI.</p>
      <a data-tab="drivers" href="${urlFor('drivers')}">Growth accounting →</a></section>`;
  }

  function update(){
    $('dates').hidden=true;
    figure=({productivity:pace,adoption:survey,industries,drivers:accounting,comparison})[view]();
    const f=figure;
    $('headline').textContent=f.headline;
    $('views').querySelectorAll('a[data-tab]').forEach(a=>a.href=urlFor(a.dataset.tab));
    $('fig-title').textContent=f.title;
    $('units').textContent=f.units;
    $('reading').innerHTML=f.rail;
    $('trend-type').hidden=view!=='productivity';
    $('trend-type').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.value===(state.growth||'total')));
    $('cross-checks').hidden=view!=='productivity';
    $('cross-checks').innerHTML=view==='productivity'?crossChecks():'';
    $('foot').innerHTML=f.foot;
    $('foot').querySelectorAll('a[href="#sources"]').forEach(a=>a.onclick=()=>openSources(true));
    $('display').innerHTML=table?svg('M3 3v18h18M5 14l4-6 5 8 7-9')+'Chart':svg('M3 4h18v16H3zM3 9h18M3 14h18M10 9v11')+'Table';
    $('related').hidden=view!=='productivity';$('related').innerHTML=view==='productivity'?links():'';
    renderChart();
  }
  function headers(){
    return [figure.type==='sectors'?'Industry':figure.type?'Component':'Quarter',...figure.names.map((v,i)=>v+' ('+(figure.unitsByColumn?.[i]||'%')+')')];
  }
  $('export').onclick=()=>{
    const csv=[['View',figure.title],['Measure',figure.units],['Last collection',data.checked],
      ['Selection','https://theimbalance.net/productivity/'+location.search],['Source',figure.foot.replace(/<[^>]+>/g,'').replace(/&nbsp;/g,' ')],[],headers(),...figure.rows];
    const rows=csv.map(row=>row.map(v=>typeof v==='number'?+v.toFixed(6):'"'+String(v??'').replaceAll('"','""')+'"').join(','));
    const url=URL.createObjectURL(new Blob(['\ufeff'+rows.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');
    const choices=config[view].map(([key])=>state[key]).join('-')+(view==='productivity'?'-'+state.growth:'');
    a.href=url; a.download='the-imbalance-'+view+'-'+choices+'-'+data.snapshot+'.csv';
    a.click(); setTimeout(()=>URL.revokeObjectURL(url),5000);
  };
  function renderChart(){
    const f=figure;
    $('legend').innerHTML='';
    if(table){
      $('plot').innerHTML=`<div class="scroll table-view" role="region" aria-label="${f.title}" tabindex="0">
        <table aria-labelledby="fig-title" aria-describedby="units"><thead><tr>${headers().map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${(f.type?f.rows:[...f.rows].reverse()).map(row=>
        `<tr><th scope="row">${row[0]}</th>${row.slice(1).map(x=>`<td>${x===null?'—':num(x,f.precision)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
      const area=$('plot').firstElementChild;
      if(area.scrollWidth>area.clientWidth) area.insertAdjacentHTML('beforebegin','<p class="hint">Scroll sideways for more columns →</p>');
    } else if(f.type) bars(f);
    else line(f);
  }


  function bars(f){
    const isIndustry=f.type==='sectors';
    const names=f.names.slice(0,2);
    const values=f.rows.flatMap(x=>x.slice(1,3));
    const min=Math.min(...values,0),max=isIndustry&&state.sector==='use'?100:Math.max(...values,0),zero=-min/(max-min||1)*100;
    const cell=(v,i)=>{

      const origin=zero;
      const width=Math.abs(v)/(max-min||1)*100;
      return `<div class="bar-cell"><div class="track"><i style="left:${origin}%;"></i><b style="left:${v<0?origin-width:origin}%;width:${width}%;background:var(--${i?'muted':'blue'})"></b></div><span>${isIndustry?pct(v,f.precision):pp(v,2)}</span></div>`;
    };
    $('plot').innerHTML=`<div class="bars ${isIndustry?'sectors':'drivers'}" role="table" aria-label="${f.title}">
      <div class="bar-row" role="row"><span role="columnheader">${isIndustry?'Industry':'Contribution'}</span>${names.map(n=>`<span role="columnheader">${n}</span>`).join('')}</div>
      ${f.rows.map(row=>`<div class="bar-row" role="row"><b role="rowheader">${row[0]}</b><div role="cell">${cell(row[1],0)}</div><div role="cell">${cell(row[2],1)}</div></div>`).join('')}</div>`;
  }
  function line(f){
    const {labels,series}=f.r;
    const n=labels.length, plot=$('plot');
    const w=Math.max(230,Math.floor(plot.clientWidth)), compact=w<485;
    const h=compact?245:286;
    const values=series.flat().filter(x=>x!=null);
    const min=Math.min(0,...values),max=Math.max(0,...values);
    const target=(max-min||1)/5;
    const base=10**Math.floor(Math.log10(target));
    const inc=[1,1.5,2,2.5,3,4,5,7.5,10].find(k=>k*base>=target)*base;
    const lo=Math.floor(min/inc)*inc,hi=Math.ceil(max/inc)*inc||inc;
    const ticks=Math.round((hi-lo)/inc);
    const left=inc<1||min<0?47:37, right=w-(compact?61:72), bottom=h-34;
    const x=i=>left+i/(n-1||1)*(right-left),y=v=>bottom-(v-lo)/(hi-lo||1)*(bottom-18);
    const grid=Array.from({length:ticks+1},(_,i)=>{
      const v=lo+i*inc, str=+v.toFixed(3);
      return `<path d="M${left} ${y(v)}H${right+1}" stroke="var(--${str?'rule':'axis'})" ${str?'stroke-dasharray="3 4"':''}/>
        <text x="${left-9}" y="${y(v)+4}" text-anchor="end">${String(str).replace('-','−')}%</text>`;
    }).join('');
    // Space date labels at regular quarter intervals. Reserve the last tick for the endpoint.
    const yearTicks=n>=37;
    const step=yearTicks?4*Math.ceil((compact?45:60)*(n-1)/(right-left)/4):Math.max(1,Math.ceil((compact?67:86)*(n-1)/(right-left)));
    const ticksX=[0];
    for(let j=step;j<=n-1-step;j+=step)ticksX.push(j);
    if(n>1)ticksX.push(n-1);
    const count=ticksX.length;
    const dates=Array.from({length:count},(_,i)=>{
      const j=ticksX[i];
      return `<text x="${x(j)}" y="${h-9}" text-anchor="middle">${yearTicks?labels[j].slice(3):labels[j]}</text>`;
    }).join('');
    const pts=arr=>arr.map((v,i)=>v==null?'':`${!i||arr[i-1]==null?'M':'L'}${x(i)} ${y(v)}`).join('');
    const colors=['var(--blue)','var(--red)'];
    const labelY=series.map(a=>y(a.at(-1)));
    if(labelY.length===2 && Math.abs(labelY[0]-labelY[1])<24){
      const first=labelY[0]<=labelY[1]?0:1;
      const center=(labelY[0]+labelY[1])/2;
      labelY[first]=center-12;labelY[1-first]=center+12;
    }
    const curves=series.map((a,i)=>{
      const c=colors[i];
      return `<path d="${pts(a)}" fill="none" stroke="${c}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        ${a.map((v,j)=>v==null||j<n-1&&n>18?'':`<circle cx="${x(j)}" cy="${y(v)}" r="${j===n-1?4.8:3.2}" fill="${c}" stroke="var(--paper)" stroke-width="1.5"/>`).join('')}
        <text class="end" x="${w-2}" y="${labelY[i]+5}" text-anchor="end" style="fill:${c}">${pct(a.at(-1),f.precision)}</text>`;
    }).reverse().join('');
    $('legend').innerHTML=f.names.map((name,i)=>`<span>${name}</span>`).join('');
    plot.innerHTML=`<div class="line" tabindex="0" role="slider" aria-label="Inspect quarterly values with arrow keys" aria-describedby="units" aria-valuemin="1" aria-valuemax="${n}" aria-valuenow="${n}">
      <svg aria-hidden="true" viewBox="0 0 ${w} ${h}">${grid}${dates}${curves}<g class="cross"></g></svg>
      <div class="tip" hidden></div></div>`;
    const box=plot.querySelector('.line'), tip=box.querySelector('.tip'), cross=box.querySelector('.cross');
    let pos=n-1;
    function inspect(j,show=true){
      pos=Math.min(n-1,Math.max(0,j));
      const vals=series.map(s=>s[pos]==null?'No reading':pct(s[pos],f.precision));
      box.setAttribute('aria-valuenow',pos+1);
      box.setAttribute('aria-valuetext',labels[pos]+', '+f.names.map((nm,i)=>nm+' '+vals[i]).join(', '));
      tip.hidden=!show;
      cross.innerHTML=show?`<path d="M${x(pos)} 10V${bottom}" stroke="var(--muted)" stroke-dasharray="3 3"/>`+
        series.map((s,i)=>s[pos]==null?'':`<circle cx="${x(pos)}" cy="${y(s[pos])}" r="5.5" stroke="var(--paper)" stroke-width="2" fill="${colors[i]}"/>`).join(''):'';
      if(!show)return;
      tip.innerHTML=`<b>${labels[pos]}</b>`+f.names.map((nm,i)=>item(nm,vals[i])).join('');
      tip.style.left=Math.min(w-tip.offsetWidth,Math.max(0,x(pos)>w/2?x(pos)-tip.offsetWidth-14:x(pos)+14))+'px';
      tip.style.top=(y(series[0][pos]??0)<h*.45?h-tip.offsetHeight-40:6)+'px';
    }
    inspect(pos,false);
    box.onfocus=()=>inspect(pos);
    box.onblur=()=>inspect(pos,false);
    box.onpointerleave=e=>{if(e.pointerType==='mouse')inspect(pos,false)};
    box.onpointermove=box.onpointerdown=e=>{
      const b=box.getBoundingClientRect();
      inspect(Math.round(((e.clientX-b.left)*w/b.width-left)/(right-left)*(n-1)));
    };
    box.onkeydown=e=>{
      const keys={ArrowLeft:pos-1,ArrowRight:pos+1,ArrowUp:pos+1,ArrowDown:pos-1,Home:0,End:n-1,Escape:pos};
      if(Object.hasOwn(keys,e.key)){e.preventDefault();inspect(keys[e.key],e.key!=='Escape')}
    };
  }
  function links(){
    const cards=[
      ...(data.coherent?[['inputs','Real output',0],['inputs','Hours worked',1]]:[]),
      ['pay','Real hourly compensation',1],['business','Output per employee hour',1]
    ];
    return cards.map(([key,title,index])=>{
      const r=data.compare[key],v=r.levels[index],yoy=rate(v.at(-5),last(v));
      return `<a data-tab="comparison" href="${urlFor('comparison',{pair:key})}"><div>${title}<span aria-hidden="true">→</span></div><strong>${pct(yoy)}</strong><small>Year to ${r.end} · ${key==='business'?'Nonfinancial corporations':'Nonfarm business'}</small></a>`;
    }).join('');
  }
  try {
    $('app').hidden=false;
    $('plain').hidden=true;
    drawView();
    let width=$('graphic').clientWidth;
    new ResizeObserver(()=>{
      if($('graphic').clientWidth!==width){width=$('graphic').clientWidth;renderChart()}
    }).observe($('graphic'));
  } catch(error){
    $('app').hidden=true; $('plain').hidden=false; console.error(error);
  }
})();
