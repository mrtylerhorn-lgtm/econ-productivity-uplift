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
 if(status>0)color='#65ffca';if(status<0)color='#ff8274';
 circle(g,0,2,24,ink,ink,3);
 circle(g,0,0,23,color,status?'#ffffff':rest?'#d6f6ff':cream,2.5);
 g.lineCap='round';g.strokeStyle=g.fillStyle=ink;g.lineWidth=3.25;
 if(status>0){
   g.beginPath();g.moveTo(-10,0);g.lineTo(-3,7);g.lineTo(11,-8);g.stroke();
 } else if(status<0){
   line(g,-7,-7,7,7,ink,4);line(g,7,-7,-7,7,ink,4);
 } else if(code==='R'){
   g.beginPath();g.moveTo(-4,-15);g.lineTo(6,-6);g.lineTo(0,2);g.lineTo(6,9);g.bezierCurveTo(-3,6,-6,8,-2,16);g.bezierCurveTo(-10,11,-10,4,.5,5);g.lineTo(-6,0);g.lineTo(0,-8);g.closePath();g.fill();
 } else if(code==='r'){
   circle(g,-5,-7,4.8,ink);g.beginPath();g.moveTo(-4,-4);g.quadraticCurveTo(3,-3,7,-10);g.lineTo(-2,13);g.stroke();
 } else {
   // A stem distinguishes the half from the whole. A single flag
   // belongs only on an unpaired eighth, never on a syncopated quarter.
   if(code==='W'){
     g.beginPath();g.ellipse(0,0,13,8.7,0,0,TAU);g.fill();
     g.beginPath();g.ellipse(0,0,5.8,7.8,-.45,0,TAU);g.fillStyle=color;g.fill();
   }else{
     const dx=code==='O'?-3:code==='D'?-5:0;
     g.beginPath();g.ellipse(-2+dx,9.5,7.7,5.25,-.37,0,TAU);
     if(code==='H'){g.lineWidth=3.3;g.stroke()}else g.fill();
     line(g,4+dx,9.5,4+dx,-13,ink,3.3);
     if(code==='D')circle(g,9.2,8.5,3.05,ink);
     if(code==='O'){g.beginPath();g.moveTo(1,-13);g.bezierCurveTo(2,-7,16,-8,10,2);g.stroke()}
   }
 }
 g.restore();
}
function demo(g,kind){
 g.scale(2,2);
 switch(kind){
 case 'Q': symbol(g,'Q',20,31,17);symbol(g,'R',64,31,17);break;
 case 'H': symbol(g,'H',20,31,17);symbol(g,'W',64,31,17);break;
 case 'O': symbol(g,'r',20,31,17);symbol(g,'O',64,31,17);break;
 case 'E': symbol(g,'E',20,31,17);symbol(g,'E',64,31,17);beam(g,20,64,31,17);break;
 case 'S': symbol(g,'O',12,31,11);symbol(g,'Q',36,31,11);symbol(g,'O',72,31,11);break;
 case 'D': symbol(g,'D',18,31,16);symbol(g,'O',66,31,16);break;
 default: symbol(g,kind,42,31,21);
 }
}
function beam(g,x,x2,y,r){
 const y1=y-.58*r,dx=.17*r;
 line(g,x+dx,y1,x2+dx,y1,cream,.36*r);
 line(g,x+dx,y1,x2+dx,y1,ink,.21*r);
}
// The review strip and the game share symbols, note lengths and onset positions.
function noteKind(code,id,ids){
 if(code==='S')return id===ids[0]?'O':'Q';
 return code==='T'||code==='F'?'O':code;
}
function spanFor(code){return ({W:4,H:2,D:1.5,S:1})[code]||0}
function reviewBar(canvas,level,bar,pos=-1){
 const g=canvas.getContext('2d'),x=b=>25+100*b,y=23,r=17;
 g.setTransform(canvas.width/400,0,0,canvas.height/70,0,0);
 g.clearRect(0,0,400,70);
 const tick=Math.floor(pos*2);
 for(let j=0;j<4;j++){
   const t=bar*4+j,{code,ids}=level.tiles[t];
   if(j)line(g,x(j)-25,5,x(j)-25,64,'#5f82bf63',1.5);
   if(pos>=j&&pos<j+1){
     g.fillStyle='#324980';g.fillRect(j*100+2,2,96,65);
   }
   const length=spanFor(code);
   if(length){
     const start=x(code==='S'?j+.5:j),end=start+100*length-24;
     line(g,start,y,end,y,gold,3);line(g,end,y-4,end,y+4,gold,2);
   }
   if(code==='R'||code==='O')symbol(g,code==='R'?'R':'r',x(j),y,r);
   for(const id of ids){
     const b=level.notes[id]-4*bar,on=tick===b*2;
     if(on)circle(g,x(b),y,r+5,'#7affcf');
     symbol(g,noteKind(code,id,ids),x(b),y,r);
   }
   if(code==='E')beam(g,x(j),x(j+.5),y,r);
   text(g,String(j+1),x(j),55,19,tick===2*j?'#7affcf':cream);
   if('EOSTFD'.includes(code))text(g,'+',x(j+.5),55,19,tick===2*j+1?'#7affcf':'#d7e5ff');
 }
 if(pos>=0&&pos<4){
   const left=Math.floor(pos*2)*50;
   line(g,left+5,66,left+45,66,'#7affcf',4);
 }
}
function souvenir(canvas){
 const g=canvas.getContext('2d');
 g.clearRect(0,0,256,256);sprite(g,hero,6,128,128,252);
}
function load(name){
 const img=new Image();img.src=(document.documentElement.dataset.assets||'')+name+'.webp';return img;
}
const stageIDs=[1,2,3,6,4,7,8,5];
const hero=load('kitsune'),props=load('matsuri'),maps=stageIDs.map(id=>load('stage'+id));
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
 let w,h,land,unit,lane,center,stride,r,ground,ratio;
 const low=matchMedia('(prefers-reduced-motion: reduce)').matches;
 let feedback,launch,particles=[],nextFire=0,medal=-10,deckPattern;
 // The original rhythm course has decorative festival flags only.
 const pants=new Path2D(document.querySelector('#pants-path')?.getAttribute('d')||'');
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
 function resize(){
   w=canvas.clientWidth;h=canvas.clientHeight;
   ratio=min(devicePixelRatio||1,2,Math.sqrt(2400000/(w*h)));
   canvas.width=Math.floor(w*ratio);canvas.height=Math.floor(h*ratio);
   g.setTransform(ratio,0,0,ratio,0,0);
   land=w>h;unit=min(h,w*1.42);
   stride=min(max(w/(land?7.4:4.4),unit*.18),unit*.39);
   center=max(stride*.86,w*(land?.22:.235));
   r=min(stride*.201,unit*.049);
   ground=h*(land?.545:.54);lane=h*(land?.803:.761);
 }
 function burst(x,y,at,size=1,count=14){
   if(low)return;
   for(let i=0;i<count;i++){
    const angle=TAU*i/count,dist=size*(.045+Math.random()*.112)*unit;
    particles.push({x,y,at,dx:cos(angle)*dist,dy:sin(angle)*dist,life:.5+Math.random()*.49,
     c:[gold,'#fa745e','#76ffff','#ffffff','#ff9dd1'][i%5],size:unit*(.003+Math.random()*.005)});
   }
 }
 function hit(e){
   if(!e)return;
   if(e.i>=0){
     const t=level.notes[e.i],code=level.tiles[Math.floor(t)].code;
     const duration=code==='H'?2:code==='D'?1.5:code==='W'?4:min(1,(level.notes[e.i+1]??(t+1))-t);
     launch={start:e.beat,end:max(t+duration,e.beat+.34),height:duration>=1?.183:.108};
     burst(center,ground,e.beat,e.exact?1:.65);
     if(e.streak%8===0){medal=e.beat;burst(.65*w,h*.272,e.beat,1.6,34)}
   }
   feedback={start:e.beat,word:e.i<0?(e.rest?'Rest':e.wait?'Wait':'Extra tap'):e.exact?'Perfect!':e.offset<0?'Early':'Late',c:e.i<0?'#ffafa3':e.exact?gold:'#9dfff1'};
 }
 function draw(beat,missed){
   if(!w||w!==canvas.clientWidth||h!==canvas.clientHeight)resize();
   const a=mod(beat,1),pulse=Math.pow(1-a,3),xAt=t=>center+(t-beat)*stride;
   const first=max(0,Math.floor(beat-center/stride)-4),last=min(63,Math.ceil(beat+(w-center)/stride)+1);
   const map=maps[index],floor=h*.72;
   g.fillStyle='#0b143a';g.fillRect(0,0,w,h);
   if(map.naturalWidth){
     const mw=max(w*1.18,floor*4.15);
     g.drawImage(raster(map),-(mw-w)*(low?.5:.18+.64*clamp((beat+4)/68)),0,mw,floor);
   }
   g.fillStyle='rgba(11,13,51,.1)';g.fillRect(0,0,w,floor);
   let shade=g.createLinearGradient(0,ground-unit*.12,0,floor);
   shade.addColorStop(0,'rgba(10,15,46,0)');shade.addColorStop(.75,'rgba(10,15,46,.69)');shade.addColorStop(1,'#0b143a');g.fillStyle=shade;g.fillRect(0,ground-unit*.12,w,floor-ground+unit*.13);
   // Mid-distance torii, passing paper lanterns, petals and musicians.
   if(!low){
     for(let j=0;j<4;j++){
       const x=xAt((j*16+12-beat)*.47+beat);
       if(x>-unit*.3&&x<w+unit*.3&&(index===0||index===1||index===7))sprite(g,props,4,x,ground-unit*.12,unit*.51);
     }
     if(index===4){
       // Express lights reflected in the train window.
       for(let i=0;i<10;i++){
         const x=mod(i*157-beat*(1.7+i%3*.61)*stride,w+unit*.45)-unit*.23,y=unit*(.22+.031*i);
         line(g,x,y,x+unit*(.125+.085*sin(i)),y,i%2?'#fff7f987':'#98faff9c',unit*.0026)
       }
     }
     if(index===3||index===5){
       for(let i=0;i<23;i++){
         const x=mod(179*i-beat*stride*.23,w+60)-30,y=ground-unit*(.08+.33*mod(i*.37,1)+.04*sin(i+beat*.8));
         const phase=sin(beat*1.5+i)*.40+.57;
         glow(g,x,y,unit*.027*phase,'#fffa8ad9');circle(g,x,y,unit*.003*phase,'#fcffcd');
       }
     }
     let near=unit*.29;
     for(let j=-1;j<=Math.ceil(w/near)+1;j++){
       const x=mod(j*near-beat*stride*.32,w+near*3)-near;
       const y=unit*(.044+.056*sin(j*3+.3))-.016*unit*pulse;
       glow(g,x,y,unit*.145,'#ffad5777');sprite(g,props,1,x,y,unit*.141);
     }
     for(let i=0;i<36;i++){
       const x=mod(13+i*173-beat*(.15+i%4*.06)*stride,w+45)-20;
       const y=mod(i*77+beat*(5+i%4)+8*sin(beat+i),ground);
       g.fillStyle=(index===1?['#ff87ae','#ffb8d9','#fff4ec','#ffdfec']:['#ffa68e','#ffd15a','#fffde3','#ffd9f4'])[i%4];
       g.beginPath();g.ellipse(x,y,unit*(index===1?.011:.006),unit*(index===1?.005:.0025),beat+i*2,0,TAU);g.fill();
     }
   }
   if(index===7&&beat>0&&beat<63&&!low&&beat>=nextFire){
     nextFire=beat+2;burst((.25+Math.random()*.65)*w,(.17+Math.random()*.16)*h,beat,1.75,45);
   }
   if(beat>=63&&!low&&beat>=nextFire){
     nextFire=beat+.42;burst((.15+Math.random()*.7)*w,(.17+Math.random()*.21)*h,beat,1.55,36);
   }
   for(const t of [16,32,48]){
     const x=xAt(t)-stride*.38;
     if(x>-unit*.24&&x<w+unit*.08)flag(x,ground+unit*.06,min(unit*.31,stride*1.17),beat);
   }
   for(let j=0;j<=8;j++){
     let at=j*8+4,x=xAt(at)*.7+w*.24;
     if(x<-unit*.3||x>w+unit*.25)continue;
     let fish=index===2&&j%2,sz=.172*unit;
     let lift=fish?.18*max(0,sin(beat*1.5)):.025*pulse;
     let y=ground-(low?0:lift)*unit-sz*.22;
     g.save();g.globalAlpha=.55+.45*clamp((abs(x-center)/unit-.13)*7);
     sprite(g,props,fish?5:6+j%2,x,y,sz);g.restore();
   }
   const dy=mod(beat,1),ds=min(stride*.83,unit*.232);
   // Continuous parade deck. Drums and rest clouds follow the same grid as the score.
   const base=ground+ds*.42;
   g.fillStyle='#542450';g.fillRect(0,base,w,max(1,floor-base));
   for(let i=-2;i<=w/stride+2;i++){
     const x=(i-dy)*stride+mod(center,stride);
     g.fillStyle='#9f3949';g.fillRect(x,base,stride-3,unit*.032);
     g.fillStyle='#ffb059';g.fillRect(x,base,stride-3,unit*.005);
     g.fillStyle='#161b49';g.fillRect(x+2,base+unit*.035,stride-4,unit*.19);
     circle(g,x+stride*.5,base+.018*unit,.006*unit,'#ffcc70');
   }
   // Indigo and gilt wave brocade on the moving festival float.
   let scallop=max(14,unit*.037);
   if(!deckPattern||deckPattern.size!==scallop){
     const tile=document.createElement('canvas');tile.width=tile.height=Math.round(scallop*4);
     const p=tile.getContext('2d');p.scale(tile.width/4,tile.height/4);
     p.fillStyle='#15234a';p.fillRect(0,0,4,4);
     for(let i=0;i<6;i++)for(let j=0;j<4;j++){
       const x=(j-1)*2+i%2,y=i;
       for(let k=0;k<4;k++)circle(p,x,y,1-k*.24,'#162753',k===0?'#516699':'#324b79',.05);
     }
     deckPattern={size:scallop,tile,paint:g.createPattern(tile,'repeat')};
   }
   const top=base+unit*.033;
   g.save();g.translate(-dy*stride,top);g.scale(.5,.5);g.fillStyle=deckPattern.paint;
   g.fillRect(0,0,(w+stride)*2,h);g.restore();
   line(g,0,top,w,top,'#faab67',unit*.004);
   if(beat<0){
     for(let j=-5;j<0;j++)if(xAt(j)>-ds&&xAt(j)<w+ds)sprite(g,props,3,xAt(j),ground+ds*.18,ds);
   }
   for(let t=first;t<=last;t++){
     const {code,ids}=level.tiles[t],split='EOSTF'.includes(code);
     // Only attacks and actual rests get props. The continuation of
     // a sounding note must never look like a new drum or a rest.
     const size=split?min(ds*.75,stride*.485):ds;
     const starts=(code==='R'||code==='O')?[null,...ids]:ids;
     for(const id of starts){
       const rest=id===null,pos=rest?t:level.notes[id],x=xAt(pos),hit=!rest&&run.status[id]>0;
       const squash=hit?.15*clamp(1-abs(beat-pos)*3):0;
       if(hit)glow(g,x,ground,size,'#ffe462bb');
       if(rest){
         sprite(g,props,3,x,ground+size*.17,size*1.04);
         text(g,'z',x+size*.27,ground-size*.16,size*.19,sky,3);
       }else{
         const dh=max(ds*.74,size*.72)*(1-squash);
         sprite(g,props,0,x-size*.028,ground+ds*.55-dh*.44,size,dh);
       }
     }
   }
   let progress=launch?(beat-launch.start)/(launch.end-launch.start):2;
   let flying=progress>=0&&progress<1,finish=beat>=64;
   let arc=flying?4*progress*(1-progress):0;
   const size=min(unit*.245,stride*1.24),current=level.tiles[Math.floor(beat)]?.code;
   const resting=current==='R'||(current==='O'&&a<.5);
   let foot=ground+ds*.017;
   g.fillStyle='#0503236b';g.beginPath();g.ellipse(center,ground+size*.03,size*(.29-arc*.1),size*.065,0,0,TAU);g.fill();
   if(finish){progress=mod(beat,1);arc=Math.sin(progress*Math.PI);flying=true}
   let frame=flying?(progress<.2?5:progress<.74?6:7):resting?4:[0,1,2,3,1,2][Math.floor(mod(beat*9,6))];
   const jump=unit*arc*(finish?.2:launch?.height||0)*(low?.52:1);
   foot-=jump;
   if(!flying&&!resting){
     const tile=level.tiles[Math.floor(beat)]?.code;
     const travel=mod(beat,tile==='E'||tile==='O'?.5:1)/(tile==='E'||tile==='O'?.5:1);
     foot-=low?0:size*.18*sin(travel*Math.PI);
   }
   if(!low&&run.streak>=8&&flying){
     // A comet trail grows with the streak.
     for(let j=min(18,Math.floor(run.streak/2));j>0;j--){
       const life=1-j/20,tx=center-j*size*.043,ty=foot-size*.31+j*size*.004+sin(beat*9-j*.36)*size*.05;
       g.globalAlpha=life*.83;circle(g,tx,ty,size*.093*life,j%3?'#ffb01d':'#fff0a3');
     }
     g.globalAlpha=1;
   }
   if(low)frame=flying?6:4;
   if(flying&&!low){
     g.save();g.globalAlpha=.65;
     for(let j=0;j<3;j++){
       const y=foot-size*(.24+j*.08);
       line(g,center-size*(.46+j*.06),y+size*.05,center-size*.13,y,j===1?cream:gold,unit*.006);
     }
     g.restore();
   }
   if(flying)glow(g,center,foot-size*.35,size*.89,'#fff39775');
   sprite(g,hero,frame,center-size*.09,foot-size*(feet[frame]-.5),size);
   particles=particles.filter(p=>beat-p.at<p.life);
   for(let p of particles){
     const u=clamp((beat-p.at)/p.life),v=u*(2-u);
     const x=p.x+p.dx*v,y=p.y+p.dy*v+u*u*unit*.083;
     line(g,x,y,x-p.dx*.11,y-p.dy*.11,p.c,p.size*(1-u));
   }
   const compact=h<400||(h<590&&(w<=670||!land));
   if(beat-medal<1.45&&run.streak>=8){
     const s=unit*.11,z=clamp((beat-medal)*6),mx=w*(compact?.785:.68),my=compact?max(89,h*.286):h*.27;
     glow(g,mx,my,s*1.38,'#ffb5229a');
     sprite(g,props,2,mx,my,s*(.7+z*.45));
     text(g,Math.floor(run.streak/8)*8+' in a row!',mx,my+s*.78,max(12,min(s*.32,.042*w)),cream,s*.09);
   }
   if(missed&&(!feedback||beat-feedback.start>.22))feedback={start:beat,word:'Miss',c:'#ffb1af'};
   if(feedback&&beat-feedback.start<.62&&beat<64){
     const t=beat-feedback.start,sz=max(18,unit*.045);
     const fx=compact?w*.462:center;
     const fy=compact?max(91,h*.225):max(h*.17,ground-size-jump-sz*1.21-t*sz*.5);
     text(g,feedback.word,fx,fy,compact?min(sz,w*.055):sz,feedback.c,sz*.2);
   }
   // Moving music lane. Beat numbers and plus signs sit exactly below onsets.
   const laneTop=lane-max(r*1.72,unit*.086);
   let band=g.createLinearGradient(0,laneTop,0,h);
   band.addColorStop(0,'#243766');band.addColorStop(.43,'#101e47');band.addColorStop(1,'#060e2a');
   g.fillStyle=band;g.fillRect(0,laneTop,w,h-laneTop);
   line(g,0,laneTop,w,laneTop,'#faab67',max(2,unit*.005));
   line(g,0,lane,w,lane,'#6482b1',unit*.004);
   let font=max(14,min(r*.77,h*.036));
   // A thin duration mark shows how long a note sounds. Only
   // the round note needs a tap, always at the start of the mark.
   g.lineCap='round';
   for(let t=first;t<=last;t++){
     const {code,ids}=level.tiles[t];
     const beats=spanFor(code);
     if(!beats)continue;
     const id=ids[code==='S'?1:0],x=xAt(level.notes[id]),end=x+beats*stride-r*1.42;
     const c=run.status[id]<0?'#ffa088':run.status[id]>0?'#77e9ce':'#f8cd61';
     line(g,x,lane,end,lane,ink,r*.29);line(g,x,lane,end,lane,c,r*.14);
     line(g,end,lane-r*.16,end,lane+r*.16,c,r*.095);
   }
   for(let t=first;t<=last;t++){
     const x=xAt(t), {code,ids}=level.tiles[t];
     if(t%4===0)line(g,x-stride*.25,lane-r*1.36,x-stride*.25,lane+r*1.33,'#d3e3ff70',2.5);
     if(code==='R'||code==='O')symbol(g,code==='R'?'R':'r',x,lane,r);
     for(let id of ids){
       // Keep the flag on the second eighth once its beam partner is gone.
       const kind=code==='E'&&ids.some(i=>run.status[i])?'O':noteKind(code,id,ids);
       symbol(g,kind,xAt(level.notes[id]),lane,r,run.status[id]);
     }
     if(code==='E'&&ids.every(i=>!run.status[i]))beam(g,x,x+stride*.5,lane,r);
     const labelY=lane+r*1.65+font*.16;
     text(g,''+(1+t%4),x,labelY,font,t%4===0?gold:'#fff');
     if('EOSTFD'.includes(code))text(g,'+',x+stride*.5,labelY,font,'#fff');
   }
   if(beat<0)for(let t=-4;t<0;t++){
     const x=xAt(t);circle(g,x,lane,r*.62,'#223666','#9eb5eb',2);
     text(g,t+5,x,lane,r*.85,cream);
   }
   // A brief response at the player's point of focus, also on offbeats.
   const age=feedback?(beat-feedback.start)*60/level.bpm:2;
   const response=clamp(1-age/.19);
   const ring=r*(1.30+(low?0:pulse*.075));
   if(response&&feedback){
     g.save();g.globalAlpha=response*.88;
     circle(g,center,lane,ring+3+(low?0:r*.25*(1-response)),null,feedback.c,max(3,r*.21));
     g.restore();
   }
   circle(g,center,lane,ring,null,'#09112c',7);
   circle(g,center,lane,ring,null,'#fffdf2',4);
   let cy=lane-r*1.44;
   g.fillStyle=cream;g.beginPath();g.moveTo(center,cy);g.lineTo(center-r*.32,cy-r*.37);g.lineTo(center+r*.32,cy-r*.37);g.fill();
   if(finish)text(g,'Finish!',w*.55,lane,r*1.22,gold,5);
 }
 resize();return {draw,hit,resize};
}
window.ParadeScene={create,demo,reviewBar,souvenir,maps,hero,props,stageIDs};
})();
