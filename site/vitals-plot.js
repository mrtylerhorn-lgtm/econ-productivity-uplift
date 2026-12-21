/* Responsive plots for The Big Economies. One calendar, one numeric scale per panel. */
(() => {
  'use strict';
  const charts = new WeakMap();
  const monthNames = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  const palette = ['var(--blue, #236377)','var(--red, #b63821)','var(--vp-purple)','var(--vp-green)','var(--vp-gold)'];
  const clamp = (x,a,b) => Math.max(a, Math.min(b,x));
  const css = document.createElement('style');
  css.textContent = `
    .vp{--vp-purple:#7c5494;--vp-green:#407344;--vp-gold:#976417;position:relative;display:block;min-width:0;width:100%;isolation:isolate}
    @media(prefers-color-scheme:dark){.vp{--vp-purple:#d5a3f4;--vp-green:#86c991;--vp-gold:#e8b458}}
    .vp [hidden]{display:none!important}
    .vp canvas{display:block;width:100%;max-width:100%;touch-action:pan-y pinch-zoom;cursor:crosshair}
    .vp canvas:focus-visible{outline:2px solid var(--blue,#236377);outline-offset:3px}
    .vp .vp-tip{position:absolute;box-sizing:border-box;max-width:calc(100% - 8px);width:max-content;
      background:var(--paper,#fbfaf6);color:var(--ink,#202422);font:12px/1.45 var(--sans,Arial,sans-serif);
      font-variant-numeric:tabular-nums;border:1px solid var(--axis,#aaa);box-shadow:0 2px 8px #0001;
      padding:9px 12px;pointer-events:none;z-index:1}
    .vp .vp-tip strong{display:block;font-weight:600;margin-bottom:3px}
    .vp .vp-tip div{display:grid;grid-template-columns:8px minmax(0,1fr) auto;align-items:center;gap:7px;padding-top:3px}
    .vp .vp-tip i{display:inline-block;height:8px;width:8px;border-radius:50%}
    .vp .vp-tip span{overflow-wrap:anywhere}
    .vp .vp-tip b{font:500 12px var(--mono,monospace);white-space:nowrap}
    .vp .vp-empty{display:grid;place-items:center;text-align:center;color:var(--mut,#595f5a);
      min-height:160px;font:14px/1.4 var(--sans,Arial,sans-serif)}
  `;
  document.head.appendChild(css);
  function element(tag, parent, text) {
    const el = document.createElement(tag);
    if(text != null) el.textContent = text;
    parent.appendChild(el);
    return el;
  }

  // Each slot is an actual calendar month. A quarter is anchored to its final month.
  function parsePeriod(period) {
    const m = /^(\d{4})-(?:Q([1-4])|(0[1-9]|1[0-2]))$/.exec(period);
    return m ? +m[1]*12 + (m[2] ? 3*m[2] : +m[3]) - 1 : null;
  }
  function date(t, quarterly) {
    const label = quarterly ? 'Q'+(1+Math.floor(t%12/3)) : monthNames[t%12];
    return label+' '+Math.floor(t/12);
  }
  function number(n,d,unit) {
    const digits=(Math.abs(n)+1.e-10).toFixed(d);
    const s=(+digits===0?'':n<0?'−':unit==='k'?'+':'')+digits;
    return s + (unit==='pp' ? ' pp' : unit==='index' ? '' : unit);
  }
  function prepare(config) {
    const lines = [];
    let first = Infinity, last = -Infinity;
    for (const [i,raw] of config.lines.entries()) {
      const values = new Map();
      let quarterly = true;
      for (const [period,v] of Object.entries(raw.data || {})) {
        const t = parsePeriod(period);
        if(t===null || !Number.isFinite(v)) continue;
        if(!period.includes('Q')) quarterly = false;
        values.set(t,v);
        last = Math.max(last,t); first = Math.min(first,t);
      }
      lines.push({
        values, quarterly, stamp:raw.stamp, name:String(raw.name||'Series '+(i+1)), source:String(raw.source||''),
        unit: String(raw.unit||''), digits:Number.isInteger(raw.digits) ? clamp(raw.digits,0,6) : 1,
        color:raw.color || palette[i%palette.length]
      });
    }
    if(first===Infinity) return null;
    const years = Number(config.years);
    if(years>0) first = Math.max(first,last-12*years);
    let low=Infinity, high=-Infinity;

    for(const line of lines) {
      line.points = [...line.values].filter(([t])=>t>=first).sort((a,b)=>a[0]-b[0]);
      for (const [t,v] of line.points) {
        low=Math.min(low,v); high=Math.max(high,v);
      }
    }
    const active=lines.filter(l=>l.points.length);
    const quarterly=active.every(l=>l.quarterly);
    const unit=active.every(l=>l.unit===active[0].unit)?active[0].unit:'';
    const digits=Math.max(...active.map(l=>l.digits));
    // Preserve real calendar gaps during keyboard and pointer inspection.
    const times=[];
    for(let t=first;t<=last;t+=quarterly?3:1)times.push(t);
    return {...config, first,last,low,high,lines,quarterly,unit,digits,times};
  }
  function ticks(m,n) {
    let lo=m.low, hi=m.high;
    if(lo===hi) {
      const pad = Math.max(Math.abs(lo)*.06, 10**(-m.digits));
      lo-=pad; hi+=pad;
    }
    const spread = hi-lo;
    if(lo>0 && lo <= .6*spread) lo=0;
    if(hi<0 && -hi <= .6*spread) hi=0;
    const approx=(hi-lo)/n, scale = 10**Math.floor(Math.log10(approx));
    const step=[1,2,2.5,5,10].find(k=>k*scale>=approx)*scale;
    const a=Math.floor(lo/step+1e-8),b=Math.ceil(hi/step-1e-8);
    let decimals=0;
    while(decimals<6 && Math.abs(step-+step.toFixed(decimals))>1e-8) decimals++;
    const labels=Array.from({length:b-a+1},(_,i)=>number((a+i)*step,decimals,m.unit));
    return {a:a*step,b:b*step,step,labels};
  }
  function colors(m) {
    const style=getComputedStyle(m.root);
    const token=(name,def)=>style.getPropertyValue('--'+name).trim()||def;
    const test=element('span',m.root);
    test.hidden=true;
    const resolve=color=>{
      test.style.color='';test.style.color=color;
      return getComputedStyle(test).color;
    };
    const result={
      ink:resolve(token('ink','#1d2324')),mut:resolve(token('mut','#5f6463')),
      paper:resolve(token('paper','#fbfaf6')),axis:resolve(token('axis','#aaa99f')),
      line:resolve(token('line','#d8d8ce')),colors:m.lines.map(l=>resolve(l.color)),
      mono:token('mono','monospace'),sans:token('sans','Arial,sans-serif'),
      serif:token('serif','Georgia,serif')
    };
    test.remove(); return result;
  }
  function line(ctx,x1,y1,x2,y2,color,width=1,dash=[]) {
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);
    ctx.lineWidth=width;ctx.strokeStyle=color;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([]);
  }
  function dot(ctx,x,y,r,color,paper) {
    ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();
    ctx.lineWidth=1.25;ctx.strokeStyle=paper;ctx.stroke();
  }
  function plot(ctx, m, w,h,theme, selected=-1, forFile=false) {
    const font=forFile?13:w<360?11.5:12;
    ctx.font=font+'px '+theme.mono;ctx.textBaseline='middle';
    const yt=ticks(m,h>270?6:5);
    const left=Math.ceil(Math.max(...yt.labels.map(s=>ctx.measureText(s).width)))+10;
    const right=Math.max(left+20,w-9), top=12, bottom=h-31;
    const x=t=>m.first===m.last?(left+right)/2:left+(t-m.first)*(right-left)/(m.last-m.first);
    const y=v=>bottom-(v-yt.a)*(bottom-top)/(yt.b-yt.a);
    ctx.textAlign='right';
    yt.labels.forEach((label,i)=>{
      const val=yt.a+i*yt.step, yy=y(val);
      const zero=Math.abs(val)<yt.step/100;
      line(ctx,left,yy,right,yy,zero?theme.axis:theme.line,zero?1.2:1,zero?[]:[2,3]);
      ctx.fillStyle=zero?theme.ink:theme.mut;ctx.fillText(label,left-9,yy);
    });
    // Start and end labels are exact. Interior labels use calendar boundaries
    // and are omitted when too close to either edge or another label.
    const marks=[];
    function put(t,text,required=false) {
      const width=ctx.measureText(text).width;
      const mid=clamp(x(t),width/2+1,w-width/2-1);
      if(!required && marks.some(mk=>Math.abs(mid-mk.mid)<(mk.width+width)/2+14)) return;
      marks.push({mid,width});
      line(ctx,x(t),bottom,x(t),bottom+4,theme.axis);
      ctx.textAlign='center';ctx.fillStyle=theme.mut;
      ctx.fillText(text,mid,bottom+18);
    }
    put(m.first,date(m.first,m.quarterly),true);
    if(m.first!==m.last)put(m.last,date(m.last,m.quarterly),true);
    const minMonths=(m.last-m.first)*(m.last-m.first<=24?80:55)/(right-left);
    const minStep=m.last-m.first>42?12:3;
    const step=[3,6,12,24,36,60,120,240,600].find(step=>step>=minStep&&step>=minMonths)||1200;
    for(let t=m.first+1;t<m.last;t++) {
      if((t+(m.quarterly?1:0))%step)continue;
      put(t,step>=12?String(Math.floor(t/12)):date(t,m.quarterly));
    }
    const sel=m.times[selected];
    if(sel!=null) line(ctx,x(sel),top,x(sel),bottom,theme.mut,1,[3,3]);
    ctx.lineJoin='round';ctx.lineCap='round';
    m.lines.forEach((l,i)=>{
      const color=theme.colors[i],gap=l.quarterly?3:1;
      ctx.strokeStyle=color;ctx.lineWidth=forFile?2.5:w<360?1.85:2.05;
      ctx.beginPath();
      const markers=[];
      l.points.forEach(([t,v],j,a)=>{
        const start=!j || t-a[j-1][0]!==gap;
        if(start)ctx.moveTo(x(t),y(v));else ctx.lineTo(x(t),y(v));
        if(start&&(!a[j+1]||a[j+1][0]-t!==gap))markers.push([t,v,3]);
        else if(j===a.length-1)markers.push([t,v,3.5]);
        else if(a.length<=16)markers.push([t,v,2.75]);
      });
      ctx.stroke();
      for(const [t,v,r] of markers)dot(ctx,x(t),y(v),r,color,theme.paper);
    });
    if(sel!=null) m.lines.forEach((l,i)=>{
      if(l.values.has(sel))dot(ctx,x(sel),y(l.values.get(sel)),4.5,theme.colors[i],theme.paper);
    });
    return {left,right,x};
  }

  function select(m,index) {
    const t=m.times[index];
    m.selected=index;
    const ctx=m.canvas.getContext('2d');
    ctx.clearRect(0,0,m.w,m.h);ctx.lineCap='butt';
    const g=m.geometry=plot(ctx,m,m.w,m.h,m.theme,index);
    if(t==null){m.tip.hidden=true;return}
    const when=date(t,m.quarterly),readout=[when];
    m.tip.replaceChildren();element('strong',m.tip,when);
    m.lines.forEach((l,i)=>{
      const v=l.values.get(t);
      const s=v==null?'—':number(v,l.digits,l.unit);
      const exact=l.stamp&&parsePeriod(l.stamp.slice(0,7))===t;
      const name=l.name+(v!=null&&l.quarterly&&!m.quarterly?' · Q'+(1+Math.floor(t%12/3)):
        v!=null&&exact?' · '+monthNames[t%12]+' '+Number(l.stamp.slice(-2)):'');
      const row=element('div',m.tip);
      element('i',row).style.backgroundColor=m.theme.colors[i];
      element('span',row,name);element('b',row,s);
      readout.push(name+' '+(v==null?'unavailable':s));
    });
    m.canvas.setAttribute('aria-valuenow',index);
    m.canvas.setAttribute('aria-valuetext',readout.join(', '));
    m.tip.hidden=false;
    const position=g.x(t), ww=m.tip.offsetWidth;
    const left=position+ww+14<m.w?position+12:position-ww-12;
    m.tip.style.left=clamp(left,4,m.w-ww-4)+'px';
    m.tip.style.top='4px';
  }
  function resize(m) {
    const width=m.root.clientWidth;
    if(!width)return;
    m.w=width;m.h=Math.round(clamp(230+(width-545)*.38,222,332));
    const scale=Math.min(3,Math.max(devicePixelRatio||1,1.5));
    m.canvas.style.height=m.h+'px';
    m.canvas.width=Math.round(width*scale);m.canvas.height=Math.round(m.h*scale);
    m.canvas.getContext('2d').setTransform(m.canvas.width/m.w,0,0,m.canvas.height/m.h,0,0);
    m.theme=colors(m);
    select(m,m.selected);
  }
  const observer = new ResizeObserver(entries=>{
    for(const {target} of entries){
      const m=charts.get(target);
      if(m&&m.root.clientWidth!==m.w)resize(m);
    }
  });
  function redraw(){
    document.querySelectorAll('.vp').forEach(root=>{
      const m=charts.get(root.parentNode);
      if(m)resize(m);
    });
  }
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',redraw);
  if(document.fonts) document.fonts.ready.then(redraw);
  function mount(container,config) {
    observer.unobserve(container);charts.delete(container);container.replaceChildren();
    const root=element('div',container);root.className='vp';
    const m=prepare(config);
    if(!m){element('div',root,'No observations for this period.').className='vp-empty';return}
    const canvas=element('canvas',root),tip=element('div',root);
    tip.className='vp-tip';tip.hidden=true;tip.setAttribute('aria-hidden','true');
    Object.assign(m,{root,canvas,tip,selected:-1});
    const end=m.times.length-1;
    canvas.tabIndex=0;
    canvas.setAttribute('role','slider');
    canvas.setAttribute('aria-label',(m.title||'Economic indicator')+'. Use arrow keys to read the series.');
    canvas.setAttribute('aria-valuemin',0);
    canvas.setAttribute('aria-valuemax',end);
    canvas.setAttribute('aria-valuenow',end);
    canvas.setAttribute('aria-valuetext',date(m.last,m.quarterly));
    function pointer(event){
      if(!m.geometry)return;
      const r=canvas.getBoundingClientRect();
      const px=(event.clientX-r.left)*m.w/r.width;
      const {left,right}=m.geometry;
      const t=m.first+(px-left)/(right-left)*(m.last-m.first);
      let i=0,j=end;
      while(i<j){
        const k=(i+j)>>1;
        if(t<(m.times[k]+m.times[k+1])/2)j=k;else i=k+1;
      }
      if(i!==m.selected)select(m,i);
    }
    canvas.addEventListener('pointermove',pointer);
    canvas.addEventListener('pointerdown',pointer);
    canvas.addEventListener('pointerleave',e=>{if(e.pointerType!=='touch')select(m,-1)});
    canvas.addEventListener('pointercancel',()=>select(m,-1));
    canvas.addEventListener('blur',()=>select(m,-1));
    canvas.addEventListener('focus',()=>{if(m.selected<0)select(m,end)});
    canvas.addEventListener('keydown',e=>{
      if(e.key==='Escape'){select(m,-1);return}
      const i=m.selected<0?Number(canvas.getAttribute('aria-valuenow')):m.selected;
      const next={Home:0,End:end,ArrowLeft:i-1,ArrowDown:i-1,ArrowRight:i+1,ArrowUp:i+1,PageDown:i-10,PageUp:i+10}[e.key];
      if(Number.isInteger(next)){e.preventDefault();select(m,clamp(next,0,end))}
    });
    charts.set(container,m);observer.observe(container);resize(m);
  }

  // Build a complete, high-resolution figure independently of the on-screen
  // width. The exported image deliberately excludes the hover overlay.
  function imageBlob(m){
    const out=document.createElement('canvas'), W=900,left=38,area=W-left*2;
    const ctx=out.getContext('2d'),theme=colors(m);
    function wrap(text,x,y,width,font,height,color,draw){
      ctx.font=font;ctx.fillStyle=color;
      let row='';
      for(const word of String(text||'').trim().split(/\s+/)){
        const candidate=row?row+' '+word:word;
        if(row&&ctx.measureText(candidate).width>width){
          if(draw)ctx.fillText(row,x,y,width);
          y+=height;row=word;
        }else row=candidate;
      }
      if(row){if(draw)ctx.fillText(row,x,y,width);y+=height}
      return y;
    }
    function layout(draw){
      ctx.textBaseline='top';
      let y=29;
      ctx.font='500 13px '+theme.mono;
      ctx.fillStyle=theme.mut;
      if(draw){
        ctx.fillText('THE IMBALANCE',left,y);
        ctx.textAlign='right';
        ctx.fillText([date(m.first,m.quarterly),date(m.last,m.quarterly)].filter((v,i,a)=>!i||v!==a[0]).join(' – '),W-left,y);
        ctx.textAlign='left';
      }
      y+=32;
      y=wrap(m.title||'Economic indicator',left,y,area,'600 34px '+theme.serif,42,theme.ink,draw);
      if(m.subtitle)y=wrap(m.subtitle,left,y+3,area,'17px '+theme.sans,23,theme.mut,draw);
      let x=left;y+=19;
      ctx.font='500 15px '+theme.sans;
      m.lines.forEach((l,i)=>{
        const stamp=l.stamp&&l.points.length?' · '+monthNames[Number(l.stamp.slice(5,7))-1]+' '+Number(l.stamp.slice(-2))+', '+l.stamp.slice(0,4):'';
        const text=l.name+(l.points.length?stamp:' (no observations)');
        const size=Math.min(area,ctx.measureText(text).width+53);
        if(x>left&&x+size>W-left+16){x=left;y+=27}
        if(draw){
          line(ctx,x,y+8,x+21,y+8,theme.colors[i],3);
          ctx.fillStyle=theme.ink;ctx.fillText(text,x+30,y,area-32);
        }
        x+=size;
      });
      y+=34;
      if(draw){
        ctx.save();ctx.translate(left,y);
        plot(ctx,m,area,367,theme,-1,true);
        ctx.restore();
        line(ctx,left,y+380,W-left,y+380,theme.line);
      }
      y+=395;
      const sources=[...new Set(m.lines.map(l=>l.source).filter(Boolean))];
      if(draw){
        ctx.fillStyle=theme.ink;ctx.textAlign='right';ctx.font='500 14px '+theme.sans;
        ctx.fillText('theimbalance.net',W-left,y);
        ctx.textAlign='left';
      }
      y=wrap(sources.join('  ·  '),left,y,area-180,'14px '+theme.sans,20,theme.mut,draw);
      return y+(sources.length?18:38);
    }
    const H=Math.ceil(layout(false));
    out.width=W*2;out.height=H*2;
    ctx.scale(2,2);ctx.fillStyle=theme.paper;ctx.fillRect(0,0,W,H);
    layout(true);
    return new Promise((resolve,reject)=>{
      out.toBlob(blob=>blob?resolve(blob):reject(new Error('Could not render this chart.')),'image/png');
    });
  }
  async function exportPlot(container,mode){
    const m=charts.get(container);
    if(!m)throw new Error('No chart to export.');
    if(mode==='copy'){
      if(!navigator.clipboard?.write || !window.ClipboardItem) throw new Error('Image copy is unavailable. Download the PNG instead.');
      // Pass a pending Blob so Safari can start the write under user activation.
      const blob=imageBlob(m);
      await navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);
    }else if(mode==='png'){
      const blob=await imageBlob(m);
      const a=document.createElement('a');
      const slug=String(m.id||m.title||'').toLowerCase().replace(/[^a-z0-9_-]+/g,'-').replace(/^-+|-+$/g,'').slice(0,90);
      a.href=URL.createObjectURL(blob);a.download=(slug||'vitals')+'.png';
      document.body.appendChild(a);a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    }else throw new Error('Unknown chart export format.');
  }
  window.VitalsPlot={mount,export:exportPlot};
})();
