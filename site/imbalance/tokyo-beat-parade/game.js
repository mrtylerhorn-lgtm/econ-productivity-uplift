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
// Keep all five classic scores on their original maps. Each new level
// gets a separate record for each of the two playing speeds.
function recordId(i){
 const l=levels[i];
 return (slow?'slow-':'normal-')+(l.legacy??('course-'+l.group+'-'+l.tier));
}
const picker=$('#picker'),choose=$('#choose'),levelSpeed=$('#levelSpeed');
const tiers=['Warm-up','Main','Challenge'];
const bestStars=i=>Math.min(3,Math.max(0,Number(saved[recordId(i)]?.stars)||0));
function recommended(first=0,end=levels.length){
 for(let i=first;i<end;i++)if(!bestStars(i))return i;
 return first;
}
function select(i){
 selected=i;
 for(const card of choices.querySelectorAll('.card')){
   if(+card.dataset.index===selected)card.setAttribute('aria-current','true');
   else card.removeAttribute('aria-current');
 }
}
function updatePlay(){
 // Recommendations use the existing, separate normal and practice records.
 selected=recommended();
 const progress=levels.some((_,i)=>bestStars(i)>0),done=progress&&bestStars(selected)>0;
 play.querySelector('span').textContent=done?'Play again':progress?'Continue':'Play';
 const number=play.querySelector('small');
 number.hidden=!progress||done;
 number.textContent=number.hidden?'':'Level '+(selected+1);
}
function cards(){
 let total=0,html='';
 for(let group=0;group<levels.length/3;group++){
   const first=group*3,map=levels[first];
   const image=(document.documentElement.dataset.assets||'')+'stage'+ParadeScene.stageIDs[group]+'.webp';
   const entry=recommended(first,first+3);
   html+='<div class="course" role="group" aria-label="'+map.name+' · '+map.skill+'">'+
     '<button class="cover" tabindex="-1" data-index="'+entry+'" aria-label="Play '+map.name+' from level '+(entry+1)+'" >'+
     '<span class="view" aria-hidden="true" style="background-image:url('+image+')"></span>'+
     '<b>'+map.name+'</b><small>'+map.skill+'</small></button><div class="steps">';
   for(let i=first;i<first+3;i++){
     const l=levels[i],n=bestStars(i),bpm=Number((l.bpm*(slow?.8:1)).toFixed(1));total+=n;
     html+='<button type="button" class="card" data-index="'+i+'" aria-label="Level '+(i+1)+', '+l.name+', '+l.skill+', '+tiers[l.tier]+', '+bpm+' BPM, '+n+' stars" title="'+tiers[l.tier]+' · '+bpm+' BPM">'+
     '<span class="num">'+(i+1)+'</span>'+(n?'<span class="stars">'+stars(n)+'</span>':'')+'</button>';
   }
   html+='</div></div>';
 }
 choices.innerHTML=html;
 $('#overall').innerHTML=svg('star')+total+' / '+levels.length*3;
 select(selected);
}
function showPicker(focusLevel=false){
 state='picker';home.hidden=true;stage.hidden=true;picker.hidden=false;
 cards();
 if(focusLevel){
   const chosen=choices.querySelector('.card[aria-current]');
   chosen.focus({preventScroll:true});
   chosen.closest('.course').scrollIntoView({block:'nearest',inline:'nearest'});
 }else{
   window.scrollTo(0,0);
   $('#pickerTitle').focus({preventScroll:true});
 }
}
function showHome(){
 state='home';picker.hidden=true;stage.hidden=true;home.hidden=false;
 updatePlay();window.scrollTo(0,0);choose.focus({preventScroll:true});
}
updatePlay();
choose.onclick=()=>showPicker();
$('#backHome').onclick=showHome;
choices.onclick=e=>{
 const el=e.target.closest('button[data-index]');
 if(!el||state!=='picker')return;
 select(Number(el.dataset.index));start();
};
speed.onclick=levelSpeed.onclick=()=>{
 slow=!slow;
 for(const control of [speed,levelSpeed])control.setAttribute('aria-pressed',String(slow));
 // A slow retry from the results screen must retain the song just played.
 if(state==='home'||state==='picker')updatePlay();
 if(state==='picker')cards();
 $('#alert').textContent=slow?'Slow practice at 80 percent speed':'Normal speed';
};
$('#opening').onclick=()=>window.replayParadeIntro?.();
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
 const focus=panel.querySelector('.close, .action')||panel.querySelector('button');
 focus.focus({preventScroll:true});
 if(focus.getBoundingClientRect().bottom>innerHeight)focus.scrollIntoView({block:'nearest'})
}
function hide(){
 veil.hidden=true;panel.innerHTML='';home.inert=stage.inert=false;document.body.style.overflow='';
}
function help(){
 state='help';
 const rows=[
   ['Q','<b>Tap once</b> on each gold note. Keep counting through the blue rests.'],
   ['E','<b>Tap twice</b> for a pair of eighth notes. Say “1 +” in one beat.'],
   ['H','<b>Tap once</b> for a half or whole note. Count two or four beats. No need to hold.'],
   ['O','<b>Wait on blue.</b> Tap on the + halfway to the next beat.'],
   ['S','<b>Syncopation</b> can go short, long, short. Tap on 1, the + after 1 and the + after 2.'],
   ['D','For a <b>dotted quarter and eighth</b>, tap on 1 and the + after 2.']];
 dialog('<button class="tool close" data-action="dismiss" aria-label="Close">'+svg('close')+'</button><h2 id="heading">How to play</h2><p>Press Play or choose a level. Each set has a warm-up, a main level and a challenge. After four clicks, tap the screen or press Space when a gold note reaches the ring.</p>'+rows.map(([k,s])=>'<div class="help-row"><canvas width="168" height="120" data-kind="'+k+'"></canvas><span>'+s+'</span></div>').join('')+'<p>Slow practice plays at 80% speed. Missed notes and extra taps affect your score, and the song keeps going.</p>'+button('start','Play level '+(selected+1),'start',true));
 for(const c of panel.querySelectorAll('canvas'))ParadeScene.demo(c.getContext('2d'),c.dataset.kind);
}
$('#help').onclick=help;
function stop(){
 stopExample();serial++;
 if(active){cancelAnimationFrame(active.frame);clearInterval(active.timer);active.out.disconnect();active=null}
}
function menu(){
 stop();hide();showPicker(true)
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
 // Keep the upcoming measure ready even if a frame stalls on a tablet.
 while(a.next<=16 && (a.next===0||a.start+4*a.next*a.sec<ctx.currentTime+4*a.sec+.2)){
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
 if(state==='loading'||state==='play'||document.getElementById('paradeIntro'))return;
 stop();const id=serial;hide();
 state='loading';home.hidden=picker.hidden=true;stage.hidden=false;
 document.activeElement?.blur();window.scrollTo(0,0);
 const level=levels[selected],bpm=level.bpm*(slow?.8:1),sec=60/bpm;
 $('#trackName').textContent=(selected+1)+' · '+level.name;
 $('#alert').textContent='Level '+(selected+1)+'. '+level.tip;
 $('#tempo').textContent=(slow?'Slow · ':'')+level.skill+' · '+Number(bpm.toFixed(1))+' BPM';
 $('#hits').textContent='0';$('#bar').textContent='Get ready';$('#progress i').style.transform='scaleX(0)';
 count.hidden=false;$('#count b').textContent='';$('#count span').textContent='Getting ready…';
 hint.innerHTML=matchMedia('(pointer: coarse)').matches?'Tap anywhere on the beat':'Tap anywhere or press <kbd>Space</kbd>';
 try{
   const ready=audio();
   const run=round(level,bpm),scene=ParadeScene.create($('#world'),level.group,level,run);
   scene.draw(-4,false);
   const imgs=[ParadeScene.hero,ParadeScene.props,ParadeScene.maps[level.group]];
   await Promise.all([ready,...imgs.map(img=>img.decode?.().catch(()=>{}))]);
   if(serial!==id)return;
   const out=ctx.createGain();out.connect(master);
   const music=ParadeMusic(ctx,out,selected,bpm);
   const first=ctx.currentTime+.21;
   for(let j=0;j<4;j++)music.count(first+j*sec,j===0);
   const a=active={level,music,scene,run,out,sec,start:first+4*sec,next:0,beat:-4.25,display:-9};
   state='play';schedule(a);a.timer=setInterval(()=>schedule(a),75);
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
   if(n>=4&&a.hintShown!==true){
     a.hintShown=true;
     hint.textContent=['One tap per beat','Blue means rest','Joined notes = two taps','Tap once · Count 2 or 4 beats','Tap + between the beats','Syncopation · Short, long, short','Dotted quarter = 1½ beats','Gold = tap   ·   Blue = rest'][a.level.group];
   }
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
 dialog('<small>Level '+(selected+1)+' · '+levels[selected].name+'</small><h2 id="heading">Paused</h2><p>'+levels[selected].tip+'</p>'+button('resume','Resume','start',true)+'<div class="group">'+button('start','Restart','reset')+button('menu','Levels','levels')+'<button class="tool sound" data-action="sound" aria-label="'+(muted?'Turn on sound':'Mute')+'">'+svg(muted?'muted':'speaker')+'</button></div>');
}
async function resume(){
 if(state!=='paused')return;
 const a=active;
 try{await ctx.resume();if(!a||a!==active||state!=='paused')return;hide();state='play';schedule(a);tick(a)}catch(e){error()}
}
let example=null;
function stopExample(){
 if(!example)return;
 const ex=example;
 example=null;cancelAnimationFrame(ex.frame);ex.out.disconnect();
 if(ex.canvas.isConnected){
   ParadeScene.reviewBar(ex.canvas,ex.level,ex.bar);
   ex.button.setAttribute('aria-pressed','false');
   ex.label.textContent=ex.caption;ex.button.setAttribute('aria-label',ex.name);
 }
}
// Model just the written rhythm, twice at practice tempo. No score is
// recorded, and the example never changes the player's selected speed.
async function modelBar(){
 if(example){stopExample();return}
 if(state!=='results'||!active)return;
 const a=active,level=a.level,bar=a.summary.bar;
 const button=$('#listen'),label=button.querySelector('span'),canvas=$('#measure');
 const out=ctx.createGain();out.connect(master);
 const ex=example={level,bar,out,button,label,canvas,caption:label.textContent,name:button.getAttribute('aria-label')};
 button.setAttribute('aria-pressed','true');button.setAttribute('aria-label','Stop example');
 try{
   await ctx.resume();
   if(example!==ex||active!==a)return;
   const tempo=level.bpm*.8,sec=60/tempo;
   const music=ParadeMusic(ctx,out,selected,tempo);
   // Leave the victory chord behind when the player starts a review.
   a.out.disconnect();
   const start=ctx.currentTime+.08;
   for(let k=0;k<2;k++)music.count(start+k*sec,false);
   const first=start+2*sec;
   for(let n=0;n<16;n++){
     const position=n%8,when=first+n*.5*sec;
     music.model(when,position,level.patterns[bar][position]==='x');
   }
   let last=-10;
   function draw(){
     if(ex!==example)return;
     const b=clock({start:first,sec});
     if(b>=8){stopExample();return}
     const tick=Math.floor(b*2);
     if(tick!==last){
       last=tick;
       label.textContent=b<0?'Count in':b<4?(muted?'Watch':'Listen'):'Again';
       ParadeScene.reviewBar(canvas,level,bar,b<0?-1:b%4);
     }
     ex.frame=requestAnimationFrame(draw);
   }
   draw();
 }catch(err){
   stopExample();if(active===a)$('#alert').textContent='Playback paused. Try again.';
 }
}
function finish(a){
 clearInterval(a.timer);state='results';
 a.run.advance(67);
 const r=a.run.results(),key=recordId(selected),previous=saved[key]?.score||0;
 if(r.accuracy>previous){saved[key]={score:r.accuracy,stars:r.stars};save()}
 if(r.stars)a.music.win(ctx.currentTime+.035);
 const complete=r.stars>0&&levels.every((_,i)=>saved[recordId(i)]?.stars>0);
 const label=complete&&selected===levels.length-1?'Parade complete!':r.accuracy===100?'Perfect parade!':r.stars===3?'Brilliant rhythm!':r.stars===2?'Great groove!':r.stars?'On your way!':'Keep practicing';
 const next=selected<levels.length-1&&r.stars>0;
 const info=a.summary=a.run.review();
 const image=(document.documentElement.dataset.assets||'')+'stage'+ParadeScene.stageIDs[a.level.group]+'.webp';
 const heading='Level '+(selected+1)+' · '+a.level.name;
 const record=previous&&r.accuracy>previous?'New best!':'Best '+Math.max(previous,r.accuracy)+'%';
 const metric=(number,text)=>'<b>'+number+'<small>'+text+'</small></b>';
 const barMap=info.sections.map(({weight,bar})=>'<i data-bar="'+bar+'" class="'+(weight>=3?'missed':weight?'closeBeat':'clear')+'"></i>').join('');
 const more=next?button('start','Replay','reset'):!slow&&r.stars===0?button('slow','Slow retry','reset'):'';
 dialog('<div class="recap">'+
   '<div class="resultTop">'+
    '<div class="resultArt" style="background-image:linear-gradient(90deg,#081334fa,#091439bd 53%,#15255922),url('+image+')">'+
      '<small>'+heading+'</small><h2 id="heading">'+label+'</h2>'+
      '<div class="stars resultStars" role="img" aria-label="'+r.stars+' of 3 stars">'+stars(r.stars)+'</div>'+
      '<canvas class="foxPrize" width="256" height="256" aria-hidden="true"></canvas></div>'+
    '<div class="metrics">'+metric(r.accuracy+'%','Score')+metric(r.hits+' / '+r.total,'Notes hit')+metric(r.best,'Best streak')+'</div>'+
    '<div class="bestLine">'+r.perfect+' perfect · '+r.extras+' extra '+(r.extras===1?'tap':'taps')+' · <b>'+record+'</b></div>'+
    (slow?'<div class="modeLabel">Slow practice</div>':'')+
   '</div>'+
   '<div class="listenBox">'+
    '<div class="barLine" aria-hidden="true">'+barMap+'</div>'+
    '<div class="listenHead"><div class="barPick">'+
      '<button type="button" aria-label="Previous bar" data-action="prevBar">'+svg('back')+'</button>'+
      '<strong id="barNumber"></strong>'+
      '<button type="button" aria-label="Next bar" data-action="nextBar">'+svg('back')+'</button></div>'+
      '<button type="button" class="tool" data-action="listen" id="listen" aria-pressed="false">'+
        svg('start','begin')+svg('close','end')+'<span></span></button></div>'+
    '<canvas id="measure" width="800" height="140" role="img"></canvas>'+
    '<p aria-live="polite" id="tip"></p></div>'+
   '<div class="resultActions">'+(next?button('next','Next level','start',true):button('start','Play again','reset',true))+
    '<div class="group">'+more+button('menu','Levels','levels')+'</div></div>'+
  '</div>');
 ParadeScene.souvenir($('.foxPrize'));
 chooseBar(info.bar);
}
function chooseBar(bar){
 if(state!=='results'||!active)return;
 stopExample();
 const info=active.summary,level=active.level;
 bar=info.bar=(bar+info.sections.length)%info.sections.length;
 const alt=level.patterns[bar].split('').flatMap((note,i)=>note==='x'?[i%2?'and of '+((i+1)/2):String(i/2+1)]:[]).join(', ');
 for(const item of panel.querySelectorAll('[data-bar]'))item.classList.toggle('chosen',Number(item.dataset.bar)===bar);
 const n=bar+1,verb=muted?'Watch':'Hear';
 $('#barNumber').textContent='Bar '+n+' / 16';
 $('#tip').textContent=info.sections[bar].hint;
 $('#listen span').textContent=verb+' bar '+n;
 $('#listen').setAttribute('aria-label',verb+' bar '+n+' twice at practice speed');
 $('#measure').setAttribute('aria-label','Bar '+n+'. Tap on '+alt+'.');
 ParadeScene.reviewBar($('#measure'),level,bar);
}
play.onclick=start;$('#freeze').onclick=pause;
stage.addEventListener('pointerdown',e=>{
 if(e.button!==0||e.target.closest('button'))return;
 e.preventDefault();tap(e.timeStamp)
});
panel.onclick=e=>{
 const op=e.target.closest('button')?.dataset.action;
 if(op==='listen')modelBar();
 else if(op==='prevBar'||op==='nextBar')chooseBar(active.summary.bar+(op==='prevBar'?-1:1));
 else if(e.target.matches('[data-bar]'))chooseBar(Number(e.target.dataset.bar));
 else if(op==='slow'&&state==='results'&&!slow){speed.click();start()}
 else if(op==='start')start();else if(op==='next'&&state==='results'&&selected<levels.length-1){selected++;start()}
 else if(op==='menu')menu();else if(op==='sound')sound();else if(op==='resume')resume();
 else if(op==='dismiss'){hide();state='home';$('#help').focus()}
};
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey||document.getElementById('paradeIntro'))return;
 if(e.code==='Space'&&document.activeElement===$('#freeze'))return;
 if(state==='play'&&['Space','KeyF','KeyJ','KeyD','KeyK'].includes(e.code)){
   e.preventDefault();if(!e.repeat)tap(e.timeStamp);return
 }
 if(e.repeat)return;
 if(state==='results'&&(e.code==='ArrowLeft'||e.code==='ArrowRight')){
   e.preventDefault();chooseBar(active.summary.bar+(e.code==='ArrowLeft'?-1:1));return
 }
 if(state==='picker'&&e.code==='Escape'){e.preventDefault();showHome();return}
 if(e.code==='Escape'||e.code==='KeyP'){
   if(state==='play')pause();else if(state==='paused')resume();
   else if(state==='help')panel.querySelector('.close').click();else if(state==='results')menu();
 }
 if((state==='home'||state==='picker')&&/^Digit[1-9]$/.test(e.code)){
   if(state==='home')showPicker();
   select(Number(e.code.slice(-1))-1);
   choices.querySelector('.card[aria-current]').focus();
 }
 if(state==='home'&&e.code==='Space'&&document.activeElement===document.body){e.preventDefault();start()}
 if(e.code==='Tab'&&!veil.hidden){
   const buttons=panel.querySelectorAll('button'),first=buttons[0],last=buttons[buttons.length-1];
   if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}
   else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}
 }
});
document.addEventListener('visibilitychange',()=>{if(document.hidden){stopExample();pause()}});
window.addEventListener('pagehide',()=>{stopExample();pause()});
window.addEventListener('resize',()=>{if(state==='paused'&&active)active.scene.draw(active.beat,false)});
})();
