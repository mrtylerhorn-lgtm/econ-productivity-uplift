/* Q = quarter, R = quarter rest, E = beamed eighths, O = eighth rest + eighth.
   All positions are expressed in quarter-note beats in 4/4. */
(() => {
const levels = [
 ['Lantern Lane','Steady beat',96,'One tap on every beat.',Array(16).fill('QQQQ').join(' ')],
 ['Sakura Crossing','Quarter rests',100,'Let the blue rests pass in silence.',
  'QQQR QQQR QRQQ QQRQ QQQR QRQR QRQQ QQQR QRQR QQRQ QRQQ RQQQ QQRQ QRQR RQQQ QQQR'],
 ['Koi Canal','Eighth notes',100,'Two joined notes? Tap twice in one beat.',
  'EQQQ EQEQ QEQE EEQQ QEQE EQQE EQEQ QEEQ EQER EQRQ QEQE EEQR REEQ EQEQ QEEE EEQQ'],
 ['Neon Express','Offbeats',108,'Wait on blue. Tap + halfway to the next beat.',
  'QOQQ QOQQ QOQO QEQQ QOQO QOEQ ROQQ QOQR OQOQ EOQQ QOEO QQQR REOQ QOQO EOEO EEQQ'],
 ['Firework Summit','Festival mix',116,'Keep the beat through every change.',
  'QQEQ EQER QOQQ EEQR EQQE QOEO RQEE EEEQ QOQO OQEQ REOQ QEEO EQER OEOQ EEEE EQQQ']
].map(([name,skill,bpm,tip,bars])=>{
 const tiles=[],notes=[],patterns=[];
 for(const bar of bars.split(' ')){
   let pattern='';
   for(const code of bar){
     const t=tiles.length, hits=code==='R'?[]:code==='E'?[0,.5]:code==='O'?[.5]:[0];
     const ids=hits.map(b=>notes.push(t+b)-1);
     tiles.push({code,ids}); pattern+=({R:'..',O:'.x',E:'xx',Q:'x.'})[code];
   }
   patterns.push(pattern);
 }
 return {name,skill,bpm,tip,patterns,tiles,notes};
});
function round(level,bpm){
 const sec=60/bpm, notes=level.notes;
 const status=notes.map(()=>0), offsets=[];
 let cursor=0, hits=0, perfect=0, best=0, streak=0, extras=0, last=-Infinity;
 function tolerance(i){
   return Math.min(.175,Math.min((notes[i+1]??100)-notes[i],notes[i]-(notes[i-1]??-10))*sec*.47);
 }
 function advance(beat){
   let missed=false;
   while(cursor<notes.length && (beat-notes[cursor])*sec>tolerance(cursor)+1e-6){
     status[cursor++]=-1;streak=0;missed=true;
   }
   return missed;
 }
 function strike(beat){
   const missed=advance(beat);
   if(beat*sec<-.18||beat>=64||(beat-last)*sec<.055-1e-8)return null;
   last=beat;
   const i=cursor,offset=(beat-notes[i])*sec;
   if(i<notes.length && Math.abs(offset)<=tolerance(i)+1e-6){
     const exact=Math.abs(offset)<=.080+1e-8;
     status[cursor++]=exact?2:1;
     offsets.push(offset);hits++;if(exact)perfect++;
     best=Math.max(best,++streak);
     return {i,beat,offset,exact,streak,missed};
   }
   const tile=level.tiles[Math.max(0,Math.floor(beat+.1))];
   const rest=tile&&(tile.code==='R'||(tile.code==='O'&&beat%1<.33));
   streak=0;extras++;return {i:-1,beat,rest,missed};
 }
 function results(){
   const total=notes.length,accuracy=Math.round(100*(.8*hits+.2*perfect)/(total+1.5*extras));
   const stars=accuracy>=90?3:accuracy>=70?2:accuracy>=45?1:0;
   const bias=offsets.reduce((a,b)=>a+b,0)/Math.max(1,hits);
   return {total,hits,perfect,extras,best,accuracy,stars,bias};
 }
 return {status,advance,strike,results,get streak(){return streak},get cursor(){return cursor}};
}
window.Rhythm={levels,round};
})();
