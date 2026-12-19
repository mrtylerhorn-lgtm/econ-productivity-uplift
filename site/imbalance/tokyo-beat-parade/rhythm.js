/* One tile per quarter beat in 4/4. H+C is one half note, O is an
   eighth rest plus an eighth note. The playable map and score share a clock. */
(() => {
'use strict';
const levels=[
 ['Lantern Lane','Steady beat',96,'Tap on every beat to leap from drum to drum.',
  'QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ QQQQ',[8,16,24,32,36,44,48,56,60]],
 ['Sakura Crossing','Quarter rests',100,'Stay quiet on blue to slide under the gates.',
  'QQQR QQQR QRQQ QQRQ QQQR QRQR QRQQ QQQR QRQR QQRQ QRQQ RQQQ QQRQ QRQR RQQQ QQQR',[8,16,24,32,40,48,60]],
 ['Koi Canal','Eighth & half notes',100,'Tap twice for pairs. Hold the hollow note for two beats.',
  'EQQQ EQEQ QEQE HCQQ QEQE EQQE HCEQ QEEQ EQER HCRQ QEQE EEQR QHCE EQEQ HCEE EEQQ',[8,16,40,48]],
 ['Neon Express','Offbeats',108,'Duck on blue. Tap on the + between beats.',
  'QOQQ QOQQ QOQO QEQQ QOQO QOEQ ROQQ QOQR OQOQ EOQQ QOEO QQQR REOQ QOQO EOEO EEQQ',[4,8,16,20,28,40,44,52]],
 ['Firework Summit','Dragon chase',116,'Outrun the dragon. Hold hollow notes for two beats.',
  'QQEQ EQER QOQQ EEQR QHCE QOEO RQEE EEEQ QOQO HCEQ REOQ QEEO QHCR OEOQ EEEE EQQQ',[0,8,16,20,32,44,48,62]]
].map(([name,skill,bpm,tip,bars,screens],index)=>{
 const tiles=[],notes=[],patterns=[],actions=[];
 for(const bar of bars.split(' ')){
   let pattern='';
   for(const code of bar){
     const t=tiles.length,hits=code==='R'||code==='C'?[]:code==='E'?[0,.5]:code==='O'?[.5]:[0];
     const action=code==='H'?'ride':code==='E'?'bounce':screens.includes(t)?'smash':code==='O'?'dash':'jump';
     const ids=hits.map(b=>{actions.push(action);return notes.push(t+b)-1});
     tiles.push({code,ids,action});pattern+=({R:'..',C:'..',O:'.x',E:'xx',Q:'x.',H:'x.'})[code];
   }
   patterns.push(pattern);
 }
 return {name,skill,bpm,tip,patterns,tiles,notes,actions,index};
});
function round(level,bpm,practice=false,snapshot=null){
 const sec=60/bpm, {notes,actions}=level, origin=snapshot?.at||0;
 const status=notes.map((_,i)=>snapshot?.status[i]||0);
 let cursor=snapshot?.cursor||0,hits=snapshot?.hits||0,perfect=snapshot?.perfect||0,best=snapshot?.best||0;
 let streak=0,extras=snapshot?.extras||0,biasSum=snapshot?.biasSum||0,last=-Infinity;
 let hold=null,lives=3,invincible=-Infinity,safe=snapshot,checkpoint=origin,events=[];
 function tolerance(i){
   return Math.min(.175,Math.min((notes[i+1]??100)-notes[i],notes[i]-(notes[i-1]??-10))*sec*.47);
 }
 function lose(beat,reason,i=-1){
   streak=0;
   const damaged=!practice&&beat>=invincible;
   if(damaged){lives=Math.max(0,lives-1);invincible=beat+.85}
   events.push({kind:'hurt',beat,reason,i,damaged});
 }
 function score(i,offset,exact,beat){
   status[i]=exact?2:1;hits++;biasSum+=offset;if(exact)perfect++;
   best=Math.max(best,++streak);
   if(!practice&&streak%8===0&&lives<3){lives++;events.push({kind:'heal',beat})}
 }
 function sustain(beat,released=false){
   if(!hold||!lives)return;
   const {i,end,offset,exact}=hold;
   if(beat>=end-.175/sec){
     score(i,offset,exact,beat);hold=null;events.push({kind:'land',beat,i});
   }else if(released){
     hold=null;status[i]=-1;lose(beat,'Hold longer',i);
   }
 }
 function savePoint(n){
   checkpoint=n;lives=3;invincible=-Infinity;
   safe={at:n,cursor,hits,perfect,best,extras,biasSum,status:status.slice(0,cursor)};
   events.push({kind:'checkpoint',beat:n});
 }
 function advance(beat){
   if(!lives)return false;
   sustain(beat);
   let missed=false;
   while(cursor<notes.length && (beat-notes[cursor])*sec>tolerance(cursor)+1e-6){
     const t=notes[cursor];
     while(checkpoint<48 && t>=checkpoint+16)savePoint(checkpoint+16);
     status[cursor]=-1;lose(t+tolerance(cursor)/sec,actions[cursor]==='smash'?'Blocked!':actions[cursor]==='ride'?'Missed koi!':'Miss',cursor++);
     missed=true;if(!lives)return true;
   }
   // The next phrase may start slightly early. Never save an unresolved
   // eighth note from the previous phrase, or count an early hit twice.
   while(checkpoint<48&&beat>=checkpoint+16&&(!hold)&&(notes[cursor]??64)>=checkpoint+16)savePoint(checkpoint+16);
   return missed;
 }
 function strike(beat,source='key'){
   if(!lives||beat>=64||(beat-origin)*sec<-.18||(beat-last)*sec<.055-1e-8)return null;
   const missed=advance(beat);
   if(!lives)return null;
   last=beat;
   const i=cursor,offset=(beat-notes[i])*sec;
   if(i<notes.length && Math.abs(offset)<=tolerance(i)+1e-6){
     if(checkpoint<48&&notes[i]>=checkpoint+16)savePoint(checkpoint+16);
     const exact=Math.abs(offset)<=.080+1e-8,action=actions[i];
     cursor++;
     if(action==='ride'){hold={i,end:notes[i]+2,source,offset,exact};status[i]=3}
     else score(i,offset,exact,beat);
     return {i,beat,offset,exact,action,streak,missed};
   }
   const tile=level.tiles[Math.max(0,Math.floor(beat+.1))];
   const rest=tile&&(tile.code==='R'||(tile.code==='O'&&beat%1<.33));
   extras++;lose(beat,rest?'Stay low!':hold?'Keep holding':'Extra tap');return {i:-1,beat,rest,missed};
 }
 function release(beat,source='key'){
   if(hold?.source===source)sustain(beat,true);
 }
 function results(){
   const total=notes.length,accuracy=Math.min(perfect===total&&!extras?100:99,Math.round(100*(.8*hits+.2*perfect)/(total+1.5*extras)));
   const stars=accuracy>=90?3:accuracy>=70?2:accuracy>=45?1:0;
   return {total,hits,perfect,extras,best,accuracy,stars,bias:biasSum/Math.max(1,hits)};
 }
 return {status,advance,strike,release,results,origin,practice,drain(){const batch=events;events=[];return batch},
  get lives(){return lives},get safe(){return safe},get hold(){return hold},get streak(){return streak},get cursor(){return cursor}};
}
window.Rhythm={levels,round};
})();
