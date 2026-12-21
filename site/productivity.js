(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const data = JSON.parse($('tracker-data').textContent);
  const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  const pages = {
    productivity: ['Productivity', 'M3 3v18h18M6 15l5-6 4 3 6-8'],
    adoption: ['AI use', 'M14 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M8 3a4 4 0 1 0 .01 0M16 4a4 4 0 0 1 0 7.7M17 14a5 5 0 0 1 5 5v2'],
    industries: ['Industries','M3 21V4h11v17m0-12h7v12M1 21h22M7 8h3m-3 4h3m-3 4h3m7-3h1m-1 4h1'],
    drivers: ['Growth drivers','M3 20h18M5 16v-6h3v6zm6 0V4h3v12zm6 0V8h3v8z'],
    comparison: ['Pay & investment','M3 4v16h18M6 8h13l-3-3m3 3-3 3M6 15h10']
  };
  const short = {productivity:'Productivity',adoption:'AI use',industries:'Industries',drivers:'Drivers',comparison:'Pay & IT'};
  const ranges = {'2023':'Since Q4 2023','2022':'Since Q4 2022','2019':'Since Q4 2019',year:'Past year'};
  const periods = [['from','Start date',ranges],['against','Compare with',{base:'2004–19 trend',recent:'2010–19 trend',boom:'1996–2003 trend'}]];
  const config = {
    productivity:periods,
    adoption:[['measure','Survey question',{use:'Use at work',saved:'Time saved'}]],
    industries:[['wave','Survey period',{four:'4-quarter average',one:'Single quarter'}]],
    drivers:periods,
    comparison:[['pair','Series',{pay:'Real pay',investment:'Investment',...(data.coherent?{inputs:'Output & hours'}:{}),business:'Corporate sector'}],['from','Start date',ranges]]
  };
  const num = (v, digits=2) => (Math.abs(v)<0.5*10**(-digits)?0:v).toFixed(digits).replace('-','−');
  const pct = (v, d=2) => num(v,d)+'%';
  const yearly = v => Math.abs(v)<.005?'held steady':(v<0?'fell ':'grew ')+pct(Math.abs(v))+' a year';
  const sign = (v,d=2) => (v>=0.5*10**(-d)?'+':'')+num(v,d);
  const pp = (v,d=2) => sign(v,d)+' pp';
  const src = (k,text) => `<a class="external" href="${data.sources[k].url}">${text}</a>`;
  const metric = (name, v, context='') => `<div class="metric"><div class="eyebrow">${name}</div><strong>${v}</strong>${context?`<p>${context}</p>`:''}</div>`;
  const item = (name,v) => `<div class="entry"><span>${name}</span><b>${v}</b></div>`;
  const explanation = text => `<p class="insight">${text}</p>`;
  const seriesRows = r => r.labels.map((l,i)=>[l,...r.series.map(s=>s[i])]);
  const views = Object.keys(pages);
  const filters = Object.values(config).flat();
  let view, state, table, figure, query;
  const urlFor = (name, options={}) => {
    const params = new URLSearchParams({view:name,...state,...options,...(table?{display:'table'}:{})});
    return '?' + params.toString() + '#views';
  };
  function drawView(){
    query = location.search;
    const params = new URLSearchParams(query);
    view = views.includes(params.get('view')) ? params.get('view') : 'productivity';
    state = params.get('growth')==='annual'?{growth:'annual'}:{};
    // Keep the time window and other choices through tab changes, deep links and Back.
    for(const [key,,choices] of filters){
      if(Object.hasOwn(choices,params.get(key))) state[key]=params.get(key);
    }
    table = params.get('display')==='table';
    $('views').innerHTML = views.map(k=>`<a href="${urlFor(k)}" data-tab="${k}" ${k===view?'aria-current="page"':''}>${svg(pages[k][1])}<span class="wide">${pages[k][0]}</span><span class="narrow">${short[k]}</span></a>`).join('');
    $('options').innerHTML = config[view].map(([id,title,options])=>{
      // Numeric-looking years sort ascending in JS; always lead with Q4 2023.
      const keys = options===ranges ? ['2023','2022','2019','year'] : Object.keys(options);
      state[id] ??= keys[0];
      return `<label><select id="${id}" aria-label="${title}" title="${title}">${keys.map(k=>`<option value="${k}" ${state[id]===k?'selected':''}>${options[k]}</option>`).join('')}</select>${svg('m6 9 6 6 6-6')}</label>`;
    }).join('');
    update();
  }
  function remember(){
    const params = new URLSearchParams({view,...state,...(table?{display:'table'}:{})});
    query='?'+params.toString();
    history.replaceState(null,'',query);
  }
  $('options').addEventListener('change',e=>{
    state[e.target.id]=e.target.value;
    remember(); update();
  });
  $('trend-type').onclick=e=>{
    const button=e.target.closest('button');
    if(!button)return;
    if(button.value==='annual')state.growth='annual';else delete state.growth;
    remember();update();
  };
  $('display').onclick=()=>{table=!table;remember();update()};
  $('app').addEventListener('click',e=>{
    const link=e.target.closest('a[data-tab]');
    if(!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button) return;
    e.preventDefault();
    const move=link.closest('#related, #cross-checks');
    history.pushState(null,'',link.href.split('#')[0]);
    drawView();
    $('views').querySelector('[aria-current]').focus({preventScroll:true});
    if(move || $('views').getBoundingClientRect().top < 0) $('views').scrollIntoView({block:'start'});
  });
  window.addEventListener('popstate',()=>{if(location.search!==query)drawView()});
  const nav=document.querySelector('.th-nav');
  if(nav){
    const btn=document.createElement('button');
    btn.type='button';
    btn.className='site-toggle';
    btn.setAttribute('aria-controls','site-links');
    btn.setAttribute('aria-expanded','false');
    btn.innerHTML='Menu '+svg('M3 6h18M3 12h18M3 18h18');
    nav.id='site-links';
    nav.before(btn);
    btn.onclick=()=>btn.setAttribute('aria-expanded',String(btn.getAttribute('aria-expanded')!=='true'));
    nav.addEventListener('keydown',e=>{
      if(e.key==='Escape'){btn.setAttribute('aria-expanded','false');btn.focus()}
    });
  }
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

  function matchingQuarters(r){
    const u=data.adoption.use;
    const overlap=u.labels.map((q,i)=>[r.labels.indexOf(q),u.series[0][i]]).filter(([j,v])=>j>=0 && v!=null);
    if(overlap.length<2) return '';
    const [a,start]=overlap[0], [b,end]=overlap.at(-1);
    const rate=100*(( (100+r.series[0][b])/(100+r.series[0][a]) )**(4/(b-a))-1);
    return `<span class="matched">From ${r.labels[a]} to ${r.labels[b]}, ${src('ai_use_work','reported AI use at work')} went from <b>${pct(start,1)} to ${pct(end,1)}</b>. Output per hour ${yearly(rate)} over those same quarters.</span>`;
  }
  function rollingGrowth(r){
    const years=data.annualGrowth, rate=years.current, ref=r.trend;
    const label='Year ending '+r.end;
    const prev='Year ending '+years.priorEnd;
    const verb=years.prior.toFixed(2)===rate.toFixed(2)?'held steady at':years.difference<0?'slowed to':'rose to';
    const comparison=years.prior.toFixed(2)===rate.toFixed(2)?'':' from '+pct(years.prior)+' a year earlier';
    const lines=[r.labels.map(q=>years.rates[q]),r.labels.map(()=>ref)];
    const chart={labels:r.labels,series:lines};
    const history=data.trends['year-'+state.against];
    return {
      headline:`In the year to ${r.end}, productivity growth ${verb} ${pct(rate)}${comparison}. The ${r.era} average was ${pct(ref)}.`,
      title:'Growth in output per hour', units:`Change from a year earlier · ${r.start} to ${r.end} · U.S. nonfarm businesses`,
      r:chart,names:['Four-quarter growth',r.era+' trend'],rows:seriesRows(chart),
      rail:metric('Annual growth',pct(rate),label)+item(prev,pct(years.prior))+item('Change in pace',pp(years.difference))
        +item('Gap vs. '+r.era,pp(rate-ref))
        +explanation(`Growth reached this rate or higher in <b>${history.faster} of ${history.history.length}</b> overlapping four-quarter periods in ${r.era}.`),
      foot:`${src('oph','Bureau of Labor Statistics')} via FRED · Each point compares output per hour with the same quarter one year earlier. The start date sets the visible range. The latest rate is independent of that choice.`
    };
  }
  function pace(){
    const r = data.trends[state.from+'-'+state.against];
    if(state.growth==='annual')return rollingGrowth(r);
    const count=r.history.length;
    const note = count>1? `<div class="distribution">${histogram(r.history,r.rate)}
        <p>Growth was at least this fast in <b>${r.faster} of ${count}</b> overlapping ${r.length}-quarter periods in ${r.era}.</p></div>`
      : explanation(count===1?'Only the full benchmark spans the same number of quarters.':'This window is longer than the benchmark, so there are no equal-length periods to compare.');
    const level=Math.abs(r.levelGap)<.05?'within 0.05% of':pct(Math.abs(r.levelGap),1)+(r.levelGap>0?' above':' below');
    return {
      headline:`Output per hour ${yearly(r.rate)} from ${r.start} to ${r.end}, compared with ${pct(r.trend)} in ${r.era}. The data can’t tell us how much AI contributed.`,
      title:'Output per hour', units:`Cumulative change from ${r.start} to ${r.end} · U.S. nonfarm businesses`,
      r, names:['Actual',r.era+' trend'], rows:seriesRows(r),
      rail:metric('Annual growth',pct(r.rate),`${r.start} – ${r.end}`)
        +item(r.era+' trend',pct(r.trend))+item('Gap in annual growth',pp(r.gap))+note,
      foot:`${matchingQuarters(r)}${src('oph','Bureau of Labor Statistics')} via FRED &nbsp;·&nbsp; Output per hour ended <b>${level}</b> the level implied by the ${r.era} trend. The gap includes changes unrelated to AI.`
    }
  }
  function survey(){
    const use=state.measure==='use', r=data.adoption[state.measure];
    const y = r.yoy.map(v=>v===null?'Unavailable':pp(v,1));
    const mins = Math.round(r.series[0].at(-1)/100*40*60);
    const prior=use && r.series.every(a=>a.at(-5)!=null)
      ? `A year earlier, ${pct(r.series[0].at(-5),1)} reported any use for work and ${pct(r.series[1].at(-5),1)} used AI every workday.`
      : 'Both percentages cover all employed adults aged 18–64. Daily users are included in the first figure.';
    return {
      headline:use?`In ${r.end}, ${pct(r.series[0].at(-1),1)} of employed U.S. adults aged 18–64 reported using generative AI for work. ${pct(r.series[1].at(-1),1)} used it every workday in the previous week.`:
        `Workers estimated that AI saved ${pct(r.series[0].at(-1),1)} of all work hours in ${r.end}. Whether that time translated into more output depends on how workers used it.`,
      title:use?'Generative AI at work':'How much time do workers save?',
      precision:1,
      units:`${use?'Share of employed U.S. adults aged 18–64':'Share of total work hours saved, including nonusers'} · Through ${r.end}`,
      r, names:use?['Any use for work','Every workday last week']:['Self-reported hours saved'], rows:seriesRows(r),
      rail:metric(use?'Use AI for work':'Hours saved',pct(r.series[0].at(-1),1),r.end)
        +item(use?'Any use vs. a year ago':'Change over a year',y[0])
        +(use?item('Every workday',pct(r.series[1].at(-1),1))+item('Daily use vs. a year ago',y[1]):'')
        +explanation(use?prior:`That works out to about <b>${mins} minute${mins===1?'':'s'} per 40 hours</b> across all workers. Workers estimate how much longer the same work would have taken without AI.`),
      foot:`Real-Time Population Survey via FRED · ${use?src('ai_use_work','Any use')+' &nbsp; '+src('ai_daily_work','Daily use'):src('ai_timesave','Hours saved')} · Self-reported, without seasonal adjustment.`
    };
  }
  function industries(){
    const r=data.sectors, c=state.wave==='one'?2:1;
    const rows=r.rows.map(row=>[row[0],row[c],...row.slice(3)]).sort((a,b)=>b[1]-a[1]);
    const period=c===1?r.first+' – '+r.end:r.end;
    const top=rows.slice(0,3), bottom=rows.slice(3);
    const mean=group=>group.reduce((sum,row)=>sum+row[2],0)/group.length;
    const omit=group=>group.filter(row=>row[0]!=='Information');
    const tied=top.at(-1)[1]===bottom[0][1];
    const spread=mean(omit(top))-mean(omit(bottom));
    const noInfo=Math.abs(spread)<.05?'the groups are within 0.05 points of each other':
      `the change in growth is ${num(Math.abs(spread),1)} points ${spread>0?'larger':'smaller'} in the higher-use group`;
    const versus=group=>Math.abs(mean(group))<.05?'near':num(Math.abs(mean(group)),1)+' points '+(mean(group)>0?'above':'below');
    return {
      headline:tied?'Two industries tie at the midpoint of the AI use ranking. We show individual results only.':
        `From Q4 2023 to ${r.end}, productivity growth averaged ${versus(top)} the 2010–19 trend in the three industries using AI most and ${versus(bottom)} in the other three.`,
      title:'AI use and growth by industry', units:`AI use in ${period} · Annual growth in output per paid hour from Q4 2023 to ${r.end} vs. 2010–19`,
      names:['AI use','Change in annual growth','Growth since Q4 2023','2010–19 growth','Real value added growth','Paid hours growth'],
      unitsByColumn:['%','pp','%','%','%','%'], rows, type:'sectors',
      rail:metric('Highest reported use',pct(rows[0][1],1),rows[0][0])
        +item('Growth vs. own trend',pp(rows[0][2],1))
        +(tied?'':item('Higher-use group',pp(mean(top),1))+item('Lower-use group',pp(mean(bottom),1)))
        +explanation(`${tied?'':`Excluding Information, <b>${noInfo}</b>. `}Demand, hiring and investment also vary across these six industries. The comparison cannot isolate AI’s effect.`),
      foot:`Real-Time Population Survey · BEA · BLS via FRED &nbsp;·&nbsp; Output per hour is estimated from real value added and paid hours. <a href="#sources">See the matches ↓</a>`
    };
  }
  function accounting(){
    const r=data.drivers[state.from+'-'+state.against], tfp=r.rows.at(-1);
    const largest=r.rows.reduce((a,b)=>Math.abs(b[3])>Math.abs(a[3])?b:a);
    return {
      headline:`From ${r.start} to ${r.end}, business productivity growth was ${pct(r.total)} a year against ${pct(r.old)} in ${r.era}. ${largest[0]} made the biggest difference (${pp(largest[3])}).`,
      title:'Where productivity growth comes from',
      units:`Contributions in percentage points per year · ${r.start} to ${r.end} · Business sector`,
      type:'drivers', names:['Selected period',r.era,'Difference'], unitsByColumn:['pp','pp','pp'], rows:r.rows,
      rail:metric('Output per hour',pct(r.total),'SF Fed annual rate')+item(r.era+' rate',pct(r.old))
        +item('Growth gap',pp(r.total-r.old))+item('Without utilization changes',pp(r.excludingUtilization.gap))
        +explanation(`<b>Adjusted total factor productivity</b> contributed ${pp(tfp[1])} per year, compared with ${pp(tfp[2])} in ${r.era}. This is growth left after accounting for capital, workforce mix and intensity of use. Many factors besides AI can move it.`),
      foot:`${src('tfp','John Fernald, San Francisco Fed')} &nbsp;·&nbsp; The Fed covers the broader business sector and combines output and income data. The Productivity tab uses BLS figures for nonfarm businesses.`
    };
  }
  function comparison(){
    const k=state.pair, r=data.compare[k+'-'+state.from];
    const [title,keys,names,note]={
      pay:['Does pay keep up?',['oph','pay_nfb'],['Output per hour','Real hourly pay'],'Pay includes employer benefits and adjusts for consumer prices. Productivity uses output prices. Different prices can widen the gap even if workers’ share of income stays flat.'],
      inputs:['Output and hours worked',['output_nfb','hours_nfb'],['Real output','Hours worked'],'Productivity divides real output by hours worked. Subtracting the two growth rates gives only an approximation. The figure above uses the published productivity index.'],
      investment:['Business investment',['ipe_real','software_real'],['Information processing equipment','Software'],'These inflation-adjusted measures include general technology spending. They cannot isolate what businesses spent on AI.'],
      business:['Does the sector matter?',['oph','ophnfc'],['Nonfarm business','Nonfinancial corporations'],'The narrower corporate measure excludes financial firms and unincorporated businesses. Both series track output per hour.']
    }[k];
    const [first,second]=r.rates.map(yearly);
    const description={
      pay:`real hourly pay ${second} while output per hour ${first}.`,
      inputs:`real output ${first} and hours worked ${second}.`,
      investment:`real investment in information processing equipment ${first}. Real investment in software ${second}.`,
      business:`output per hour ${first} in nonfarm businesses and ${second} in nonfinancial corporations.`
    }[k];
    return {
      headline:`From ${r.start} to ${r.end}, ${description}`,
      title,units:`Cumulative change from ${r.start} to ${r.end} · ${k==='investment'?'Real private fixed investment':'United States'}`,
      r,names,rows:seriesRows(r),
      rail:metric('Annual growth',pct(r.rates[0]),names[0])+item(names[1],pct(r.rates[1]))
        +(k==='inputs'?item('Output per hour',pct(r.productivity)):item('Difference',pp(r.rates[0]-r.rates[1])))+explanation(note),
      foot:`${k==='investment'?'Bureau of Economic Analysis':'Bureau of Labor Statistics'} via FRED · ${keys.map((key,i)=>src(key,names[i])).join(' &nbsp; ')}`
    };
  }
  function crossChecks(){
    const benchmarks=['base','recent','boom'], starts=['2019','2022','2023','year'];
    const annual=state.growth==='annual', t=data.annualGrowth;
    const r=data.trends[state.from+'-'+state.against];
    const prevLabel=annual?'See cumulative growth':'See year-over-year growth';
    const d=data.drivers[(annual?'year':state.from)+'-'+state.against];
    const when=annual?'year':state.from;
    const cell=(from,against)=>{
      const g=data.trends[from+'-'+against].gap;
      const current=from===when&&against===state.against;
      const label=`Growth since ${data.trends[from+'-'+against].start} versus ${data.trends[from+'-'+against].era}, ${pp(g)}`;
      return `<td><a href="${urlFor('productivity',{from,against,growth:'total'})}" aria-label="${label}" ${current?'aria-current="true"':''} data-tab="productivity" class="${Math.abs(g)<.005?'flat':g>0?'above':'below'}">${sign(g)}</a></td>`;
    };
    return `<section class="checks-grid" aria-labelledby="check-dates"><h3 id="check-dates">Does the start date matter?</h3>
      <p>Annual growth through ${r.end} and its gap from each earlier trend, in percentage points. Select a gap to chart it.</p>
      <table><thead><tr><th scope="col">Start</th><th scope="col">Growth</th>${benchmarks.map(b=>`<th scope="col">${data.trends['2023-'+b].era}</th>`).join('')}</tr></thead>
      <tbody>${starts.map(s=>{
        const row=data.trends[s+'-base'];
        return `<tr><th scope="row">${row.start}</th><td>${pct(row.rate)}</td>${benchmarks.map(b=>cell(s,b)).join('')}</tr>`;
      }).join('')}</tbody></table>
      </section><section class="checks-notes">
      <h3>Is growth speeding up?</h3>
      <p>Annual growth in output per hour went from <b>${pct(t.prior)}</b> in ${t.priorEnd} to <b>${pct(t.current)}</b> in ${r.end} (${pp(t.difference)}).</p>
      <a data-tab="productivity" href="${urlFor('productivity',{growth:annual?'total':'annual'})}">${prevLabel} ↑</a>
      <h3>How much does utilization explain?</h3>
      <p>In the San Francisco Fed’s broader business data, growth from ${d.start} to ${d.end} differed from ${d.era} by <b>${pp(d.total-d.old)}</b>. After accounting for changes in labor effort and equipment use, the gap is <b>${pp(d.excludingUtilization.gap)}</b>.</p>
      <a data-tab="drivers" href="${urlFor('drivers',{from:when})}">See growth drivers →</a>
      </section>`;
  }
  function update(){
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
    $('display').innerHTML=table?svg(pages.productivity[1])+'Chart':svg('M3 4h18v16H3zM3 9h18M3 14h18M10 9v11')+'Table';
    $('related').innerHTML=links();
    renderChart();
  }
  function headers(){
    return [figure.type==='sectors'?'Industry':figure.type?'Component':'Quarter',...figure.names.map((v,i)=>v+' ('+(figure.unitsByColumn?.[i]||'%')+')')];
  }
  $('export').onclick=()=>{
    const csv=[['View',figure.title],['Measure',figure.units],['Last collection',data.checked],
      ['Source','https://theimbalance.net/productivity/'+location.search],[],headers(),...figure.rows];
    const rows=csv.map(row=>row.map(v=>typeof v==='number'?+v.toFixed(6):'"'+String(v??'').replaceAll('"','""')+'"').join(','));
    const url=URL.createObjectURL(new Blob(['\ufeff'+rows.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');
    const choices=config[view].map(([key])=>state[key]).join('-')+(view==='productivity'&&state.growth?'-annual':'');
    a.href=url; a.download='the-imbalance-'+view+'-'+choices+'-'+data.snapshot+'.csv';
    a.click(); setTimeout(()=>URL.revokeObjectURL(url),5000);
  };
  function renderChart(){
    const f=figure;
    $('legend').innerHTML='';
    if(table){
      $('plot').innerHTML=`<div class="scroll table-view" role="region" aria-label="${f.title}" tabindex="0">
        <table aria-labelledby="fig-title" aria-describedby="units"><thead><tr>${headers().map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${f.rows.map(row=>
        `<tr><th scope="row">${row[0]}</th>${row.slice(1).map(x=>`<td>${x===null?'—':num(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
      const area=$('plot').firstElementChild;
      if(area.scrollWidth>area.clientWidth) area.insertAdjacentHTML('beforebegin','<p class="hint">Scroll sideways for more columns →</p>');
    } else if(f.type) bars(f);
    else line(f);
  }


  function histogram(values,current){
    const lo=Math.min(...values,current), hi=Math.max(...values,current);
    const x=v=>6+(v-lo)/(hi-lo||1)*208;
    const bins=Array(24).fill(0);
    values.forEach(v=>bins[Math.min(23,Math.floor((x(v)-6)/208*24))]++);
    const max=Math.max(...bins);
    const note=`Historical annual growth ranged from ${pct(Math.min(...values))} to ${pct(Math.max(...values))}. The dot marks ${pct(current)}.`;
    return `<div class="hist"><svg viewBox="0 0 220 55" role="img" aria-label="${note}"><title>${note}</title>${bins.map((n,i)=>{
      const h=n*39/max;
      return `<rect x="${6+i*208/24}" y="${51-h}" width="6.9" height="${h}" fill="var(--soft-ink)"/>`;
    }).join('')}<path d="M3 52H217" stroke="var(--rule)"/><path d="M${x(current)} 7V54" stroke="var(--red)" stroke-width="2"/>
      <circle cx="${x(current)}" cy="6" r="3" fill="var(--red)"/></svg>
      <div aria-hidden="true"><span>${pct(lo,1)}</span><span>${pct(hi,1)}</span></div></div>`;
  }
  function bars(f){
    const isIndustry=f.type==='sectors';
    const names=isIndustry?['AI use','Growth vs. trend']:f.names.slice(0,2);
    const values=f.rows.flatMap(x=>isIndustry?[x[2]]:x.slice(1,3));
    const min=Math.min(...values,0),max=Math.max(...values,0),zero=-min/(max-min||1)*100;
    const cell=(v,i)=>{
      const use=isIndustry&&!i;
      const origin=use?0:zero;
      const width=use?v:Math.abs(v)/(max-min||1)*100;
      return `<div class="bar-cell"><div class="track"><i style="left:${origin}%;"></i><b style="left:${v<0?origin-width:origin}%;width:${width}%;background:var(--${i?'blue':'red'})"></b></div><span>${use?pct(v,1):pp(v,isIndustry?1:2)}</span></div>`;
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
    const left=inc<1||min<0?47:37, right=w-(compact?54:69), bottom=h-34;
    const x=i=>left+i/(n-1||1)*(right-left),y=v=>bottom-(v-lo)/(hi-lo||1)*(bottom-18);
    const grid=Array.from({length:ticks+1},(_,i)=>{
      const v=lo+i*inc, str=+v.toFixed(3);
      return `<path d="M${left} ${y(v)}H${right+1}" stroke="var(--${str?'rule':'axis'})" ${str?'stroke-dasharray="3 4"':''}/>
        <text x="${left-9}" y="${y(v)+4}" text-anchor="end">${String(str).replace('-','−')}%</text>`;
    }).join('');
    // Space date labels at regular quarter intervals. Reserve the last tick for the endpoint.
    const step=Math.max(1,Math.ceil((compact?67:86)*(n-1)/(right-left)));
    const ticksX=[0];
    for(let j=step;j<=n-1-step;j+=step)ticksX.push(j);
    if(n>1)ticksX.push(n-1);
    const count=ticksX.length;
    const dates=Array.from({length:count},(_,i)=>{
      const j=ticksX[i];
      return `<text x="${x(j)}" y="${h-9}" text-anchor="middle">${labels[j]}</text>`;
    }).join('');
    const pts=arr=>arr.map((v,i)=>v==null?'':`${!i||arr[i-1]==null?'M':'L'}${x(i)} ${y(v)}`).join('');
    const colors=['var(--red)','var(--blue)'];
    const labelY=series.map(a=>y(a.at(-1)));
    if(labelY.length===2 && Math.abs(labelY[0]-labelY[1])<24){
      const first=labelY[0]<=labelY[1]?0:1;
      const center=(labelY[0]+labelY[1])/2;
      labelY[first]=center-12;labelY[1-first]=center+12;
    }
    let fill='';
    if(view==='productivity'&&state.growth!=='annual'){
      const back=series[1].map((v,i)=>`L${x(i)} ${y(v)}`).reverse().join('');
      fill=`<defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><path d="M0 0V5" stroke="var(--red)" stroke-opacity=".26" stroke-width="1.25"/></pattern></defs>
      <path d="${pts(series[0])}${back}Z" fill="url(#hatch)"/>`;
    }
    const curves=series.map((a,i)=>{
      const c=colors[i], dashed=view==='productivity'&&i;
      return `<path d="${pts(a)}" fill="none" stroke="${c}" stroke-width="${i?2.2:3}" stroke-linecap="round" stroke-linejoin="round" ${dashed?'stroke-dasharray="6 6"':''}/>
        ${a.map((v,j)=>v==null||j<n-1&&(dashed||n>18)?'':`<circle cx="${x(j)}" cy="${y(v)}" r="${j===n-1?4.8:3.2}" fill="${c}" stroke="var(--paper)" stroke-width="1.5"/>`).join('')}
        <text class="end" x="${w-2}" y="${labelY[i]+5}" text-anchor="end" style="fill:${c}">${pct(a.at(-1),compact?1:f.precision)}</text>`;
    }).reverse().join('');
    $('legend').innerHTML=f.names.map((name,i)=>`<span class="${i&&view==='productivity'?'dashes':''}">${name}</span>`).join('');
    plot.innerHTML=`<div class="line" tabindex="0" role="slider" aria-label="Inspect quarterly values with arrow keys" aria-describedby="units" aria-valuemin="1" aria-valuemax="${n}" aria-valuenow="${n}">
      <svg aria-hidden="true" viewBox="0 0 ${w} ${h}">${grid}${dates}${fill}${curves}<g class="cross"></g></svg>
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
  function spark(values){
    const nums=values.filter(v=>v!==null), lo=Math.min(...nums), hi=Math.max(...nums);
    const path=values.map((v,i)=>v===null?'':`${i&&values[i-1]!=null?'L':'M'}${2+80*i/(values.length-1||1)} ${27-24*(v-lo)/(hi-lo||1)}`).join('');
    return `<svg class="spark" aria-hidden="true" viewBox="0 0 84 30"><path d="${path}"/></svg>`;
  }
  function links(){
    const from=view==='productivity'&&state.growth==='annual'?'year':(state.from||'2023'), r=data.adoption.use;
    const p=data.compare['pay-'+from], b=data.compare['inputs-'+from];
    const tiles=[
      ['adoption',{measure:'use'},'AI use at work',pct(r.series[0].at(-1),1),'of employed adults 18–64',r.end,r.series[0]],
      ...(data.coherent?[
        ['comparison',{pair:'inputs',from},'Real output',pct(b.rates[0]),'per year from '+b.start,b.end,b.series[0]],
        ['comparison',{pair:'inputs',from},'Hours worked',pct(b.rates[1]),'per year from '+b.start,b.end,b.series[1]]
      ]:[]),
      ['comparison',{pair:'pay',from},'Real hourly pay',pct(p.rates[1]),'per year from '+p.start,p.end,p.series[1]]
    ];
    return tiles.map(([dest,opt,label,value,note,end,values])=>
      `<a data-tab="${dest}" href="${urlFor(dest,opt)}"><div>${label}<span aria-hidden="true">→</span></div>
        <div><strong>${value}</strong>${spark(values)}</div><small>${note}${dest==='adoption'?' · ':' to '}${end}</small></a>`).join('');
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
