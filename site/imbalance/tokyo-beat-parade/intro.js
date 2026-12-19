/* Tokyo Beat Parade. Both opening cards use the title screen's own vector
   logo. The pixel lettering and five bands echo the Practice Dojo opener. */
(() => {
 'use strict';
 const key='tbp-intro-1', app=document.getElementById('app');
 const glyph={
   H:[17,17,17,31,17,17,17],O:[14,17,17,17,17,17,14],R:[30,17,17,30,20,18,17],
   N:[17,25,25,21,19,19,17],S:[15,16,16,14,1,1,30],F:[31,16,16,30,16,16,16],
   T:[31,4,4,4,4,4,4],W:[17,17,17,21,21,21,10],A:[14,17,17,31,17,17,17],
   E:[31,16,16,30,16,16,31],P:[30,17,17,30,16,16,16]
 };
 const stripes=['#59dec3','#5789ec','#ab68c9','#f16574','#ffbc56'];
 const clip=x=>Math.min(1,Math.max(0,x)), ease=x=>1-(1-clip(x))**3, {round,sin,cos}=Math;
 function play(){
   if(!app||app.inert||document.getElementById('paradeIntro'))return;
   const paths=app.querySelectorAll('svg.brand path');
   if(!window.Path2D||paths.length<2)return;
   const mark=new Path2D(paths[0].getAttribute('d')), name=new Path2D(paths[1].getAttribute('d'));
   const root=document.createElement('section'),canvas=document.createElement('canvas');
   const g=canvas.getContext('2d',{alpha:false});
   if(!g)return;
   const skip=document.createElement('button');
   const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
   const previous=document.activeElement, previousOverflow=document.body.style.overflow;
   root.id='paradeIntro';root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');
   root.setAttribute('aria-label','Mrs. Musical Pants presents. Hornsoft Software.');
   root.style.cssText='position:fixed;inset:0;z-index:2147483646;overflow:hidden;background:#060e23;isolation:isolate;touch-action:manipulation;overscroll-behavior:none;user-select:none;-webkit-user-select:none;cursor:pointer';
   canvas.style.cssText='display:block;width:100%;height:100%;image-rendering:pixelated';
   canvas.setAttribute('aria-hidden','true');
   skip.type='button';skip.id='skipIntro';skip.textContent='Skip intro  ›';
   skip.setAttribute('aria-label','Skip intro');
   skip.style.cssText='position:absolute;top:max(11px,env(safe-area-inset-top));right:max(13px,env(safe-area-inset-right));border-radius:30px;border:1px solid #8faedb66;text-shadow:0 1px 0 #070e27;color:#fff5c8;font:900 clamp(12px,1.3vw,17px)/1.2 Parade,system-ui,sans-serif;background:#07102cca;padding:0 16px;height:clamp(36px,6vh,46px);letter-spacing:.02em;cursor:pointer';
   root.append(canvas,skip);
   let w,h,c,mid,portrait,sky,lastPaint=-100,handle,start,done=false;
   const rect=(x,y,b,d,color)=>{g.fillStyle=color;g.fillRect(round(x),round(y),round(b),round(d))};
   const star=(x,y,s,color)=>{
     rect(x-s,y,2*s+1,1,color);rect(x,y-s,1,2*s+1,color);
     if(s>=4)rect(x-1,y-1,3,3,'#fffbe3');
   };
   const rand=n=>{const x=sin(52.41*n+73.7)*15781.46;return x-Math.floor(x)};
   function buildSky(){
     const ratio=root.clientWidth/Math.max(root.clientHeight,1);
     w=round(Math.max(392,270*ratio));h=round(w/Math.max(.2,ratio));
     canvas.width=w;canvas.height=h;g.imageSmoothingEnabled=false;
     c=round(w*.5);mid=round(h*.476);portrait=h>w;
     const grad=g.createLinearGradient(0,0,0,h);
     grad.addColorStop(0,'#050a20');grad.addColorStop(.42,'#122750');
     grad.addColorStop(.71,'#1b315e');grad.addColorStop(1,'#76426c');rect(0,0,w,h,grad);
     const lamp=g.createRadialGradient(c,mid-25,0,c,mid-25,202);
     lamp.addColorStop(0,'#275e8b9e');lamp.addColorStop(1,'#131f5100');rect(0,0,w,h,lamp);
     const ground=h-9;
     // Fuji's snow cap, distant lights, then the lit lattice of Tokyo Tower.
     const fx=round(w*.20),peak=ground-round(h*(portrait?.214:.186));
     for(let y=peak;y<h;y++){
       const a=y-peak,span=5+a*(.93+a*.012);
       rect(fx-span,y,span*2,1,'#273965');
       if(a<10){
         rect(fx-span,y,2*span,1,'#53668e');
         if(a>4)rect(fx-5,y,2*a-6,1,'#273965');
       }
     }
     for(let i=0;i<2;i++)for(let x=-5;x<w;){
       const b=7+round(13*rand(x+i*7)),height=(8+rand(x+5)*24)*(i?.68:1)*(portrait?2.8:1);
       const y=ground-round(height);
       rect(x,y,b,round(height)+9,i?'#080f29':'#15214a');
       if(rand(x+21)>.6)rect(x+2,y-3,b-6,3,i?'#080f29':'#15214a');
       for(let u=x+2;u<x+b-2;u+=4)for(let v=y+3;v<ground-1;v+=5){
         const glow=rand(u*5+v*11);
         if(glow>.51)rect(u,v,2,2,glow>.94?'#ffb768':glow>.77?'#51a7bc':'#374975');
       }
       x+=b;
     }
     const tx=round(w*.90),ty=ground-round(h*(portrait?.28:.27));
     const ht=ground-ty;
     for(let y=0;y<ht;y++){
       const f=y/ht,b=round(1+ht*.122*f**3);
       const col=f<.5&&Math.floor(f*14)%2?'#ffd797':'#ff7754';
       rect(tx-b,ty+y,2,1,col);rect(tx+b-1,ty+y,2,1,col);
       if(y%6===0||Math.abs(f-.52)<.027)rect(tx-b-1,ty+y,2*b+3,1,col);
       if(f>.51)rect(tx+sin(y*.49)*(b-1),ty+y,1,1,'#ffa56d');
     }
     rect(tx-3,ty-3,7,3,'#ffb36a');rect(tx,ty-10,1,9,'#ffb997');
     rect(0,ground+1,w,h-ground,'#070f29');
     sky=document.createElement('canvas');sky.width=w;sky.height=h;
     sky.getContext('2d').drawImage(canvas,0,0);
   }
   function shimmer(t){
     for(let i=0;i<w*h/910;i++){
       const x=round(w*rand(i*3+2)),y=round(h*.82*rand(i*7+5));
       if(Math.abs(x-c)<174&&Math.abs(y-mid)<103)continue;
       const p=sin(t*6+i*7);
       if(i%11===0)star(x,y,round(2+p),i%3?'#8cd0e0':'#ffe18e');
       else rect(x,y,i%8?1:2,1,p>.60?'#b2e3e8':p>-.4?'#7399c2':'#324d7e');
     }
     star(w*.90,h-19-round(h*(portrait?.28:.27)),round(2+sin(9*t)), '#fff1aa');
   }
   function note(x,y,s,color){
     for(let z=1;z>=0;z--){
       const col=z?'#10143a':color,b=y+z*s;
       rect(x-2*s,b-s,4*s,3*s,col);rect(x-s,b-2*s,4*s,3*s,col);
       rect(x+2*s,b-9*s,s,9*s,col);rect(x+3*s,b-8*s,2*s,2*s,col);rect(x+5*s,b-7*s,s,3*s,col);
     }
   }
   function bands(y,space,t){
     for(let i=0;i<5;i++){
       const width=round((c-space-6*i)*ease(t*4));
       if(width>0){
         rect(c-space-width,y-8+i*4,width,3,stripes[i]);
         rect(c+space,y-8+i*4,width,3,stripes[i]);
       }
     }
     for(let d of [-1,1]){
       let x=space+18+round(clip(.46-t)*90);
       if(t>.07)note(c+d*x,y+1+sin(t*12+d)*3,2,'#fff5c7');
       if(t>.22&&c-x>35)note(c+d*(x+26),y-12+sin(t*12+d+1)*4,1,'#ffdb7d');
     }
   }
   function lettering(str,y,z,gap,t,ice){
     const span=(z*6+gap)*str.length-z-gap;
     for(let i=0;i<str.length;i++){
       const x=round(c-span*.5+i*(z*6+gap));
       const reveal=clip(t*7-i*.097-.2);
       if(!reveal)continue;
       const top=round(y+17*(1-ease(reveal)));
       for(let row=0;row<7;row++)for(let u=0;u<5;u++)if(glyph[str[i]][row]&(16>>u)){
         const a=x+u*z,b=top+row*z;
         rect(a,b+z,z,z,ice?'#5269af':'#924348');
         rect(a,b,z,z,ice?(row<4?'#fffdf1':'#98e9ed'):(row<3?'#ffe79d':'#ffb953'));
         if(!row)rect(a,b,z,1,'#fffced');
         if(!still&&t>.32&&t<.80&&Math.abs(a-c+177-(t-.32)*825+row*3)<9)rect(a,b,z,z,'#fffbd3');
       }
     }
     if(!ice)for(const d of [-1,1])star(c+d*(span/2+14),y+z*3.5,round(4+sin(t*12+d)),'#ffdb76');
   }
   function drawLogo(x,y,width,full){
     g.save();g.translate(x,y);
     const factor=width/(full?546:167);
     g.scale(factor,factor);
     g.save();g.translate(0,6/factor);g.fillStyle='#0e1737';g.fill(mark);
     if(full)g.fill(name,'evenodd');g.restore();
     g.fillStyle='#ff7c66';g.fill(mark);
     if(full){g.fillStyle='#fff8dc';g.fill(name,'evenodd')}
     g.restore();
   }
   function paint(second,t){
     if(!sky)buildSky();
     g.drawImage(sky,0,0);shimmer(second?t+1:t);
     const lift=round((second?18:32)*(1-ease(t*5)));
     const breathing=still?0:round(1.6*sin(t*12));
     if(!second){
       const width=portrait?264:236;
       const y=mid-25;
       bands(y,width/2+16,t);
       drawLogo(c-width/2,y-round(width*142/546)-lift+breathing,width,true);
       lettering('PRESENTS',mid+(portrait?69:58),3,7,t-.04,false);
       for(const d of [-1,1])star(c+d*(width*.44),y-61+5*d,round(4+2*sin(16*t+d)),'#fff5bb');
     }else{
       const y=mid-61;
       bands(y,60,t);
       drawLogo(c-27,y-47-lift+breathing,55,false);
       for(const d of [-1,1])star(c+d*43,y-27+9*d,round(4+2*sin(12*t+d)),'#fff5bb');
       lettering('HORNSOFT',mid+1,7,2,t,true);
       lettering('SOFTWARE',mid+71,3,7,t-.043,false);
     }
     if(!still&&t>.32&&t<.8){
       const x=c-177+(t-.32)*825;
       star(x,mid+(second?-2:55),5,'#fffbc2');
       rect(x-12,mid+(second?-1:56),9,1,'#ffe183');
     }
     if(!still){
       const fade=clip(Math.max((.04-t)/.04,(t-.948)/.052));
       if(fade){g.globalAlpha=fade;rect(0,0,w,h,'#060e23');g.globalAlpha=1}
     }
   }
   function close(){
     if(done)return;
     done=true;cancelAnimationFrame(handle);
     window.removeEventListener('keydown',keys,true);
     window.removeEventListener('resize',resize);
     window.removeEventListener('pagehide',close);
     root.remove();app.inert=false;document.body.style.overflow=previousOverflow;
     if(previous?.isConnected&&previous!==document.body)previous.focus({preventScroll:true});
     try{sessionStorage.setItem(key,'1')}catch{}
   }
   function keys(e){
     if(e.ctrlKey||e.metaKey||e.altKey)return;
     e.stopImmediatePropagation();
     if(e.code==='Tab'){e.preventDefault();skip.focus({preventScroll:true});return}
     if(['Space','Escape','Enter','NumpadEnter'].includes(e.code)){
       e.preventDefault();if(!e.repeat)close();
     }
   }
   function resize(){sky=null}
   function run(now){
     if(done)return;
     if(start==null)start=now;
     const elapsed=now-start,duration=still?1550:2250;
     if(elapsed>=2*duration){close();return}
     if(elapsed-lastPaint>=30||!sky){
       lastPaint=elapsed;
       try{paint(elapsed>=duration,still?.83:(elapsed%duration)/duration)}
       catch(error){close();return}
     }
     handle=requestAnimationFrame(run);
   }
   root.addEventListener('click',e=>{e.stopPropagation();e.preventDefault();close()});
   window.addEventListener('keydown',keys,true);
   window.addEventListener('resize',resize);
   window.addEventListener('pagehide',close);
   document.body.style.overflow='hidden';app.inert=true;document.body.appendChild(root);
   skip.focus({preventScroll:true});run(performance.now());
 }
 window.replayParadeIntro=play;
 let seen=false;try{seen=sessionStorage.getItem(key)==='1'}catch{}
 if(!seen)play();
})();
