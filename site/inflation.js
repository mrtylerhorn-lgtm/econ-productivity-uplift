function inflationPage(){
  const a=D.inflation, latest=d=>Object.keys(d).sort().at(-1);
  const coreGroup=ten.filter(c=>get(c,'core'));
  const latestAll=latest(a.median), latestRise=latest(a.rising);
  const coreWeight=coreGroup.reduce((total,c)=>total+a.weights[c],0);
  // The headline comparator in the core panel must have exactly the same
  // countries, months and denominator as the core calculation.
  const matched={}, core={};
  for(const [p,v] of Object.entries(a.core)){
    if(coreWeight&&coreGroup.every(c=>val(get(c,'cpi'),p)!=null)){
      matched[p]=+((coreGroup.reduce((sum,c)=>sum+val(get(c,'cpi'),p)*a.weights[c],0))/coreWeight).toFixed(4);
      core[p]=v;
    }
  }
  const percent=x=>x==null?'—':num(x)+'%';
  const metricBlock=(label,value,date,href)=>`<a href="#${href}"><span>${label}</span><strong>${value}</strong><small>${date}</small></a>`;
  const aggregate=(data,weighted=true)=>({data,unit:'%',digits:1,source:weighted?'National releases, OECD, Eurostat and IMF GDP weights':'National releases, OECD and Eurostat'});
  const aggregatePlots=[
    {id:'aggregate-headline',title:'Headline inflation',subtitle:'Annual change in consumer prices across all ten economies.',
     lines:[['Median',aggregate(a.median,false),0],['GDP-weighted',aggregate(a.weighted),1]]},
    {id:'aggregate-core',title:'Headline and core',subtitle:`GDP-weighted annual rates for the same ${a.coreCount} countries and months.`,
     lines:[['Headline',aggregate(matched),1],['Core',aggregate(core),0]]}
  ];
  const countryPlots=codes.map(c=>{
    const lines=[['Headline',get(c,'cpi'),1],['Core',get(c,'core'),0]].filter(([,s])=>s);
    return {id:'prices-'+c.toLowerCase(),title:D.names[c],c,lines,subtitle:'Consumer prices, annual change. '+(c==='GBR'?'Headline CPI and core CPIH.':c==='JPN'?'Core excludes fresh food.':c==='BRA'?'Core uses a smoothed trimmed mean.':lines.length===1?'No comparable core series.':'')};
  });
  const plots=[...aggregatePlots,...countryPlots];
  const plotBlock=({id,title,c,subtitle,lines})=>`<article class="figure" id="chart-${id}">
    <h3>${c?`<a href="${path(c)}#prices">${flagName(c)} ${icon('arrow')}</a>`:esc(title)}</h3>
    ${c?'':`<p class="sub">${esc(subtitle)}</p>`}
    <div class="legend">${lines.map(([name,s,n])=>`<span style="--swatch:var(--color${n})">${name}<b>${print(s,val(s))}</b><small>${stamp(period(s))}</small></span>`).join('')}
      ${c&&lines.length===1?'<small>Core unavailable</small>':''}</div>
    <div id="${id}"></div>${plotTools(id)}</article>`;
  const policy=[
    ['United States','2%','The Federal Reserve uses the PCE price index. The table reports CPI.','https://www.federalreserve.gov/economy-at-a-glance-inflation-pce.htm'],
    ['Euro area','2%','The ECB targets euro-area HICP. This objective applies to the currency union as a whole. The EU and individual member rows cover other populations.','https://www.ecb.europa.eu/mopo/strategy/pricestab/html/index.en.html'],
    ['Japan','2%','The Bank of Japan targets CPI inflation. Japan’s core measure here excludes fresh food.','https://www.boj.or.jp/en/mopo/outline/target.htm'],
    ['United Kingdom','2%','The UK target uses CPI. The core CPIH series shown here includes owner-occupier housing costs.','https://www.bankofengland.co.uk/monetary-policy/inflation'],
    ['Canada','2%','Total CPI, with a 1% to 3% control range. The core measure here excludes food and energy.','https://www.bankofcanada.ca/rates/indicators/key-variables/inflation-control-target/'],
    ['Brazil','3%','Twelve-month IPCA, with a tolerance of 1.5 percentage points either side. The central bank publishes a separate smoothed trimmed mean.','https://www.bcb.gov.br/en/monetarypolicy/Inflationtargeting'],
    ['India','4%','CPI, with a 2% to 6% tolerance band through March 2031. This dashboard has no matching official core series.','https://egazette.gov.in/WriteReadData/2026/271285.pdf#page=2'],
    ['China','Annual goal','The government set a 2026 objective of around 2% for consumer prices. That annual planning goal has a different horizon from a central bank target.','https://english.www.gov.cn/2026special/2026npcandcpcc/202603/05/content_WS69a8ea12c6d00ca5f9a0987b.html']
  ];
  const total=ten.reduce((sum,c)=>sum+a.weights[c],0);
  const sourceRow=c=>`<div class="ip-source"><a href="${path(c)}#prices">${flagName(c)}</a><span>${c==='EU'?'Excluded':percent(100*a.weights[c]/total)}</span><div>
    ${['cpi','core','cpi3','core3'].filter(k=>get(c,k)).map(k=>`<p><strong>${({cpi:'Headline',core:'Core',cpi3:'Headline pace',core3:'Core pace'})[k]}</strong> · ${source(get(c,k))}</p>`).join('')}</div></div>`;
  scr.innerHTML=banner()+`<div class="level mast ip-mast"><h1>Global <em>Inflation</em></h1>
    <div class="controls"><a class="box" href="/g20/">${icon('back')}All economies</a>
    <a class="box dark" href="${toCompare('cpi',['USA','CHN','DEU','JPN'])}">${icon('compare')}Compare CPI</a></div></div>
    <div class="ip-summary">
      ${metricBlock('Ten-country median',percent(a.median[latestAll]),stamp(latestAll),'chart-aggregate-headline')}
      ${metricBlock('GDP-weighted mean',percent(a.weighted[latestAll]),stamp(latestAll),'chart-aggregate-headline')}
      ${metricBlock('Higher annual inflation',latestRise?a.rising[latestRise]+' of 10':'—',latestRise?stamp(latestRise)+' vs '+stamp(shift(latestRise,-6)):'No shared period','economy-prices')}
    </div>
    <div class="tabs" id="tabs" role="group" aria-label="Inflation topic">${tabs.map((t,i)=>`<button value="${i}">${esc(t)}</button>`).join('')}</div>
    <div class="level utility"><span>Select an economy for details or a figure to compare trends.</span>
    <div class="controls"><div class="switch" id="timing"><button value="latest">Latest</button><button value="same">Same period</button></div>
    ${button('saveTable','export','CSV')}</div></div>
    <div id="matrix" class="scroll" tabindex="0"></div>
    <p id="tableNote" class="note"></p>
    <p class="note ip-caveat">Three-month rates are annualized. The U.S. and Japan use official seasonal adjustments. Elsewhere we estimate the seasonal pattern. <a href="#ip-method">How we calculate them ↓</a></p>
    <div class="level charts-head"><h2>Across the ten economies</h2>${ranges()}</div>
    <div class="figures ip-plots">${aggregatePlots.map(plotBlock).join('')}</div>
    <div class="level ip-note"><p class="note">Each point requires data for every economy in its group. Gaps mark missing observations. The EU is a separate reference.</p>${button('ip-download','export','History CSV')}</div>
    <div class="level charts-head" id="economy-prices"><h2>Inflation by economy</h2>${ranges()}</div>
    <p class="scope">Annual changes in consumer prices. Each chart has its own scale. Core definitions vary by economy. <a href="#ip-policy">Compare price baskets ↓</a></p>
    <div class="figures ip-plots">${countryPlots.map(plotBlock).join('')}
      <aside class="ip-benchmark"><h3>Why show the EU separately?</h3>
        <p>The EU index measures the change in prices across all member states. Germany, France and Italy already appear in the ten-country figures, so including the EU again would count them twice.</p>
        <p>The EU and its three members shown here use harmonised consumer prices. Their core measure excludes food, energy, alcohol and tobacco.</p>
        <a href="${toCompare('cpi',['EU','DEU','FRA','ITA'])}">Compare these four series →</a>
      </aside></div>
    <section id="ip-policy"><div class="level section-title"><h2>Which prices do central banks target?</h2></div>
      <p class="scope">Policy objectives refer to specific price baskets, populations and time horizons. A single monthly reading cannot establish whether an objective has been met.</p>
      ${policy.map(([area,target,note,url])=>`<div class="ip-policy-row"><a href="${url}" target="_blank" rel="noopener">${area} ↗︎</a><b>${target}</b><p>${note}</p></div>`).join('')}
    </section>
    <details class="guide" id="ip-method"><summary>Calculations, coverage and sources</summary>
      <p>Headline figures measure the change in consumer prices over 12 months. The median averages the two middle rates. Each weighted series uses fixed shares of 2026 nominal GDP in U.S. dollars from the <a href="https://data.imf.org/Datasets/WEO">IMF’s October 2026 World Economic Outlook</a>. This summary covers the ten economies only.</p>
      <p>The headline and core comparison includes the ${a.coreCount} economies with both series. The weights are rescaled within that group. The count of increases compares each country’s annual inflation rate with its own rate six months earlier. We leave a gap whenever any required observation is missing.</p>
      <p>The three-month pace compounds price growth over three months to a yearly rate. Outside the U.S. and Japan we estimate seasonality by subtracting the median gap between that three-month pace and annual inflation for the same calendar window in the preceding six years. We use logarithmic changes and require at least five valid comparisons. These short-term rates can be volatile.</p>
      <p>U.S., Canadian and Chinese core prices exclude food and energy. Policy minus CPI compares the policy rate with annual headline inflation for the same month. The EU has no figure because the ECB’s policy rate covers a different group of economies.</p>
      <div class="ip-source ip-head"><span>Economy</span><span>Weight</span><span>Price data</span></div>
      ${codes.map(sourceRow).join('')}
    </details>${foot()}`;
  tableControls();
  const renderPlots=()=>plots.forEach(p=>paint(p.id,p.title,p.subtitle,p.lines));
  bindRange(()=>{
    const u=new URL(location.href);u.searchParams.set('years',range);history.replaceState({},'',u);
    renderPlots();
  });
  bindPlotTools();renderPlots();media.addEventListener('change',renderPlots);
  $('ip-download').onclick=()=>{
    const columns=[a.median,a.weighted,a.rising,matched,core];
    const periods=[...new Set(columns.flatMap(s=>Object.keys(s)))].sort();
    const rows=[];
    for(let p=periods[0];p&&p<=periods.at(-1);p=shift(p,1)) rows.push([p,...columns.map(s=>s[p]??'')]);
    csv('inflation-history-'+D.checked,[['Month','Median headline (%)','GDP-weighted headline (%)','Higher than six months ago (count)',`Matched headline, ${a.coreCount} economies (%)`,`Matched core, ${a.coreCount} economies (%)`],...rows]);
  };
  const expandMethod=()=>{if(location.hash==='#ip-method')$('ip-method').open=true};
  expandMethod();window.addEventListener('hashchange',expandMethod);
}
