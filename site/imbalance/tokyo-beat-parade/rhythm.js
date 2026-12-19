/* Each chart has 16 four-beat bars. Each letter occupies one beat.
   Q quarter, R quarter rest, E paired eighths, O eighth rest + eighth.
   HC half, WCCC whole, ST eighth + quarter + eighth, DF dotted quarter
   + eighth. The second beat of ST or DF has an attack only on the +.
   Long notes are always tapped once, with no key-release scoring. */
(() => {
const pulse=Array(16).fill('QQQQ').join(' ');
const groups=[
 ['Lantern Lane','Steady beat',0,[
   [84,'Tap once on each beat. Count “1 2 3 4”.',pulse],
   [96,'One tap on every beat.',pulse],
   [108,'Keep your taps even at this faster tempo.',pulse]
 ]],
 ['Sakura Crossing','Quarter rests',1,[
   [88,'Let beat 4 pass when it’s blue. Keep counting.',
    'QQQQ QQQR QQQQ QQQR   QQQR QQQR QQQQ QQQR   QQQR QQQQ QQQR QQQR   QQQQ QQQR QQQR QQQR'],
   [100,'Let the blue rests pass in silence.',
    'QQQR QQQR QRQQ QQRQ QQQR QRQR QRQQ QQQR QRQR QQRQ QRQQ RQQQ QQRQ QRQR RQQQ QQQR'],
   [110,'Count both beats when two rests follow each other.',
    'QQRR QQRQ QRQR QQQR   RQQQ QRQR QRRQ QQRQ   QRQQ RRQQ RQRQ QQQR   QRRQ RQQR QRQR QQQQ']
 ]],
 ['Koi Canal','Eighth notes',2,[
   [86,'Play two quick taps for each joined pair.',
    'QQQQ EQQQ QQQQ EQQQ   QQEQ QQEQ EQQQ QQEQ   EQEQ QQQQ EQEQ QQQQ   QEQE QQQQ EQEQ EQQQ'],
   [100,'Two joined notes? Tap twice in one beat.',
    'EQQQ EQEQ QEQE EEQQ QEQE EQQE EQEQ QEEQ EQER EQRQ QEQE EEQR REEQ EQEQ QEEE EEQQ'],
   [110,'Keep the pairs even. Leave the blue rests silent.',
    'EEQQ EQEE QEEQ EEEQ   QEEE EERQ EEQE QEEQ   REEE EEQR QEER EEEE   EQEE QERE EEEE EQQQ']
 ]],
 ['Moonlit Lake','Long notes',null,[
   [84,'Tap a half note once and count two beats.',
    'HCHC HCHC HCQQ HCHC   QQHC QQHC HCQQ HCHC   HCQQ QQHC HCQQ QQHC   HCHC QQHC HCQQ HCHC'],
   [94,'Tap once. Count 2 for a half or 4 for a whole.',
    'HCHC WCCC HCHC WCCC   HCQQ QQHC HCHC WCCC   QQHC WCCC HCQQ WCCC   HCQQ QQHC HCHC WCCC'],
   [106,'Tap once per note. Count through the rests.',
    'HCQE EEHC HCHC WCCC   QRHC HCQR EQHC WCCC   HCEQ QERQ HCER EQHC   WCCC HCEE REHC HCHC']
 ]],
 ['Neon Express','Offbeats',3,[
   [92,'On blue, wait half a beat. Tap on the +.',
    'QQQQ QOQQ QQQQ QOQQ   QOQQ QOQQ QQQO QQQO   QOQO QQQQ QOQO QQQQ   OQQQ OQQQ QOQO QQQQ'],
   [108,'Wait on blue. Tap + halfway to the next beat.',
    'QOQQ QOQQ QOQO QEQQ QOQO QOEQ ROQQ QOQR OQOQ EOQQ QOEO QQQR REOQ QOQO EOEO EEQQ'],
   [114,'Count every +, even when the first beat is silent.',
    'QOQO EOEO OEOQ QOOR   OOQQ OQOE EOQO OEER   ROEO OOOQ EOEO OQOQ   QEOO OOEO OOOO EQQQ']
 ]],
 ['Bamboo Grove','Syncopation',null,[
   [82,'Start with 1, the + after 1 and the + after 2.',
    'STQQ QQQQ STQQ QQQQ   STQQ STQQ QQQQ STQQ   QQST QQST QQQQ QQST   STQQ QQST STQQ QQQQ'],
   [94,'Count “1 + 2 +”. Let the middle note ring through 2.',
    'STQQ QQST STQQ STST   STEQ EQST STQR STST   QQST STST EQST STQQ   STST STQR QQST STQQ'],
   [104,'Keep counting the +s between beats.',
    'STEQ QOST STST OEST   STQR STST REST STEE   OQST STST STRO STST   EEST STOE STST STQQ']
 ]],
 ['Sunset Bay','Dotted rhythms',null,[
   [82,'Start on 1. Tap again on the + after 2.',
    'DFQQ QQQQ DFQQ QQQQ   DFQQ DFQQ QQQQ DFQQ   QQDF QQDF QQQQ QQDF   DFQQ QQDF DFQQ QQQQ'],
   [96,'Count a beat and a half for a dotted quarter.',
    'DFQQ QQDF DFQQ DFDF   DFQE EQDF DFQR DFDF   HCDF DFHC DFDF QQDF   DFDF DFQR EQDF DFQQ'],
   [108,'Watch for the change from dotted to syncopated.',
    'DFEE EQDF DFDF QODF   DFST STDF DFQR DFDF   OEDF DFST DFDF STDF   DFOQ EEDF DFST DFQQ']
 ]],
 ['Firework Summit','Festival mix',4,[
   [96,'Tap the gold notes and skip the blue rests.',
    'QQQQ QQQR EQEQ EEQQ   QOQQ QQQR EQQE HCHC   QEQO QRQQ EOQQ QQHC   QOQO EEQR EQEQ EQQQ'],
   [116,'Keep the beat through every change.',
    'QQEQ EQER QOQQ EEQR EQQE QOEO RQEE EEEQ QOQO OQEQ REOQ QEEO EQER OEOQ EEEE EQQQ'],
   [120,'Bring all seven skills together. One tap per note.',
    'QEQE EEQR STQQ DFHC   OQEO HCEE QOST EQDF   STDF DFST WCCC EOEO   DFEE STOQ EEEE EQQQ']
 ]]
];

// Build the guide percussion and playable notes from the same eighth-note grid.
const attacks={Q:'x.',R:'..',E:'xx',O:'.x',H:'x.',C:'..',W:'x.',S:'xx',T:'.x',D:'x.',F:'.x'};
const levels=groups.flatMap(([name,skill,oldId,charts],group)=>
 charts.map(([bpm,tip,bars],tier)=>{
   const tiles=[],notes=[],patterns=[];
   for(const bar of bars.split(/\s+/)){
     let pattern='';
     for(const code of bar){
       const t=tiles.length, pair=attacks[code], ids=[];
       for(let i=0;i<2;i++)if(pair[i]==='x')ids.push(notes.push(t+i*.5)-1);
       tiles.push({code,ids});pattern+=pair;
     }
     patterns.push(pattern);
   }
   return {name,skill,bpm,tip,patterns,tiles,notes,group,tier,legacy:tier===1?oldId:null};
 })
);
function round(level,bpm){
 const sec=60/bpm, notes=level.notes;
 const status=notes.map(()=>0), offsets=[], marks=[], slips=[];
 let cursor=0, hits=0, perfect=0, best=0, streak=0, extras=0, last=-Infinity;
 // Split only the space between two close notes. The side next to a
 // rest or a longer note keeps its full window. Midpoint ties go left.
 function tolerance(i,direction){
   const neighbor=notes[i+direction];
   return neighbor==null ? .175 : Math.min(.175,Math.abs(neighbor-notes[i])*sec*.5);
 }
 function advance(beat){
   let missed=false;
   while(cursor<notes.length && (beat-notes[cursor])*sec>tolerance(cursor,1)+1e-6){
     status[cursor++]=-1;streak=0;missed=true;
   }
   return missed;
 }
 function strike(beat){
   const missed=advance(beat);
   if(beat*sec<-.18||beat>=64||(beat-last)*sec<.055-1e-8)return null;
   last=beat;
   const i=cursor,offset=(beat-notes[i])*sec;
   if(i<notes.length && Math.abs(offset)<=tolerance(i,offset<0?-1:1)+1e-6){
     const exact=Math.abs(offset)<=.080+1e-8;
     status[cursor++]=exact?2:1;
     marks[i]=offset;offsets.push(offset);hits++;if(exact)perfect++;
     best=Math.max(best,++streak);
     return {i,beat,offset,exact,streak,missed};
   }
   // Name the nearest written subdivision, including a rest tapped early.
   const pos=Math.min(63.5,Math.max(0,Math.round(beat*2)*.5)),code=level.tiles[Math.floor(pos)].code;
   const rest=code==='R'||(code==='O'&&Number.isInteger(pos));
   const wait=code==='C'||((code==='T'||code==='F')&&Number.isInteger(pos))||
     ('HDW'.includes(code)&&!Number.isInteger(pos));
   slips.push({pos,rest,wait});
   streak=0;extras++;return {i:-1,beat,rest,wait,missed};
 }
 function results(){
   const total=notes.length;
   const accuracy=perfect===total&&!extras?100:Math.min(99,Math.round(100*(.8*hits+.2*perfect)/(total+1.5*extras)));
   const stars=accuracy>=90?3:accuracy>=70?2:accuracy>=45?1:0;
   const bias=offsets.reduce((a,b)=>a+b,0)/Math.max(1,hits);
   return {total,hits,perfect,extras,best,accuracy,stars,bias};
 }
 // A short, playable example tied to this performance. The bar with
 // the most missed attacks or tapped rests takes priority over timing.
 function review(){
   const sections=level.patterns.map((_,bar)=>({bar,weight:0,issue:null}));
   function flag(pos,kind,weight){
     const section=sections[Math.floor(pos/4)];
     section.weight+=weight;
     if(!section.issue||weight>section.issue.weight)section.issue={pos,kind,weight};
   }
   notes.forEach((pos,i)=>{
     if(status[i]<=0)flag(pos,'miss',Number.isInteger(pos)?4:6);
     else if(status[i]===1)flag(pos,marks[i]<0?'early':'late',1);
   });
   slips.forEach(({pos,rest,wait})=>flag(pos,rest?'rest':wait?'wait':'extra',rest||wait?7:3));
   const worst=sections.reduce((a,b)=>b.weight>a.weight?b:a);
   function describe(section){
     if(!hits)return 'Tap each gold note as it reaches the white ring.';
     if(!section.issue)return worst.weight?'Every note in this bar was spot on!':'All 16 bars were spot on!';
     let hint;
     const {pos,kind}=section.issue,beat=Math.floor(pos)%4+1;
     const code=level.tiles[Math.floor(pos)].code;
     const at=pos%1?'the + after '+beat:'beat '+beat;
     if(kind==='rest')hint=code==='O'?'Wait on '+beat+'. Tap on the + after '+beat+'.':'Let beat '+beat+' pass in silence. Keep counting.';
     else if(kind==='wait'){
       if(code==='T'||code==='F')hint='Wait through '+beat+'. Tap on the + after '+beat+'.';
       else if(code==='D')hint='Wait a beat and a half. Tap on the + after '+(beat+1)+'.';
       else hint='Tap a long note once. Count until the next gold note.';
     }else if(kind==='miss'){
       if(code==='E')hint='Tap twice on beat '+beat+'. Count “'+beat+' +”.';
       else if(code==='S'||code==='T'){
         const n=code==='S'?beat:beat-1;
         hint='Tap '+n+', the + after '+n+' and the + after '+(n+1)+'.';
       }else if(code==='F'||code==='D'){
         const n=code==='D'?beat:beat-1;
         hint='Tap on '+n+', then the + after '+(n+1)+'.';
       }else if(code==='O')hint='Wait on '+beat+'. Tap on the + after '+beat+'.';
       else hint='Catch the gold note on '+at+'.';
     }else if(kind==='early'||kind==='late'){
       hint=kind==='early'?'A little early on '+at+'. Wait for the ring.':'A little late on '+at+'. Tap a bit sooner.';
     }else hint='One tap per gold note. Keep a steady count.';
     return hint;
   }
   for(const section of sections)section.hint=describe(section);
   return {bar:hits?worst.bar:0,sections};
 }
 return {status,advance,strike,results,review,get streak(){return streak},get cursor(){return cursor}};
}
window.Rhythm={levels,round};
})();
