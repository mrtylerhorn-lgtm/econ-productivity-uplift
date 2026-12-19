/* Canvas stage. Positions are functions of the music clock, including the
   moving score, so missed animation frames cannot move the beat. */
(() => {
'use strict';
const TAU=2*Math.PI, {sin,cos,min,max,abs}=Math;
const clamp=x=>max(0,min(1,x)),mod=(x,n)=>(x%n+n)%n;
const gold='#ffda53',sky='#8addff',ink='#10143a',cream='#fff6d4';
function circle(g,x,y,r,fill,stroke,lw=2){
 g.beginPath();g.arc(x,y,r,0,TAU);if(fill){g.fillStyle=fill;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=lw;g.stroke()}
}
function line(g,x,y,a,b,c,weight){
 g.strokeStyle=c;g.lineWidth=weight;g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke();
}
function text(g,s,x,y,size,col='white',stroke=0){
 g.textAlign='center';g.textBaseline='middle';g.font='900 '+size+'px Parade,Arial,sans-serif';
 if(stroke){g.lineWidth=stroke;g.strokeStyle=ink;g.lineJoin='round';g.strokeText(s,x,y)}
 g.fillStyle=col;g.fillText(s,x,y);
}
function glow(g,x,y,r,c){
 let a=g.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,c);a.addColorStop(1,'rgba(255,173,58,0)');g.fillStyle=a;g.fillRect(x-r,y-r,2*r,2*r);
}
function symbol(g,code,x,y,r,status=0){
 const rest=code==='R'||code==='r';
 g.save();g.translate(x,y);g.scale(r/24,r/24);
 let color=rest?sky:gold;
 if(status===3)color='#99f8eb';else if(status>0)color='#65ffca';if(status<0)color='#ff8274';
 circle(g,0,2,24,ink,ink,3);
 circle(g,0,0,23,color,status?'#ffffff':rest?'#d6f6ff':cream,2.5);
 g.lineCap='round';g.strokeStyle=g.fillStyle=ink;g.lineWidth=3.25;
 if(status===3){text(g,'…',0,-6,25,ink)}else if(status>0){
   g.beginPath();g.moveTo(-10,0);g.lineTo(-3,7);g.lineTo(11,-8);g.stroke();
 } else if(status<0){
   line(g,-7,-7,7,7,ink,4);line(g,7,-7,-7,7,ink,4);
 } else if(code==='R'){
   g.beginPath();g.moveTo(-4,-15);g.lineTo(6,-6);g.lineTo(0,2);g.lineTo(6,9);g.bezierCurveTo(-3,6,-6,8,-2,16);g.bezierCurveTo(-10,11,-10,4,.5,5);g.lineTo(-6,0);g.lineTo(0,-8);g.closePath();g.fill();
 } else if(code==='r'){
   circle(g,-5,-7,4.8,ink);g.beginPath();g.moveTo(-4,-4);g.quadraticCurveTo(3,-3,7,-10);g.lineTo(-2,13);g.stroke();
 } else {
   let dx=code==='O'?-3:0;
   g.beginPath();g.ellipse(-2+dx,10,7.8,5.3,-.37,0,TAU);
   if(code==='H'){g.lineWidth=3.2;g.stroke()}else g.fill();
   line(g,4+dx,9,4+dx,-13,ink,3.3);
   if(code==='O'){g.beginPath();g.moveTo(1,-13);g.bezierCurveTo(2,-7,16,-8,10,2);g.stroke()}
 }
 g.restore();
}
function demo(g,kind){
 g.scale(2,2);let p=kind==='E'||kind==='O';
 if(p)symbol(g,kind==='E'?'E':'r',20,31,17);
 symbol(g,kind,p?64:42,31,p?17:21);
 if(kind==='E')beam(g,20,64,31,17);
}
function beam(g,x,x2,y,r){
 const y1=y-.58*r,dx=.17*r;
 line(g,x+dx,y1,x2+dx,y1,cream,.36*r);
 line(g,x+dx,y1,x2+dx,y1,ink,.21*r);
}
function load(name,ext=".webp"){
 const img=new Image();img.src=(document.documentElement.dataset.assets||'')+name+ext;return img;
}
const dragon=load('dragon'),koi=load('koi'),pants=new Path2D(document.querySelector('#pants-path')?.getAttribute('d')||'');
const hero=load('kitsune'),props=load('matsuri'),maps=Array.from({length:5},(_,i)=>load('stage'+(i+1)));
// Decode once. Keeping a canvas copy avoids repeated full image decoding
// in browsers with small image caches.
const rasters=new WeakMap();
function raster(img){
 if(!rasters.has(img)){
   const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;
   c.getContext('2d').drawImage(img,0,0);rasters.set(img,c);
 }
 return rasters.get(img);
}
const feet=[.87,.89,.89,.74,.945,.94,.775,.91];
function sprite(g,sheet,id,x,y,size,h=size){
 if(!sheet.naturalWidth)return;
 const c=sheet.width/4;
 g.drawImage(raster(sheet),(id%4)*c+1,Math.floor(id/4)*c+1,c-2,c-2,x-size*.5,y-h*.5,size,h)
}
function create(canvas,index,level,run){
 const g=canvas.getContext('2d',{alpha:false});
 const low=matchMedia('(prefers-reduced-motion: reduce)').matches;
 let w,h,land,unit,lane,center,stride,r,ground,ratio,floor,heroSize;
 let launch,feedback,particles=[],notice,impact=-99,danger=-99,nextFire=0;
 const chip=['#ff7c66',gold,'#60ffdd','#fcf9e5','#ffcfe2'];
 const knot=t=>sin(t*Math.PI/8+index*.8);
 function resize(){
   w=max(1,canvas.clientWidth);h=max(1,canvas.clientHeight);
   ratio=min(devicePixelRatio||1,2,Math.sqrt(2400000/(w*h)));
   canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
   g.setTransform(ratio,0,0,ratio,0,0);
   land=w>h;unit=min(h,w*1.48);
   stride=min(max(w/(land?6.1:4.05),unit*.185),unit*.43);
   center=w*(index===4?(land?.32:.35):(land?.245:.255));
   r=min(stride*.195,unit*.047);
   ground=h*(land?.573:.574);lane=h*(land?.816:.773);floor=lane-max(r*1.78,unit*.087);
   heroSize=min(unit*.225,stride*1.13);
 }
 function burst(x,y,at,scale=1,n=14,kind='sparks'){
   if(low)return;
   for(let i=0;i<n;i++){
    const angle=TAU*i/n,dist=scale*(.045+Math.random()*.112)*unit;
    particles.push({x,y,at,dx:cos(angle)*dist,dy:sin(angle)*dist,life:.52+Math.random()*.54,
     c:kind==='paper'?(i%3?'#fff7cc':'#ff9875'):kind==='splash'?(i%3?'#9efafa':'#fff'):chip[i%5],
     kind,size:unit*(.002+Math.random()*.005)});
   }
 }
 function event(e){
   if(e.kind==='hurt'){
     if(e.damaged||run.practice)danger=e.beat;
     if(e.i===launch?.id)launch=null;
     feedback={start:e.beat,word:e.reason,c:'#ffa991'};
   }else if(e.kind==='land'){
     burst(center,ground,e.beat,1,22,'splash');
     feedback={start:e.beat,word:'Nice ride!',c:'#8cffe1'};
   }else if(e.kind==='checkpoint'||e.kind==='heal'){
     const saved=e.kind==='checkpoint';
     notice={start:e.beat,word:saved?'Checkpoint!':'+1 heart',saved};
     burst(w*.72,h*.26,e.beat,1.4,28);
   }
 }
 function hit(e){
   const t=level.notes[e.i],ride=e.action==='ride',smash=e.action==='smash',dash=e.action==='dash';
   const duration=ride?2:e.action==='bounce'||dash?.5:1;
   launch={start:e.beat,id:e.i,action:e.action,t,end:max(t+duration,e.beat+.255),
     height:ride?.157:smash?.085:dash?.068:duration===1?.154:.089};
   if(smash){impact=e.beat;burst(center+unit*.052,ground-unit*.13,e.beat,1.55,35,'paper')}
   else burst(center,ground,e.beat,ride?1.38:e.exact?1:.7,ride?20:10,ride?'splash':'sparks');
   if(e.streak&&e.streak%8===0&&(!notice||e.beat-notice.start>=1.2)){
     notice={start:e.beat,word:e.streak+' in a row!'};
     burst(.7*w,h*.23,e.beat,1.46,28);
   }
   feedback={start:e.beat,word:ride?'Hold…':smash?'Smash!':dash?'Dash!':e.exact?'Perfect!':e.offset<0?'Early':'Late',c:e.exact?gold:'#9dfff1'};
 }
 // A checkpoint noren with the actual Mrs. Musical Pants emblem.
 function drawPants(x,y,b,d){
   g.save();g.translate(x,y);g.scale(b/167,d/284);g.fillStyle='#ff7c66';g.fill(pants);g.restore()
 }
 function flag(x,y,s,beat){
   const flagW=s*.42;
   line(g,x,y,x,y-s,'#512031',s*.047);
   line(g,x,y,x,y-s,'#ffc776',s*.018);
   circle(g,x,y-s,s*.047,gold,'#80282b',s*.009);
   const dy=low?0:s*.037*sin(beat*3.1);
   g.save();g.translate(x+s*.035,y-s*.97);g.transform(1,dy/s,dy/s,1,0,0);
   g.fillStyle='#1c284c';g.strokeStyle=cream;g.lineWidth=s*.012;
   g.beginPath();g.moveTo(0,0);g.lineTo(flagW,0);g.lineTo(flagW,s*.61);g.lineTo(flagW/2,s*.53);g.lineTo(0,s*.61);g.closePath();g.fill();g.stroke();
   drawPants(flagW*.19,s*.06,flagW*.62,s*.44);
   g.restore();
 }
 function paper(x,y,sz,broken){
   g.save();g.translate(x,y);
   const a=sz*.42,b=sz*1.34;
   const wood='#692437';
   if(!broken){
     const p=g.createLinearGradient(-a/2,-b,0,0);
     p.addColorStop(0,'#fffbea');p.addColorStop(1,'#ffc878');g.fillStyle=p;
     g.fillRect(-a/2,-b,a,b);
     for(let i=1;i<8;i++)line(g,-a/2,-b*i/8,a/2,-b*i/8,'#bd6656',sz*.01);
     for(let i=-1;i<=1;i++)line(g,i*a/4,0,i*a/4,-b,'#b67356',sz*.008);
     circle(g,0,-b*.54,a*.412,'#ec4139',cream,sz*.016);
     line(g,-a*.21,-b*.60,a*.21,-b*.54,cream,a*.083);line(g,-a*.21,-b*.48,a*.21,-b*.54,cream,a*.083);
   }
   for(let i of [-1,1]){
     line(g,i*a/2,0,i*a/2,-b-4,wood,sz*.057);
     line(g,i*a/2,0,i*a/2,-b-4,'#eb6052',sz*.019);
   }
   line(g,-a*.73,-b,a*.73,-b,wood,sz*.085);
   line(g,-a*.7,-b-1,a*.7,-b-1,'#ffb845',sz*.024);
   g.restore();
 }
 function water(beat){
   const y=ground+unit*.054;
   let sea=g.createLinearGradient(0,y,0,floor);
   sea.addColorStop(0,index===1?'#385286':'#204465');sea.addColorStop(.47,'#18325d');sea.addColorStop(1,'#061234');
   g.fillStyle=sea;g.fillRect(0,y,w,floor-y+.5);
   for(let j=0;j<85;j++){
     const x=mod(j*173.13-beat*stride*(.52+.11*(j%6)),w+unit*.2)-unit*.16;
     const yy=y+(floor-y)*mod(j*.63,.99);
     line(g,x,yy,x+unit*(.013+.097*mod(j*.165,1)),yy,['#ffdc8875','#64bace7a','#8da7ef66','#f9556955'][j%4],unit*.0035);
   }
 }
 function draw(beat,_missed,fall=0){
   if(!w||w!==canvas.clientWidth||h!==canvas.clientHeight)resize();
   const a=mod(beat,1),pulse=Math.pow(1-a,3),xAt=t=>center+(t-beat)*stride;
   const first=max(run.origin,Math.floor(beat-center/stride)-2),last=min(63,Math.ceil(beat+(w-center)/stride)+1);
   const finish=beat>=64,ds=min(stride*.79,unit*.223),size=heroSize;
   const groundAt=t=>ground+(low?0:unit*(.032*knot(t)+.019*sin(t*Math.PI/4)));
   
   // The music lane stays fixed during the dolly and impact motion.
   const punch=clamp(1-(beat-impact)*2.65),hurt=clamp(1-(beat-danger)*2.2);
   const zoom=low?1:1+.026*(1-cos(beat*Math.PI/8))+.029*punch+.058*clamp((beat-62)/3);
   const shake=low?0:unit*(punch*.008+hurt*.011)*sin(beat*39);
   g.fillStyle='#091237';g.fillRect(0,0,w,h);
   g.save();g.translate(center,ground+shake);g.scale(zoom,zoom);g.translate(-center,-ground);
   const map=maps[index];
   if(map.naturalWidth){
     const mw=max(w*1.18,floor*4.42);
     g.drawImage(raster(map),-(mw-w)*(low?.5:.10+.79*clamp((beat+4)/70)),-.03*unit,mw,floor+.06*unit);
   }
   let shade=g.createLinearGradient(0,ground-unit*.21,0,floor);
   shade.addColorStop(0,'#0a0f2e05');shade.addColorStop(.75,'#0a0f2e88');shade.addColorStop(1,'#0b143a');g.fillStyle=shade;g.fillRect(0,ground-unit*.21,w,floor-ground+unit*.22);
   if(!low){
     const near=unit*.31;
     for(let j=-1;j<=Math.ceil(w/near)+1;j++){
       const x=mod(j*near-beat*stride*.32,w+near*3)-near;
       const y=unit*(.044+.063*sin(j*3+.3))-.012*unit*pulse;
       glow(g,x,y,unit*.14,'#ffad5777');sprite(g,props,1,x,y,unit*.147);
     }
     for(let i=0;i<(index===1?45:19);i++){
       const x=mod(13+i*173-beat*(.15+i%4*.06)*stride,w+45)-20;
       const y=mod(i*77+beat*(5+i%4)+8*sin(beat+i),ground);
       g.fillStyle=(index===1?['#ff87ae','#ffb8d9','#fff4ec','#ffdfec']:['#ffa68e','#ffd15a','#fffde3','#ffd9f4'])[i%4];
       g.beginPath();g.ellipse(x,y,unit*(index===1?.011:.005),unit*(index===1?.005:.0025),beat+i*2,0,TAU);g.fill();
     }
     if(beat>=nextFire&&(index===4||beat>=63)){
       nextFire=Math.floor(beat)+(beat>=63?.5:2);
       if(beat>=63)nextFire=Math.floor(beat*2)*.5+.5;
       burst((.32+Math.random()*.6)*w,(.18+Math.random()*.14)*h,Math.floor(beat*2)/2,1.6,44);
     }
     if(index===3||punch>0){
       for(let i=0;i<10;i++){
         const x=mod(i*157-beat*(1.7+i%3*.61)*stride,w+unit*.45)-unit*.23,y=h*(.20+.034*i);
         line(g,x,y,x+unit*(.125+.085*sin(i)),y,i%2?'#fff7f98c':'#98faffaf',unit*.003)
       }
     }
   }
   water(beat);
   for(let j=0;j<=7;j++){
     const x=xAt(j*8+5)*.64+w*.36;
     if(x<-unit*.25||x>w+unit*.25)continue;
     const s=unit*.16,y=ground-unit*.024-(low?0:pulse*.018*unit);
     if(abs(x-center)>size*1.06&&index!==4&&index!==3){
       g.save();g.globalAlpha=.82;
       const prow=y+s*.41;
       line(g,x-s*.62,prow,x+s*.62,prow,'#451844',s*.13);
       line(g,x-s*.61,prow-s*.052,x+s*.61,prow-s*.052,'#ffb54b',s*.034);
       line(g,x-s*.49,prow+s*.095,x+s*.49,prow+s*.095,'#8f2c46',s*.12);
       sprite(g,props,6+j%2,x,y,s);g.restore();
     }
   }
   for(let t=16;t<=64;t+=16){
     const x=xAt(t)-stride*.855;
     if(x>-ds&&x<w+ds)flag(x,groundAt(t),min(unit*.385,stride*1.28),beat);
   }
   // Tide, moving train windows and the jumping course are distinct layers.
   if(index===3){
     const step=stride*4;
     for(let j=-1;j<w/step+2;j++){
       const x=j*step+mod(center-beat*stride,step),y=ground+unit*.041;
       g.fillStyle='#2a2252';g.fillRect(x,y,step-5,unit*.17);
       for(let k=0;k<5;k++){
         g.fillStyle=k%2?'#62e4ef':'#eb7eff';g.fillRect(x+step*(.055+k*.19),y+.048*unit,step*.114,unit*.047)
       }
       line(g,x,y,x+step-5,y,'#ec4bd0',unit*.014);
       line(g,x,y+4,x+step-5,y+4,'#fffaf9',unit*.004)
     }
   }
   // The spaces between supports are exposed. Each successful attack sets
   // a new arc. Blue gates, broken panels, and koi use the same hit state.
   for(let t=max(run.origin-4,Math.floor(beat-center/stride)-2);t<=Math.ceil(beat+(w-center)/stride)+1;t++){
     const y=groundAt(t),x=xAt(t);
     if(t<run.origin||t>=64){
       g.fillStyle='#55233d';g.fillRect(x-stride/2,y,stride+1,unit*.24);
       line(g,x-stride/2,y,x+stride/2,y,'#ffbe62',unit*.013);
       for(let k=0;k<5;k++)line(g,x-stride/2+k*stride*.2,y+unit*.01,x-stride/2+k*stride*.2,y+unit*.16,'#932e42',unit*.012);
       continue;
     }
     const {code,ids,action}=level.tiles[t];
     if(code==='C')continue;
     if(code==='R'||code==='O'){
       const slide=code==='R'?1:.5,dx=x+stride*slide*.12;
       const s=min(size*1.56,stride*(code==='R'?1.23:.92));
       const span=stride*(code==='R'?1.01:.62);
       g.fillStyle='#0d2855';g.fillRect(dx-span/2,y,span,unit*.025);
       for(let j=-1;j<=1;j+=2){
         let post=dx+j*span*.38;
         line(g,post,y+.02*unit,post,floor,'#172242',unit*.036);
         line(g,post,y+.02*unit,post,floor,'#345175',unit*.014);
       }
       line(g,dx-span*.40,y+.026*unit,dx+span*.40,y+.117*unit,'#254369',unit*.015);
       line(g,dx+span*.40,y+.026*unit,dx-span*.40,y+.117*unit,'#254369',unit*.015);
       line(g,dx-span/2,y,dx+span/2,y,sky,unit*.013);
       sprite(g,props,4,dx,y-s*.43,s,s*1.09);
       const half=s*.33;
       line(g,dx-half,y-size*.53,dx+half,y-size*.53,'#152d55',unit*.025);
       line(g,dx-half,y-size*.53,dx+half,y-size*.53,'#8de7ff',unit*.009);
       for(let sign of [-1,1])circle(g,dx+sign*half,y-size*.53,unit*.008,cream);
       // The blue fascia is the low beam that the fox slides beneath.
       if(code==='R')continue;
     }
     if(code==='H'){
       if(x>center-stride*.4&&run.status[ids[0]]===0){
         const fw=min(stride*1.74,unit*.45);
         glow(g,x,y,fw*.66,'#68fff8aa');
         if(koi.naturalWidth)g.drawImage(raster(koi),x-fw*.35,y-fw*.145,fw,fw*.512);
         text(g,'HOLD',x+fw*.12,y-fw*.245,max(14,unit*.034),cream,unit*.008);
       }
       continue;
     }
     for(const id of ids){
       const pos=level.notes[id],xx=xAt(pos),yy=groundAt(pos),state=run.status[id],hit=state>0;
       const split=code==='E'||code==='O',s=split?min(ds*.79,stride*.453):ds;
       const drop=state<0?unit*.22*clamp((beat-pos-.23)*2):0;
       const squash=hit?.18*clamp(1-abs(beat-pos)*3):0;
       if(hit)glow(g,xx,yy,s*.86,'#ffe462b0');
       if(code==='E'){
         glow(g,xx,yy+s*.21,s*.99,'#ffa44f9d');
         sprite(g,props,1,xx,yy+s*.31+drop,s,s*.93*(1-squash));
         line(g,xx-s*.24,yy+drop,xx+s*.24,yy+drop,'#ffd478',unit*.006);
       }else{
         sprite(g,props,0,xx-s*.024,yy+s*.29+drop+s*squash*.28,s,s*.77*(1-squash));
       }
       if(action==='smash')paper(xx+size*.20,yy,size,hit);
     }
   }
   let progress=launch?(beat-launch.start)/(launch.end-launch.start):2;
   const flying=progress>=0&&progress<1;
   const riding=flying&&launch.action==='ride',smashing=flying&&launch.action==='smash',dash=flying&&launch.action==='dash';
   const tile=level.tiles[Math.floor(beat)]?.code;
   const duck=beat>=run.origin&&!finish&&!flying&&(tile==='R'||(tile==='O'&&a<.55))&&hurt===0;
   let foot=groundAt(beat),jump=0;
   const arc=flying?4*progress*(1-progress):0;
   if(flying)jump=unit*launch.height*arc*(low?.59:1);
   if(finish)jump=unit*(low?.045:.14)*sin(a*Math.PI);
   const cx=center+(finish?clamp((beat-64)/2)*unit*.21:0);
   g.fillStyle='#08052466';g.beginPath();g.ellipse(cx,foot+size*.03,size*(.29-arc*.1),size*.05,0,0,TAU);g.fill();
   foot-=jump;foot+=fall*fall*unit*.39;
   if(riding&&koi.naturalWidth){
     const fw=min(stride*1.82,unit*.47),fh=fw*.512;
     glow(g,cx,foot+fh*.09,fw*.75,'#5de7ff96');
     g.save();g.translate(cx,foot);g.rotate(low?0:.21*(2*progress-1));
     g.drawImage(raster(koi),-fw*.60,-fh*.25,fw,fh);g.restore();
     if(!low)for(let j=0;j<15;j++){
       const v=mod(beat*1.6+j*.25,1);
       circle(g,cx-fw*(.32+.37*v),foot+fh*(.21+.17*sin(j*2)+.36*v*v),fw*.013*(1-v),j%2?'#9aeafa':'#fff8e2')
     }
   }
   // The dragon closes the distance as hearts are lost. Each checkpoint
   // sends it back; it dives out of sight on the last downbeat.
   if(index===4&&dragon.naturalWidth){
     const gap=run.lives/3;
     const dw=land?max(min(unit*.56,w*.44),center):min(unit*.44,w*.42),dh=dw*2/3;
     const attack=low?0:max(0,cos(beat*Math.PI/4))**6;
     const nose=center-size*((land?.34:.22)+(land?.56:.24)*gap-.10*attack)+size*.35*fall;
     const top=ground-dh*(land?.87:1.14)+unit*(low?0:.04*sin(beat*1.43))-.062*unit*attack;
     const retreat=clamp((beat-63.72)/1.15);
     const left=min(0,nose-dw)-retreat*dw,yy=top+retreat*dh;
     g.drawImage(raster(dragon),left,yy,dw,dh);
     const mouth=left+dw*.87,mouthY=yy+dh*.577;
     if(!low&&attack>.09){
       glow(g,mouth,mouthY,dw*.22*attack,'#ff6624cc');
       for(let j=1;j<=9;j++){
         const v=mod(beat*2+j*.11,1);
         circle(g,mouth+dw*.26*v,mouthY+dh*.09*sin(j*5+beat)*v,dw*.025*(1-v)*attack,j%3?gold:'#ff6223');
       }
     }
   }
   if(!low&&run.streak>=8&&flying&&!riding){
     for(let j=min(15,Math.floor(run.streak/2));j>0;j--){
       const life=1-j/18,tx=cx-j*size*.05,ty=foot-size*.31+j*size*.004+sin(beat*9-j*.36)*size*.05;
       g.globalAlpha=life*.83;circle(g,tx,ty,size*.082*life,j%3?'#ffb01d':'#fff0a3');
     }
     g.globalAlpha=1;
   }
   const upset=hurt>.04||fall>0;
   let frame=upset?7:riding?4:smashing?7:dash?3:duck?4:flying?(progress<.19?5:progress<.74?6:7):finish?6:[0,1,2,3,1,2][Math.floor(mod(beat*9,6))];
   if(low&&!upset)frame=flying?6:4;
   if(duck||dash){
     for(let j=0;j<3;j++){
       const y=foot-size*(.035+j*.072);
       line(g,cx-size*(.64+j*.12),y,cx-size*.13,y,j===1?cream:sky,unit*.005);
     }
   }
   if(flying)glow(g,cx,foot-size*.35,size*.82,'#fff39765');
   if(upset)glow(g,cx,foot-size*.35,size*.86,'#ff4444a8');
   g.save();
   const hs=size*(duck?.65:riding?.82:1);
   g.translate(cx,foot);
   if(!low)g.rotate(fall*2.4+hurt*.29+(smashing?-.38*arc:dash?-.12:duck?-.13:0));
   if(duck)g.scale(1.17,1);
   sprite(g,hero,frame,-hs*.09,-hs*(feet[frame]-.5),hs);
   g.restore();
   particles=particles.filter(p=>beat-p.at<p.life);
   for(const p of particles){
     const u=clamp((beat-p.at)/p.life),v=u*(2-u);
     const x=p.x+p.dx*v,y=p.y+p.dy*v+u*u*unit*.083;
     if(p.kind==='paper'){
       g.save();g.translate(x,y);g.rotate(6*u+p.dx);g.fillStyle=p.c;g.fillRect(0,0,unit*.021*(1-u),unit*.045*(1-u));g.restore();
     }else line(g,x,y,x-p.dx*.11,y-p.dy*.11,p.c,p.size*(1-u));
   }
   g.restore();
   if(notice&&beat-notice.start<1.58&&!fall&&beat>=run.origin){
     const s=unit*.093,z=clamp((beat-notice.start)*6),mx=w*.70,my=h*.215;
     glow(g,mx,my,s*1.28,'#ffb5229a');
     if(notice.saved){circle(g,mx,my,s*.55,ink,cream,s*.035);drawPants(mx-s*.24,my-s*.408,s*.48,s*.816)}
     else sprite(g,props,2,mx,my,s*(.65+z*.45));
     text(g,notice.word,mx,my+s*.81,max(15,s*.335),cream,s*.09);
   }
   if(riding&&run.hold&&!fall){
     const y=max(h*.17,foot-size*.95),length=min(size*1.12,center*1.6);
     line(g,cx-length/2,y,cx+length/2,y,ink,unit*.024);
     line(g,cx-length/2,y,cx-length/2+length*progress,y,'#75ffe1',unit*.014);
     text(g,run.hold.end-beat<.40?'Lift soon':'Hold',cx,y-unit*.045,max(15,unit*.038),cream,unit*.009);
   }else if(feedback&&beat-feedback.start<.62&&beat<64&&!fall){
     const t=beat-feedback.start,sz=max(15,unit*.041);
     text(g,feedback.word,center,max(h*.164,foot-size*.96-sz*.76-t*sz*.48),sz,feedback.c,sz*.2);
   }
   // Moving music lane. Beat numbers and plus signs sit exactly below onsets.
   const laneTop=floor;
   let band=g.createLinearGradient(0,laneTop,0,h);
   band.addColorStop(0,'#15385a');band.addColorStop(.42,'#101e47');band.addColorStop(1,'#060e2a');
   g.fillStyle=band;g.fillRect(0,laneTop,w,h-laneTop);
   line(g,0,laneTop,w,laneTop,'#faab67',max(2,unit*.005));
   line(g,0,lane,w,lane,'#6482b1',unit*.004);
   let font=max(14,min(r*.77,h*.036));
   for(let t=first;t<=last;t++){
     const x=xAt(t), {code,ids}=level.tiles[t];
     if(t%4===0)line(g,x-stride*.25,lane-r*1.36,x-stride*.25,lane+r*1.33,'#d3e3ff70',2.5);
     if(code==='H'){
       const left=xAt(t),right=xAt(t+2)-r*1.5;
       const c=run.status[ids[0]]<0?'#ff8c79':run.status[ids[0]]>0?'#6ffddb':gold;
       g.lineCap='round';line(g,left,lane,right,lane,'#050d32',r*.76);
       line(g,left,lane,right,lane,c,r*.53);
       line(g,right,lane-r*.36,right,lane+r*.36,cream,r*.12);
       if(left<center+r&&right>center&&run.hold)line(g,left,lane,center,lane,'#38c1b4',r*.47);
     }
     if(code==='R'||code==='O')symbol(g,code==='R'?'R':'r',x,lane,r);
     for(let id of ids)symbol(g,code,xAt(level.notes[id]),lane,r,run.status[id]);
     if(level.tiles[t].action==='smash'&&!run.status[ids[0]]){
       g.lineCap='round';line(g,x-r*.37,lane-r*1.49,x+r*.36,lane-r*1.30,cream,r*.135);
       line(g,x-r*.37,lane-r*1.11,x+r*.36,lane-r*1.30,cream,r*.135)
     }
     if(code==='E'&&ids.every(i=>!run.status[i]))beam(g,x,x+stride*.5,lane,r);
     const labelY=lane+r*1.65+font*.16;
     text(g,''+(1+t%4),x,labelY,font,t%4===0?gold:'#fff');
     if(code==='E'||code==='O')text(g,'+',x+stride*.5,labelY,font,'#fff');
   }
   if(beat<run.origin)for(let t=run.origin-4;t<run.origin;t++){
     const x=xAt(t);circle(g,x,lane,r*.62,'#223666','#9eb5eb',2);
     text(g,t+5-run.origin,x,lane,r*.85,cream);
   }
   const ring=r*(1.30+pulse*.088);
   circle(g,center,lane,ring,null,'#09112c',7);
   circle(g,center,lane,ring,null,'#fffdf2',4);
   let cy=lane-r*1.40;
   g.fillStyle=cream;g.beginPath();g.moveTo(center,cy);g.lineTo(center-r*.32,cy-r*.37);g.lineTo(center+r*.32,cy-r*.37);g.fill();
   if(finish)text(g,'Finish!',w*.55,lane,r*1.22,gold,5);
 }

 resize();return {draw,hit,event,resize};
}
window.ParadeScene={create,demo,maps,hero,props,dragon,koi,pants};
})();
