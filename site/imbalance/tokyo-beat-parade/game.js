(() => {
'use strict';
const $=s=>document.querySelector(s),{levels,round}=Rhythm;
const home=$('#home'),stage=$('#stage'),veil=$('#veil'),panel=$('#panel'),play=$('#play'),choices=$('#choices'),count=$('#count'),hint=$('#tapHint');
const svg=(id,cls='')=>'<svg class="'+cls+'" aria-hidden="true"><use href="#'+id+'"/></svg>';
const stars=n=>[0,1,2].map(i=>svg('star',i<n?'earned':'')).join('');
const speed=$('#speed'),key='tokyo-beat-parade.v1';
let selected=0,slow=false,muted=false,saved={},state='home',active,ctx,master,chain,serial=0;
try{saved=JSON.parse(localStorage.getItem(key))||{}}catch(e){}
function save(){try{localStorage.setItem(key,JSON.stringify(saved))}catch(e){}}
function recordId(i){return (slow?'slow-':'normal-')+i}
function select(i){
 selected=i;play.querySelector('span').textContent='Play level '+(i+1);
 for(const card of choices.children)card.setAttribute('aria-pressed',+card.dataset.index===i);
}
function cards(){
 let total=0;
 choices.innerHTML=levels.map(({name,skill},i)=>{
   const n=Number(saved[recordId(i)]?.stars)||0;total+=n;
   return '<button class="card" data-index="'+i+'" aria-label="Level '+(i+1)+', '+name+', '+skill+', '+n+' stars"><span class="no">'+(i+1)+'</span><span class="view" style="background-image:url('+(document.documentElement.dataset.assets||'')+'stage'+(i+1)+'.webp)"></span><span class="copy"><b>'+name+'</b><small>'+skill+'</small></span>'+(n?'<span class="stars">'+stars(n)+'</span>':'')+'</button>'
 }).join('');
 $('#overall').innerHTML=svg('star')+total+' / 15';
 select(selected);
}
for(let i=0;i<25;i++){
 const p=document.createElement('i');
 p.style.cssText='left:'+Math.random()*115+'%;width:'+(5+Math.random()*8)+'px;height:'+(3+Math.random()*6)+'px;animation-duration:'+(8+Math.random()*12)+'s;animation-delay:-'+Math.random()*19+'s;background:'+['#ff8b86','#ffb1bc','#ffc35b','#ffe2b0'][i%4];
 $('.petals').append(p);
}
cards();
choices.onclick=e=>{
 const el=e.target.closest('button');if(!el)return;
 select(+el.dataset.index);
 $('#alert').textContent=levels[selected].name+'. '+levels[selected].tip;
};
speed.onclick=()=>{slow=!slow;speed.setAttribute('aria-pressed',slow);cards()};
function sound(){
 muted=!muted;
 if(master)master.gain.setTargetAtTime(muted?0:1,ctx.currentTime,.014);
 for(const b of document.querySelectorAll('.sound')){b.innerHTML=svg(muted?'muted':'speaker');b.setAttribute('aria-label',muted?'Turn on sound':'Mute')}
}
$('.sound').onclick=sound;
if(document.fullscreenEnabled&&document.documentElement.requestFullscreen){
 $('#full').hidden=false;
 $('#full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch(e){}};
}
function button(id,label,icon,primary=false){
 return '<button data-action="'+id+'" class="'+(primary?'action':'tool')+'">'+(icon?svg(icon):'')+label+'</button>'
}
function dialog(html){
 panel.innerHTML=html;veil.hidden=false;home.inert=stage.inert=true;
 document.body.style.overflow='hidden';veil.scrollTop=0;
 (panel.querySelector('.action')||panel.querySelector('button')).focus({preventScroll:true})
}
function hide(){
 veil.hidden=true;panel.innerHTML='';home.inert=stage.inert=false;document.body.style.overflow='';
}
function help(){
 state='help';
 const rows=[['Q','<b>Tap once</b> for a gold note. Your fox jumps from drum to drum.'],['R','<b>Rest</b> on blue. Keep counting as the sleeping cloud passes.'],['E','<b>Tap twice</b> for joined eighth notes. Say “1 +” in the time of one beat.'],['O','<b>Wait, then tap</b> on the +. It’s halfway to the next beat.']];
 dialog('<button class="tool close" data-action="dismiss" aria-label="Close">'+svg('close')+'</button><h2 id="heading">How to play</h2><p>Listen to four clicks. Tap anywhere or press Space when a gold note reaches the white ring under the fox.</p>'+rows.map(([k,s])=>'<div class="help-row"><canvas width="168" height="120" data-kind="'+k+'"></canvas><span>'+s+'</span></div>').join('')+'<p>Keep a streak by playing in time. Extra taps lower your score. Try slow practice to play at 80% speed.</p>'+button('start','Play level '+(selected+1),'start',true));
 for(const c of panel.querySelectorAll('canvas'))ParadeScene.demo(c.getContext('2d'),c.dataset.kind);
}
$('#help').onclick=help;
function stop(){
 serial++;
 if(active){cancelAnimationFrame(active.frame);clearInterval(active.timer);active.out.disconnect();active=null}
}
function menu(){
 stop();hide();state='home';home.hidden=false;stage.hidden=true;cards();play.focus({preventScroll:true})
}
function audio(){
 if(!ctx||ctx.state==='closed'){
   const Context=window.AudioContext||window.webkitAudioContext;
   ctx=new Context({latencyHint:'interactive'});master=ctx.createGain();master.gain.value=muted?0:1;
   chain=ctx.createDynamicsCompressor();chain.threshold.value=-3;chain.knee.value=4;chain.ratio.value=9;chain.attack.value=.002;chain.release.value=.1;
   master.connect(chain);chain.connect(ctx.destination);
   ctx.onstatechange=()=>{if((ctx.state==='interrupted'||ctx.state==='suspended')&&state==='play')pause()};
 }
 return ctx.resume();
}
function error(){
 stop();state='error';
 dialog('<h2 id="heading">Sound paused</h2><p>Open this game in your browser and tap Play to enable audio. If sound is blocked, check your browser’s audio settings.</p>'+button('start','Try again','reset',true)+'<div class="group">'+button('menu','Levels','levels')+'</div>')
}
function schedule(a){
 if(active!==a||state!=='play')return;
 while(a.next<=16 && (a.next===0||a.start+4*a.next*a.sec<ctx.currentTime+.83)){
   const when=a.start+4*a.next*a.sec;
   a.music.bar(a.next,when,a.level.patterns[a.next]||'........');
   a.next++;
 }
}
function clock(a,stamp=performance.now()){
 let seconds=ctx.currentTime-(ctx.outputLatency||0)-.005;
 const t=ctx.getOutputTimestamp?.();
 if(t&&t.performanceTime>0&&t.contextTime>0&&Math.abs(performance.now()-t.performanceTime)<550){
   const estimate=t.contextTime+(stamp-t.performanceTime)*.001;
   if(Math.abs(estimate-ctx.currentTime)<.55)seconds=estimate-.005;
 }else if(Math.abs(performance.now()-stamp)<150)seconds-=(performance.now()-stamp)*.001;
 return (seconds-a.start)/a.sec;
}
async function start(){
 stop();const id=serial;hide();
 state='loading';home.hidden=true;stage.hidden=false;
 document.activeElement?.blur();window.scrollTo(0,0);
 const level=levels[selected],bpm=level.bpm*(slow?.8:1),sec=60/bpm;
 $('#trackName').textContent=(selected+1)+' · '+level.name;
 $('#tempo').textContent=(slow?'Slow · ':'')+level.skill+' · '+Number(bpm.toFixed(1))+' BPM';
 $('#hits').textContent='0';$('#bar').textContent='Get ready';$('#progress i').style.transform='scaleX(0)';
 count.hidden=false;$('#count b').textContent='';$('#count span').textContent='Getting ready…';
 hint.innerHTML=matchMedia('(pointer: coarse)').matches?'Tap anywhere on the beat':'Tap anywhere or press <kbd>Space</kbd>';
 try{
   const ready=audio();
   const run=round(level,bpm),scene=ParadeScene.create($('#world'),selected,level,run);
   scene.draw(-4,false);
   const imgs=[ParadeScene.hero,ParadeScene.props,ParadeScene.maps[selected]];
   await Promise.all([ready,...imgs.map(img=>img.decode?.().catch(()=>{}))]);
   if(serial!==id)return;
   const out=ctx.createGain();out.connect(master);
   const music=ParadeMusic(ctx,out,selected,bpm);
   const first=ctx.currentTime+.21;
   for(let j=0;j<4;j++)music.count(first+j*sec,j===0);
   const a=active={level,music,scene,run,out,sec,start:first+4*sec,next:0,beat:-4.25,display:-9};
   state='play';schedule(a);a.timer=setInterval(()=>schedule(a),85);
   tick(a);
   if(document.hidden)pause()
 }catch(e){console.error(e);if(id===serial)error()}
}
function tick(a){
 if(active!==a||state!=='play')return;
 const beat=a.beat=Math.max(a.beat,clock(a)),n=Math.floor(beat);
 if(beat>=67){finish(a);return}
 if(a.display!==n){
   const barChanged=n<0||n===0||n>=64||Math.floor(a.display/4)!==Math.floor(n/4);a.display=n;
   count.hidden=n>=0;
   if(n<0){
     $('#count b').textContent=n< -4?'':5+n;
     $('#count span').textContent=selected===0?'Tap gold notes in the white ring':a.level.tip;
   }
   if(barChanged)$('#bar').textContent=beat<0?'Count in':beat<64?'Bar '+(1+Math.floor(beat/4))+' / 16':'Finish!';
   if(n===4)hint.textContent=['One tap per beat','Blue means rest','Joined notes = two taps','Tap + between the beats','Gold = tap   ·   Blue = rest'][selected];
 }
 // Leave one frame for a tap already in the input queue.
 const missed=a.run.advance(beat-.030/a.sec);
 $('#progress i').style.transform='scaleX('+Math.min(1,Math.max(0,beat/64))+')';
 if($('#hits').textContent!==String(a.run.streak))$('#hits').textContent=a.run.streak;
 a.scene.draw(beat,missed);
 a.frame=requestAnimationFrame(()=>tick(a))
}
function tap(stamp){
 const a=active;if(state!=='play'||!a)return;
 const beat=clock(a,stamp);if(beat>=64)return;
 let e=a.run.strike(beat);
 if(e){
   if(e.i>=0)a.music.tap(ctx.currentTime,Math.abs(a.level.notes[e.i]%4)<.01);
   a.scene.hit(e);
 }
}
function pause(){
 if(state!=='play')return;
 state='paused';cancelAnimationFrame(active.frame);ctx.suspend().catch(()=>{});
 dialog('<small>'+levels[selected].name+'</small><h2 id="heading">Paused</h2><p>'+levels[selected].tip+'</p>'+button('resume','Resume','start',true)+'<div class="group">'+button('start','Restart','reset')+button('menu','Levels','levels')+'<button class="tool sound" data-action="sound" aria-label="'+(muted?'Turn on sound':'Mute')+'">'+svg(muted?'muted':'speaker')+'</button></div>');
}
async function resume(){
 if(state!=='paused')return;
 const a=active;
 try{await ctx.resume();if(!a||a!==active||state!=='paused')return;hide();state='play';schedule(a);tick(a)}catch(e){error()}
}
function finish(a){
 clearInterval(a.timer);state='results';
 const r=a.run.results(),key=recordId(selected),previous=saved[key]?.score||0;
 if(r.accuracy>previous){saved[key]={score:r.accuracy,stars:r.stars};save()}
 if(r.stars)a.music.win(ctx.currentTime+.035);
 const advice=r.hits===0?'Tap a gold note when it reaches the white ring.':r.extras>r.total*.1?'Try fewer taps. Follow the gold notes.':r.hits<.8*r.total?'Count four steady beats. '+(slow?a.level.tip:'Try slow practice for more time.'):Math.abs(r.bias)>.04?'You tend to play a little '+(r.bias>0?'late. Tap slightly sooner.':'early. Wait for the ring.'):(r.stars===3?'You kept the parade moving!':'Aim for the center of the ring on each tap.');
 const complete=r.stars>0&&levels.every((_,i)=>saved[recordId(i)]?.stars>0);
 const label=complete&&selected===4?'Parade complete!':r.accuracy===100?'Perfect parade!':r.stars===3?'Brilliant rhythm!':r.stars===2?'Great groove!':r.stars?'On your way!':'Keep practicing';
 const next=selected<4&&r.stars>0;
 dialog('<small>'+a.level.name+(slow?' · Slow practice':'')+'</small><h2 id="heading">'+label+'</h2><div class="stars resultStars" aria-label="'+r.stars+' stars">'+stars(r.stars)+'</div><div class="metrics"><b>'+r.accuracy+'%<small>Score</small></b><b>'+r.hits+' / '+r.total+'<small>Notes hit</small></b><b>'+r.best+'<small>Best streak</small></b></div><small>'+r.perfect+' perfect · '+r.extras+' extra taps · Best '+Math.max(previous,r.accuracy)+'%</small><p>'+advice+'</p>'+(next?button('next','Next level','start',true):button('start','Play again','reset',true))+'<div class="group">'+(next?button('start','Replay','reset'):'')+button('menu','Levels','levels')+'</div>')
}
play.onclick=start;$('#freeze').onclick=pause;
stage.addEventListener('pointerdown',e=>{
 if(e.button!==0||e.target.closest('button'))return;
 e.preventDefault();tap(e.timeStamp)
});
panel.onclick=e=>{
 const op=e.target.closest('button')?.dataset.action;
 if(op==='start')start();else if(op==='next'){selected++;start()}
 else if(op==='menu')menu();else if(op==='sound')sound();else if(op==='resume')resume();
 else if(op==='dismiss'){hide();state='home';$('#help').focus()}
};
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey)return;
 if(state==='play'&&['Space','KeyF','KeyJ','KeyD','KeyK'].includes(e.code)){
   e.preventDefault();if(!e.repeat)tap(e.timeStamp);return
 }
 if(e.repeat)return;
 if(e.code==='Escape'||e.code==='KeyP'){
   if(state==='play')pause();else if(state==='paused')resume();
   else if(state==='help')panel.querySelector('.close').click();else if(state==='results')menu();
 }
 if(state==='home'&&/^Digit[1-5]$/.test(e.code))select(Number(e.code.slice(-1))-1);
 if(state==='home'&&e.code==='Space'&&(document.activeElement===document.body||document.activeElement.closest('.card'))){e.preventDefault();start()}
 if(e.code==='Tab'&&!veil.hidden){
   const buttons=panel.querySelectorAll('button'),first=buttons[0],last=buttons[buttons.length-1];
   if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}
   else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}
 }
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
window.addEventListener('pagehide',pause);
window.addEventListener('resize',()=>{if(state==='paused'&&active)active.scene.draw(active.beat,false)});
})();
