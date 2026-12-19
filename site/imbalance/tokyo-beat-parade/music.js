/* Original score and instruments for Tokyo Beat Parade, Mrs. Musical Pants.
   Sixteen measures per song, scheduled on the audio clock. The instruments
   are synthesized once and played back natively, including their tails. */
(() => {
  'use strict';
  const SR = 24000, TAU = 2*Math.PI, s = Math.sin, exp = Math.exp;
  const hz = n => 440 * 2 ** ((n-69)/12);
  const samples = {};
  function build() {
    if (samples.kick) return;
    let seed = 36193;
    const noise = () => ((seed = Math.imul(seed,1664525)+1013904223|0)/2147483648);
    // Slightly colored stick noise, string buzz and air.
    function make(name,root,length,fn) {
      const data = new Float32Array(Math.ceil(length*SR));
      const freq = hz(root)*TAU;
      let slow = 0, low = 0, fast = 0, last = 0;
      for(let i=0;i<data.length;i++) {
        const t=i/SR, white=noise();
        slow += .12*(white-slow);
        low += .19*(slow-low);
        fast += .73*(white-fast);
        const body = fn(t,t*freq,slow-low,fast-slow,white-last);
        data[i]=body*Math.min(1,i/10,(data.length-i)/330);
        last=white;
      }
      samples[name] = {data,root};
    }
    make('kick',60,.54,(t,p,n,h) => {
      const x=TAU*(49*t+1.9*(1-exp(-39*t))+.4*(1-exp(-300*t)));
      return .82*Math.tanh(1.6*(s(x)+.23*s(2*x))*exp(-9*t))+.24*h*exp(-260*t);
    });
    make('drum',60,.85,(t,p,n,h) => {
      const x=TAU*(106*t+.55*(1-exp(-65*t)));
      const skin=s(x)+.53*s(1.51*x)*exp(-4*t)+.45*s(2.19*x)*exp(-6*t)+.27*s(3.12*x)*exp(-14*t);
      return .88*Math.tanh(skin*exp(-7*t)*1.45)+(1.1*n+.32*h+.52*s(5.83*x))*exp(-92*t);
    });
    make('snare',60,.44,(t,p,n,h,w) =>
      .53*s(1160*t+1.5*(1-exp(-100*t)))*exp(-23*t)+
      .28*s(2053*t)*exp(-31*t)+(n+h+.14*w)*(.87*exp(-15*t)+.49*exp(-73*t)));
    make('clap',60,.48,(t,p,n,h) => {
      const hits = t<.032 ? exp(-206*(t%.011)) : .63*exp(-14*(t-.032));
      return (1.9*n+.72*h)*hits;
    });
    make('tick',60,.22,(t,p,n,h) => {
      const x=TAU*1030*t;
      return .8*(s(x)+.52*s(1.65*x)+.18*s(2.48*x))*exp(-35*t)+h*.6*exp(-145*t);
    });
    make('hat',60,.33,(t,p,n,h,w) =>
      (w*.44+h*.54+.16*s(t*36119)+.11*s(t*42633))*exp(-13*t));
    make('crash',60,1.75,(t,p,n,h,w) =>
      (.29*w+.6*h+.4*n+.1*s(12249*t)*s(6246*t)+.12*s(27611*t)*s(35297*t))*
      (1-exp(-170*t))*exp(-2.65*t));
    make('bass',38,1.55,(t,x,n,h) => {
      x+=.26*(1-exp(-55*t));
      return Math.tanh((s(x)+.55*s(2*x)*exp(-2*t)+.32*s(3*x)+.16*s(5*x)*exp(-9*t)+
        .12*s(7*x)*exp(-15*t))*1.25)*(1-exp(-500*t))*exp(-1.2*t)+.32*(n+.25*h)*exp(-100*t);
    });
    make('koto',65,2.2,(t,x,n,h) => {
      x+=.86*(1-exp(-44*t));
      return .73*(s(x)+.53*s(x*2.002)*exp(-3*t)-.32*s(x*3.007)*exp(-4*t)+
        .29*s(x*5.028)*exp(-8*t)+.2*s(x*7.089)*exp(-15*t))*exp(-2.3*t)+
        .25*(h+2*n)*exp(-128*t);
    });
    make('shamisen',67,1.45,(t,x,n,h) => {
      x+=.75*(1-exp(-48*t))+.45*s(32*t)*Math.min(t*2,1);
      const buzz=.29*s(4.01*x)+.22*s(6.02*x)-.18*s(7.05*x)+.13*s(9.08*x);
      return .68*(s(x)-.7*s(2*x)+.48*s(3.001*x)*exp(-3*t)+buzz*exp(-11*t))*exp(-3.15*t)
        +(.38*h+1.5*n)*exp(-80*t)+.09*h*exp(-14*t);
    });
    make('flute',72,2.45,(t,x,n,h) => {
      x+=.88*exp(-46*t)+.56*s(34*t)*Math.min(t*4,1);
      const breath = .21*n+.025*h;
      return (s(x)+.24*s(2*x)+.1*s(3*x)+.048*s(4*x)+breath)*
        (.74+.033*s(34*t))*(1-exp(-83*t))+.64*n*exp(-46*t);
    });
    make('brass',65,2,(t,x,n) => {
      const bloom=1-exp(-55*t);
      x-=1.45*bloom-.22*s(31*t)*Math.min(t*4,1);
      return .62*bloom*(s(x)+bloom*(.68*s(2*x)+.47*s(3*x)+.26*s(4*x)+
        .15*s(5*x)+.14*s(6*x)+.06*s(8*x))*exp(-2*t)+.05*n)*exp(-.68*t);
    });
    make('keys',60,2.7,(t,x) => {
      const tine=s(7.01*x)*.22*exp(-8*t);
      return .81*(s(x+tine)+.35*s(x*2.002)*exp(-2.1*t)+.13*s(x*3.008)*exp(-3*t))*
        exp(-1.36*t)*(1-exp(-300*t));
    });
    make('mallet',67,1.6,(t,x,n) =>
      .91*s(x)*exp(-4.7*t)+.43*s(x*4.02)*exp(-19*t)+.26*s(x*8.65)*exp(-53*t)+.52*n*exp(-90*t));
    make('strings',62,3.8,(t,x) => {
      const a=x*1.003+.23*s(32*t), b=x*.997+.15*s(26*t);
      return .35*(s(a)+s(b)+.55*(s(2*a)+s(2*b))+.36*s(3*x)+.29*s(4*a)+.2*s(5*b)+.12*s(7*a))*
        (1-exp(-10*t))*(.96+.04*s(19*t));
    });
    make('neon',69,2.2,(t,x) => {
      const a=x*.995,b=x*1.005;
      return .45*(s(x)+.62*(s(a)+s(b))+.44*(s(2*a)+s(2*b))+.32*s(3*x)+
        .23*s(4*a)+.16*s(5*b)+.12*s(7*x))*(1-exp(-320*t))*(.67+.33*exp(-10*t));
    });
    // A sustained bamboo reed keeps sounding to the end of a whole note,
    // including the high melody at practice speed.
    make('reed',76,5.6,(t,x,n,h) => {
      x+=.94*exp(-53*t)+.31*s(31*t)*Math.min(1,t*3.1);
      const air=.25*n+.02*h;
      return (.61*(s(x)+.37*s(2*x)+.17*s(3*x)+.06*s(5*x))+air)*
        (1-exp(-83*t))*(.68+.30*exp(-2*t)+.021*s(31*t))+.52*n*exp(-50*t);
    });
    make('bell',74,1.64,(t,x,n,h) =>
      .49*(s(x)+.58*s(2.05*x)+.37*s(3.19*x)+.18*s(4.38*x))*exp(-3.3*t)
      +.23*s(5.71*x)*exp(-11*t)+.68*h*exp(-128*t));
    // Short, resonant edge of a wooden clapper. Its treble survives phone speakers.
    make('edge',60,.13,(t,x,n,h) => {
      const y=TAU*1575*t+.37*(1-exp(-144*t));
      return (.76*s(y)+.35*s(1.66*y)+.26*s(2.35*y))*exp(-43*t)+.42*h*exp(-126*t);
    });
  }
  // Lead parts read left to right in eighths. A–G are in octave four,
  // a–g an octave up. A dash ties, a dot leaves space and two letters
  // in a slot are sixteenths. Parts share a movable C / A minor pitch set.
  const pitch = {C:60,D:62,E:64,F:65,G:67,A:69,B:71,c:72,d:74,e:76,f:77,g:79,a:81,b:83};
  const chords = {
    C:[36,55,60,64,67], D:[38,57,60,65,69], E:[40,55,59,62,67],
    F:[41,57,60,64,69], G:[43,55,59,62,67], A:[33,55,60,64,69],
    S:[40,56,59,62,68], T:[36,58,60,64,67]
  };
  const scores = [
    {
      shift:2, chords:'CFAGCFGCAEFGCFGC',
      voices:['shamisen','flute','shamisen','flute'],
      lead:[
        'E G A - G . E D','F - A c A - G .','E G A - c A G E','D - . D E G A G',
        'e - d c G . E G','A - c d c A G .','D G A B d - B G','c - - . G A c d',
        'e . e d c - A c','B - G E G - . G','A c d - c A G F','G . B . d e d B',
        'E G A c d . c G','A - c d e - d c','d . G A B d e d','c - . G c - - .'
      ]
    },
    {
      shift:-5, chords:'FGEADGCTFEDGFGCC',
      voices:['flute','koto','flute','flute'],
      lead:[
        'c - A . c d e -','d - . G A B d .','B - G . B c d -','c - . E A . G E',
        'F A c - . A c d','B - . G d - B G','E G c . e - d c','G - - . . G A c',
        'e - . e d c A .','G - B d . B G .','F . A c d - c A','B . d . g - d B',
        'c - A . c d e -','d . G A B d g .','e - d c G . A G','c - - . . . G c'
      ]
    },
    {
      shift:0, chords:'CADGCAFGEADGCAGC',
      voices:['mallet','brass','keys','mallet'],
      lead:[
        'G E . G c - G E','A c A G . E G A','F A . F A c d A','B G . B d . B G',
        'E G . G c . e d','c A c . E G A c','A F A c . A G F','G . B d . d B G',
        'B d e . d B G B','c e c A . c A G','A d . f e d c A','G . G A B . d B',
        'G E . G c - G E','A c A G . E G A','B d . B G A B d','c G E G c - - .'
      ]
    },
    {
      shift:0, chords:'AFCGAFCGDAFGAFGS',
      voices:['neon','shamisen','neon','neon'],
      lead:[
        '. A . c - E G A','. A . c - A G F','. G . c - G c e','. d . B - G A G',
        '. A c e . c A G','. F A c - A . G','. E G c . e . d','. d B G . D . G',
        'F - . A - c . d','e - . c - A . G','A . c . d . e c','d . B . G A B G',
        '. A . c - e c A','. F . A - c d e','. d . B . G A B','e - B . E - . .'
      ]
    },
    {
      shift:4, chords:'FGEAFGCTAGFGFGCC',
      voices:['brass','shamisen','flute','brass'],
      lead:[
        'A A c - A F G A','B . d - G A B d','e - d B G . E G','A . c e c - G E',
        'F A c d c A . F','G B d e d . B G','c . G A c . d e','G . G A c . e .',
        'e - e d c . A c','d - d c B . G B','c A c d e . f e','d . . G A B c d',
        'A A c - A F G A','B . d - G A B d','e d c G A c d e','c - G . c - - .'
      ]
    }
  ];

  // A shared sample bank and five stereo positions. Native playback avoids
  // mixing on the animation thread and keeps the beat steady during effects.
  const banks=new WeakMap();
  function sampler(ctx,output) {
    build();
    if(!banks.has(ctx)) {
      const bank={};
      for(const name of Object.keys(samples)) {
        const data=samples[name].data;
        const buffer=ctx.createBuffer(1,data.length,SR);
        buffer.getChannelData(0).set(data);
        bank[name]=buffer;
      }
      banks.set(ctx,bank);
    }
    const bank=banks.get(ctx);
    const dry=ctx.createGain();
    dry.gain.value=.71;
    dry.connect(output);
    // Short, damped room reflections. No feedback loop to keep alive.
    const tone=ctx.createBiquadFilter();
    tone.type='lowpass';
    tone.frequency.value=4100;
    tone.Q.value=-3;
    dry.connect(tone);
    function place(input,output,pan) {
      if(!ctx.createStereoPanner) { input.connect(output); return; }
      const stereo=ctx.createStereoPanner();
      stereo.pan.value=pan;
      input.connect(stereo);
      stereo.connect(output);
    }
    for(const [duration,amount,pan] of [[.031,.101,-.78],[.047,.094,.72],[.089,.073,-.28],[.143,.055,.44]]) {
      const echo=ctx.createDelay(.19);
      echo.delayTime.value=duration;
      tone.connect(echo);
      const send=ctx.createGain();
      send.gain.value=amount;
      echo.connect(send);
      place(send,output,pan);
    }
    const channels=[-.58,-.29,0,.29,.58].map(pan=>{
      const node=ctx.createGain();
      place(node,dry,pan);
      return node;
    });
    return function player(when) {
      return function put(name,at,note,gain,length,pan=0,release=.032) {
        const sample=bank[name];
        const speed=2**((note-samples[name].root)/12);
        const start=when+at;
        const end=start+Math.min(length,sample.duration/speed);
        if(end<=ctx.currentTime) return;
        const source=ctx.createBufferSource();
        source.buffer=sample;
        source.playbackRate.value=speed;
        const volume=ctx.createGain();
        volume.gain.value=gain;
        volume.gain.setValueAtTime(gain,Math.max(start,end-release));
        volume.gain.linearRampToValueAtTime(0,end);
        source.connect(volume);
        volume.connect(channels[2+Math.round(pan/.29)]);
        source.start(start);
        source.stop(end);
      };
    };
  }

  // Bass riff positions on the eighth-note grid. O octave, F fifth,
  // A approach from below, R root. Each route gets a different groove.
  const bassLines=[
    [[0,'R',1.55],[2,'F',.85],[3,'O',.72],[4,'R',1.5],[6,'F',.8],[7,'A',.62]],
    [[0,'R',2.35],[3,'O',.65],[4,'F',1.6],[6,'O',.59],[7,'A',.63]],
    [[0,'R',1.15],[1.5,'O',.4],[2,'F',.68],[3,'R',1.3],[5,'O',.7],[6,'F',.84],[7,'A',.62]],
    [[0,'R',.66],[1,'O',.8],[2,'R',.64],[3,'O',.85],[4,'R',.62],[5,'F',.79],[6,'R',.64],[7,'O',.8]],
    [[0,'R',.77],[1,'R',.72],[2,'O',.75],[3,'F',.7],[4,'R',1.48],[6,'R',.72],[7,'A',.72]]
  ];
  const comps=[[1,3,5,7],[0,3,5],[1,2.5,5,6.5],[1,3,5,7],[0,1,3,4,6,7]];
  const arpOrders=[[1,3,2,4,1,2,3,4],[1,3,4,3,2,4,3,2],[4,3,2,1,3,2,1,3],[1,3,4,3,2,3,4,3],[1,2,3,4,3,2,3,4]];
  const leadGain={flute:.173,shamisen:.225,mallet:.245,brass:.191,keys:.19,neon:.178,koto:.228};
  // The count-in and the music use the same centre-panned sound.
  // A player's own response is lower, so a late tap never repeats the cue.
  function cue(put,at,down,strong,countIn=false) {
    const gain=(countIn?1.26:1)*(strong?1.08:1);
    put('tick',at,down?56:58,.150*gain,.092,0,.012);
    put('edge',at,down?60:61,.106*gain,.075,0,.012);
    put('drum',at,down?63:66,(countIn?.152:.081)*gain,.165,0,.022);
  }
  function render(play,level,beat,index,pattern,tiles) {
    const score=scores[level], key=score.shift, step=beat/2;
    const phrase=index>>2, bar=index%4;
    const finale=phrase===3, drop=phrase===2&&bar<2;
    const minor=level===3;
    // Keep the original melodies and harmony, but step back on rests.
    // A quiet low kick keeps time. High claps/fills must not suggest an attack.
    function put(name,at,note,gain,...tail){
      const q=Math.min(7,Math.max(0,Math.floor(at/step+.055)));
      const code=tiles[index*4+(q>>1)]?.code;
      const rest=code==='R'||(code==='O'&&q%2===0);
      if(rest){
        if(['hat','snare','clap','crash','drum'].includes(name))return;
        gain*=name==='strings'?.82:name==='bass'||name==='kick'?.46:.33;
      }else if(pattern[q]!== 'x'){
        gain*=name==='drum'||name==='snare'?.48:name==='hat'?.63:.79;
      }else if(name!=='strings')gain*=.91;
      play(name,at,note,gain,...tail);
    }
    const chord=chords[score.chords[index]];
    const root=chord[0]+key+(chord[0]+key<32?12:0);
    const hit=(name,t,g,offset=0,pan=0,duration=1.7) =>
      put(name,t*step,60+offset,g,duration,pan,.012);
    function stack(name,t,duration,g,up=0,wide=.58) {
      for(let j=1;j<=4;j++) {
        const note=chord[j]+key+up;
        put(name,t*step+.006*j,note+(j%2?.026:-.026),g,duration*step,
          (j%2===0?wide:-wide),Math.min(.13,duration*step*.35));
      }
    }
    // Rhythm section. The breakdown thins out without losing the pulse.
    if(bar===0 && !drop) hit('crash',0,finale?.117:.082,-1,.44);
    for(let i=0;i<8;i++) {
      const down=i%2===0, back=i===2||i===6;
      const accent=i===0||i===4;
      const guided=pattern[i]==='x';
      if(guided)cue(play,i*step,down,i===0);
      if(down) {
        hit('kick',i,(accent?.285:level===3?.25:.18)*(drop?.79:1),level===1?1:0);
        if(back) {
          const weight=drop?.62:1;
          hit(level===1?'clap':'snare',i,.205*weight,level===2?3:0,-.08);
          if(phrase>0||level===3) hit('clap',i+.03,.137*weight,2,.32);
        }
      }
      if(!drop||down) {
        const off=level===3&&!down;
        hit('hat',i,(down?.044:off?.082:.067)*(finale?1.16:1),down?1:-1,
          down?.24:-.31,off?.17:down?.054:.077);
      }
      if((level===2||finale)&&!down) hit('hat',i+.5,.036,3,.51,.043);
    }
    if(!drop) {
      if(level===2||level===4) hit('kick',3,.194,2);
      if((bar===1||bar===3)&&level!==1) hit('kick',6.99,.155,1);
      if(level===0||level===4) {
        hit('drum',0,.146,-4,-.33);
        hit('drum',3,.089,1,.27);
        hit('drum',4,.14,-5,.23);
      }
    }
    if(bar===3) {
      const patternFill=finale?[5,5.5,6,6.5,7,7.5]:[5,6,7,7.5];
      patternFill.forEach((t,j)=>{
        hit(level===3&&j%2?'snare':'drum',t,.118+.015*j,5-j*2,j%2?.31:-.26);
        if(j===1||j===3) hit('hat',t,.065,-4,.43,.17);
      });
    }
    const next=chords[score.chords[index+1]||(minor?'A':'C')][0]+key;
    const approach=next+(next<32?12:0)-1;
    const bass={O:root+12,F:root+7,A:approach,R:root};
    if(drop) {
      put('bass',0,root,.196,beat*1.48);
      put('bass',beat*2,root+7,.158,beat*1.2);
    } else {
      bassLines[level].forEach(([i,n,d])=>{
        if(bar===3 && i>6 && n!=='A') return;
        put('bass',i*step,bass[n],(i%2?.148:.199)*(level===1?.92:1),d*step,0,.041);
      });
    }

    if(level===1||minor||phrase>0) stack('strings',0,8.4,drop?.062:finale?.052:.038);
    // The keyboard and brass answer the lead on the less accented beats.
    if(!drop) {
      const instrument=['brass','keys','keys','neon','brass'][level];
      comps[level].forEach((i,j)=>{
        if(bar===3 && i>5) return;
        const held=level===1||level===2;
        stack(instrument,i,held?1.62:.59,(held?.052:.043)*(j%2?.86:1),0,.46);
      });
    }
    if(phrase>0||level===1||level===3) {
      const pluck=['koto','koto','mallet','keys','shamisen'][level];
      arpOrders[level].forEach((j,i)=>{
        if(phrase===0 && i%2 && level!==3) return;
        const note=chord[j]+key+(i>3&&phrase===2?12:0);
        put(pluck,i*step+.009,note,(i%2?.066:.051)*(drop?1.37:1),
          step*1.85,i%2?-.52:.51,.066);
        if(minor && finale) put('keys',(i+.5)*step,note+12,.033,step*.51,.51);
      });
    }

    const voice=score.voices[phrase];
    const notes=score.lead[index].split(' ');
    notes.forEach((token,i)=>{
      if(token==='.'||token==='-') return;
      let ties=0;
      while(notes[i+1+ties]==='-') ties++;
      [...token].forEach((letter,part)=>{
        const t=(i+part/token.length)*step;
        const n=pitch[letter]+key;
        const gate=voice==='koto'||voice==='shamisen'||voice==='mallet'?1.24:.927;
        const length=step*(gate/token.length+(part===token.length-1?ties:0));
        const gain=leadGain[voice]*(i%2?.88:1)*(part?.83:1);
        put(voice,t,n,gain,length,-.063,Math.min(.084,length*.26));
        // A quiet answering reflection for depth, separate from the guide.
        put(voice,t+step*1.5,n-.07,gain*.134,length,.53,.102);
        if(finale||level===4&&phrase===0) {
          const second=voice==='flute'?'shamisen':voice==='brass'?'flute':'brass';
          put(second,t+.013,n+(n>69?-12:0)+.048,gain*.43,length,.25,.066);
        }
        if(finale && i%2===0) put('koto',t,n+12,.061,step*1.23,-.32,.084);
      });
    });

  }
  // A compact part book. Every character is ONE note to play, in order.
  // Its position and duration come from the same chart as the player sees.
  // The five nulls use the original tunes with their own accompaniment.
  const originals=[0,1,2,null,3,null,null,4];
  const themes=[
    // Lantern Lane: an opening call, echoed by the procession.
    'EGAG FAGF EGAc BGDE EGce dcAF GABd cGEG AcAG BGEG Acdc BGAB EGAG FAcA GBdB cGEc',
    null,
    'cGBd cAGF EcAG BdBG cGed cAcd gdBG EcGc edcA GBdB fedc dBGA cGBd cAcd dBGA GEcc',
    // Sakura Crossing: answer the flute across the empty beats.
    'AcAG BdG GBAG EAc dAF GdB cGEG cGA cAF GBed dAF GAB AcAG BdB cGE EGc',
    null,
    'cA BdG BG AcE FAc dB cG EGc fdc BG Ad GAB cA BG EG cGEc',
    // Koi Canal: the mallet line ripples in both directions.
    'GEGc AcAGE FAdA GBdBG EcGAG AcdcA FGAcd dBGAB edBdBG AcEA dAFGAd BGDB cGAGcE Acdc GBdBGD ECGec',
    null,
    'GEGAcG AcAGAcB FAdcAF GABdBAG EcdeGcA cAGAE FGAcdAF GdBAGB edBGAB cAGEA dAFAG GBdedBAG EcGEGAG AcEAG GABdgdBG cGEGc',
    // Moonlit Lake: one breath per half or whole note.
    'Ac AF EGA BG EAe dAF Acd BG AFG EGB AcA GBD FA FGc dBG Ec',
    'ce c EG d ecA FAd cA G FAc B EcA d dAF EGA Bd c',
    'Acde fedcA GB d cA FA FAcA B cded BGAB cAE GBdg f Acedc BAG Ec',
    // Neon Express: the x is G sharp, the leading tone to A minor.
    'AEAc AFAG EGcG dBAG AcEA FAcA GEGA dBGD FAcd AcAG AFcA GABd ecAG AFcd BGAB ExBE',
    null,
    'AcEG cAFAGc EGceG dBG AcEA FAcAF EcGAG GBdBG AdcF EAcA FAcAcA GBdB AcEGA AcAGF GBdB EBxBE',
    // Bamboo Grove: repeated syncopated calls and an octave reply.
    'CEGEG FAcA DAFDA GBdG EGcGE EAceA FAGF GdBAG FAdcA GBedB cEAc BGdBG FAdAF AFcAG BGdBG cGEc',
    'EGcGE AcAcd AFdcA GBdBAG EGcAGc EAcAGc FAcA GBdBGD AdAFG BGeBAG AcEcAG GBdBG FAdcAF AcdA BGdBG EGCEc',
    'GEGceG AFcAc dAFGAd GABdBG EGcG EAcAGc AFGAc dBGABdB FdcAF GBedBG AcEA GBdgBG FAdcAFd fedcAG GBdBAG cGEGc',
    // Sunset Bay: a long note and a quick answer on the last eighth.
    'FAcA GEGc BdBG AcAG FAcA GECE BGEG AcEc FAdA BGDG EGBe cGAG AcAG GBdB EGEc GEcc',
    'AcAG EGGc BGdB AcEG AcAGF EGcAG EGB AcEc dAF BGd GBBd cGAG AcAc dBG EGcGA cGEc',
    'cAFGAc EGEGc BgdB AcEA FAcAG EGcGE GBG Acec dAFAG BGdBG EBed cGAGc FAcA dBGABd GGcGc cGEc',
    // Firework Summit: call the parade back for a final chorus.
    'FAcA GdB EGABdB AcAGAE FAcA BGd cGAGEG cG AcAGc BGd AcAFG dBG Aced GBdBG EGcGAE cGEGc',
    null,
    'AcAdcA GBdBG EGBdB AcE FAcAG GBdBG EGcGA cGAGE AcEAc BGdBG A GBdBAG AcAGAc GBdBG EGAcgedG cGEGc'
  ].map(song=>song&&song.split(' '));
  const routes=[
    // Each row begins with its transposition, in semitones.
    [2, 'CFAGCFGCAEFGCFGC', 'shamisen flute koto flute', 'x...x...', '...x..x.'],
    [-5,'FGEADGCTFEDGFGCC', 'flute koto flute keys',     'x.......', '....x...'],
    [0, 'CADGCAFGEADGCAGC', 'mallet keys koto mallet',   'x...x...', '..x..x..'],
    [-2,'AFCGADFGFEAGDFGC', 'reed flute reed flute',     'x.......', '....x...'],
    [0, 'AFCGAFCGDAFGAFGS', 'neon koto keys neon',       'x...x...', '.x...x..'],
    [3, 'CFDGCAFGDEAGDFGC', 'koto reed mallet shamisen','x...x...', '.x...x.x'],
    [-3,'FCGAFCEADGECFGCC', 'flute keys koto brass',     'x...x...', '...x...x'],
    [4, 'FGEAFGCTAGFGFGCC', 'brass shamisen flute brass','x.x.x...', '...x..xx']
  ].map(([shift,harmony,voices,kicks,pickups])=>({shift,harmony,voices:voices.split(' '),kicks,pickups}));
  function arrange(put,track,beat,index,pattern) {
    const group=Math.floor(track/3), tier=track%3;
    const tiles=window.Rhythm?.levels[track]?.tiles||[];
    if(index!==16&&tier===1&&originals[group]!==null){
      render(put,originals[group],beat,index,pattern,tiles);
      return;
    }
    const {shift,harmony,voices,kicks,pickups}=routes[group];
    const phrase=index>>2, bar=index%4, step=beat/2;
    const finale=phrase===3, quiet=phrase===2&&bar<2, fast=tier===2;
    const end=index===16, minor=group===4;
    const harmonyId=end?(minor?'A':'C'):harmony[index];
    const chord=chords[harmonyId];
    const root=chord[0]+shift+(chord[0]+shift<31?12:0);
    const hit=(name,t,g,offset=0,pan=0,duration=1.7)=>
      put(name,t*step,60+offset,g,duration,pan,.012);
    function comp(name,i,len,gain,omit=0) {
      for(let j=1;j<=4;j++) {
        if(j===omit) continue;
        put(name,i*step+.004*j,chord[j]+shift,gain,len*step,j%2?.44:-.43,Math.min(.16,len*step*.31));
      }
    }
    if(end) {
      hit('kick',0,.28); hit('drum',0,.21,-2); hit('crash',0,.108,0,.28);
      put('bass',0,root,.215,1.76*beat,0,.26);
      comp('strings',0,5.2,.065);
      comp(group===3?'keys':'brass',0,2.74,.055);
      const tonic=(minor?69:72)+shift;
      (minor?[57,60,64,69,72,76,81]:[60,64,67,72,76,79,84]).forEach((n,j)=>
        put('koto',j*beat/8,n+shift,.135,beat*1.85,j/6-.5,.24));
      // Finish the ascending run on the next pulse. The result appears three beats after the last bar.
      put('bell',beat,tonic+12,.124,1.5*beat,.22,.21);
      put('keys',beat,tonic,.126,1.62*beat,-.22,.20);
      return;
    }

    // A low pulse continues through silences. The bright tick, answering
    // drum and melody have exactly one attack for each gold note.
    const melody=themes[track][index];
    const voice=voices[(phrase+tier)%4];
    const lead=voice==='reed'?.20:leadGain[voice];
    let played=0;
    const weight=quiet?.70:tier===0?.79:fast?1:.88;
    for(let i=0;i<8;i++){
      const down=i%2===0, back=i===2||i===6, primary=kicks[i]==='x';
      const guided=pattern[i]==='x';
      if(down){
        hit('kick',i,weight*(primary?.252:.137)*(guided?1:.52),group===3?-2:1);
        if(back&&guided)hit(group===6||group===0?'snare':'clap',i,weight*.135,-2,.24,.22);
        if(guided)hit('hat',i,weight*.044,-2,-.44,.063);
      }
      if(!guided)continue;
      cue(put,i*step,down,i===0);
      const letter=melody[played++]||'G';
      const note=(letter==='x'?68:pitch[letter])+shift;
      const code=tiles[4*index+(i>>1)]?.code;
      const slots=code==='W'?8:code==='H'?4:code==='D'?3:code==='Q'||(code==='S'&&!down)?2:1;
      // Carry the middle note of short–long–short through the next beat,
      // just as the reed sustains a dotted quarter, half or whole note.
      const long=slots>=3||(code==='S'&&!down);
      const length=step*(slots-(long?.085:.14));
      const instrument=long?'reed':voice;
      const emphasis=down?(i===0?1.05:1):.94;
      put(instrument,i*step,note,(long?.203:lead)*emphasis,length,-.06,Math.min(.102,length*.24));
      if(long||code==='S'||(fast&&i%2===0)||finale){
        const pluck=group===5?'mallet':group===3?'bell':'koto';
        put(pluck,i*step+.009,note,.088,length+.08,-.46,.049);
      }
      if(fast&&pickups[i]==='x'&&!quiet){
        hit('hat',i,.059,4,.46,.142);
        hit('drum',i,.107,-5,-.34,.18);
      }
      if(finale||fast&&bar===3)
        put(voice==='brass'?'flute':'brass',i*step+.012,note>68?note-12:note,.053,Math.min(beat,length),.49,.073);
      if(bar===0&&played===1&&phrase!==2) hit('crash',i,finale?.089:.056,1,.39);
    }

    // Sustained harmony and an answering bass leave the guide voice clear.
    const lake=group===3;
    comp('strings',0,8.26,quiet?.046:lake?.045:.033);
    const first=pattern.indexOf('x');
    if(first>=0)comp(group===4?'neon':'keys',first,quiet?Math.min(5.65,8-first):3.2,lake?.042:.033,2);
    const bass=(i,n,len,g)=>put('bass',i*step,n,g*weight*(pattern[i]==='x'?1:.56),len*step,0,.075);
    bass(0,root,3.36,.202);
    bass(4,root+(bar===3?0:7),2.85,.166);
    if(!quiet&&tier>0){
      for(const i of [1,2,3,5,6,7]){
        if(pattern[i]!=='x'||pickups[i]!== 'x')continue;
        bass(i,root+(i===7?7:12),.76,.118);
        if(!lake)comp(group===6?'brass':'keys',i,.73,.038,1);
      }
    }
    if((phrase===1||finale)&&!quiet){
      const indices=[[1,3,4,2],[2,4,3,1],[4,2,1,3],[3,2,4,1]][bar];
      indices.forEach((j,k)=>{
        const i=2*k;
        if(pattern[i]!=='x')return;
        put(lake?'keys':'koto',i*step+.01,chord[j]+shift,.060,step*1.87,k%2?-.57:.52,.065);
      });
    }
  }
  window.ParadeMusic=function(ctx,output,level,bpm) {

    const beat=60/bpm, player=sampler(ctx,output);
    return {
      bar(index,when,pattern='........') {
        arrange(player(when),level,beat,index,pattern);
      },
      model(when,position,attack) {
        const put=player(when), down=position%2===0;
        if(down)put('kick',0,position===0?59:57,.085,.19);
        if(attack)cue(put,0,down,position===0);
      },
      tap(when,accent) {
        const put=player(when);
        put('drum',0,accent?57:60,accent?.245:.214,.445);
        put('snare',0,62,.059,.096);
      },
      count(when,accent) {
        const put=player(when);
        cue(put,0,true,accent,true);
        if(accent)put('drum',0,55,.093,.246);
      },
      win(when) {
        const put=player(when), group=Math.floor(level/3), key=routes[group].shift;
        const resolution=group===4?[57,60,64,72,69]:[60,64,67,76,72];
        const dt=beat/6;
        resolution.forEach((n,i)=>{
          put('koto',i*dt,n+key,.16,.894,i*.18-.36);
          put('brass',i*dt,n+key-12,.113,i===4?.5:dt*.88);
        });
        put('crash',4*dt,63,.085,1.1);
        put('drum',4*dt,58,.201,.74);
      }
    };
  };
})();
