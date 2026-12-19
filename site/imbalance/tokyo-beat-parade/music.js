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
    // The big odaiko reverberates longer than the drum the player strikes.
    // Staggering the head and shell modes lets the sound travel on small speakers.
    make('odaiko',60,1.45,(t,x,n,h) => {
      const q = TAU*(66*t+1.6*(1-exp(-31*t))+.24*(1-exp(-205*t)));
      const shell = .61*s(1.52*q)+.44*s(2.15*q)+.21*s(3.36*q);
      return Math.tanh((s(q)+shell*exp(-5*t))*1.1)*exp(-4.4*t)
        + (n*1.8+.31*h+.44*s(5.26*q))*exp(-85*t);
    });
    make('wood',60,.21,(t,x,n,h) => {
      const p=TAU*816*t;
      return .68*(s(p)+.53*s(p*1.45)+.33*s(p*2.26))*exp(-39*t)
        +(.43*h+.73*n)*exp(-145*t);
    });
    make('kane',77,1.78,(t,x,n,h) =>
      .49*(s(x)+.58*s(2.05*x)+.37*s(3.19*x)+.18*s(4.38*x))*exp(-3.3*t)
      +.23*s(5.71*x)*exp(-11*t)+.68*h*exp(-128*t));
    make('glass',76,1.41,(t,x,n) =>
      .66*(s(x)+.54*s(2.006*x)+.39*s(3.993*x)*exp(-8*t))*exp(-3.5*t)
      +(.17*s(5.42*x)+.42*n)*exp(-67*t));
    make('shinobue',75,3.9,(t,x,n,h) => {
      // Breath, a gentle undershoot at the onset and delayed vibrato.
      x+=1.33*exp(-37*t)+.45*s(32*t)*Math.min(1,t*3.7);
      const flute=s(x)+.41*s(2*x)+.24*s(3*x)+.11*s(4*x)+.065*s(5*x);
      return (.54*flute+.25*n+.023*h)*(1-exp(-68*t))*(1+.05*s(32*t))
        +.64*n*exp(-52*t);
    });
    make('fiddle',60,.74,(t,x,n,h) => {
      const bow=.24*s(33*t)+.36*exp(-117*t);
      const a=x*1.004+bow,b=x*.996+bow;
      return .36*(s(a)+s(b)+.66*s(2*a)+.7*s(2*b)+.53*s(3*b)+.43*s(4*a)+
        .31*s(5*b)+.25*s(7*a)+.14*s(8*x)+.26*h+.76*n)*
        (1-exp(-155*t))*exp(-6.5*t);
    });
    make('dragon',60,1.68,(t,x,n,h) => {
      const y=TAU*(42*t+9*(1-exp(-6*t)))+1.24*s(47*t)+.74*s(111*t);
      const throat=Math.tanh(1.9*s(y)+.83*s(y*1.48)+.62*s(y*3.1)+n*2.8);
      return (throat+.39*s(y*2)+.13*h)*(1-exp(-20*t))*exp(-2.8*t);
    });
    make('wind',60,1,(t,x,n,h,w) =>
      (.17*w+.43*h+.92*n+.27*s(TAU*(280*t+730*t*t))*n)*t*t*Math.min(1,(1-t)*35));
    make('paper',60,.36,(t,x,n,h,w) => {
      const tear=exp(-24*t)*(.8+.2*s(209*t));
      return (1.85*n+.78*h+.2*w)*tear + .29*s(TAU*(95*t+.65*(1-exp(-76*t))))*exp(-22*t);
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
      voices:['shamisen','shinobue','koto','shinobue'],
      lead:[
        'E G A - G . E D','F - A c A - G .','E G A - c A G E','D - . D E G A G',
        'e - d c G . E G','A - c d c A G .','D G A B d - B G','c - - . G A c d',
        'e . e d c - A c','B - G E G - . G','A c d - c A G F','G . B . d e d B',
        'E G A c d . c G','A - c d e - d c','d . G A B d e d','c - . G c - - .'
      ]
    },
    {
      shift:-5, chords:'FGEADGCTFEDGFGCC',
      voices:['flute','koto','flute','shinobue'],
      lead:[
        'c - A . c d e -','d - . G A B d .','B - G . B c d -','c - . E A . G E',
        'F A c - . A c d','B - . G d - B G','E G c . e - d c','G - - . . G A c',
        'e - . e d c A .','G - B d . B G .','F . A c d - c A','B . d . g - d B',
        'c - A . c d e -','d . G A B d g .','e - d c G . A G','c - - . . . G c'
      ]
    },
    {
      shift:0, chords:'CADGCAFGEADGCAGC',
      voices:['mallet','shamisen','flute','mallet'],
      lead:[
        'G E . G c - G E','A c A G . E G A','F A . F A c d A','B G . B d . B G',
        'E G . G c . e d','c A c . E G A c','A F A c . A G F','G . B d . d B G',
        'B d e . d B G B','c e c A . c A G','A d . f e d c A','G . G A B . d B',
        'G E . G c - G E','A c A G . E G A','B d . B G A B d','c G E G c - - .'
      ]
    },
    {
      shift:0, chords:'AFCGAFCGDAFGAFGS',
      voices:['neon','shamisen','keys','neon'],
      lead:[
        '. A . c - E G A','. A . c - A G F','. G . c - G c e','. d . B - G A G',
        '. A c e . c A G','. F A c - A . G','. E G c . e . d','. d B G . D . G',
        'F - . A - c . d','e - . c - A . G','A . c . d . e c','d . B . G A B G',
        '. A . c - e c A','. F . A - c d e','. d . B . G A B','e - B . E - . .'
      ]
    },
    {
      shift:4, chords:'FGEAFGCTAGFGFGCC',
      voices:['brass','shamisen','shinobue','brass'],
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
    dry.gain.value=.68;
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
        const now=ctx.currentTime;
        if(end<=now) return;
        const source=ctx.createBufferSource();
        source.buffer=sample;
        source.playbackRate.value=speed;
        const volume=ctx.createGain();
        volume.gain.value=gain;
        volume.gain.setValueAtTime(gain,Math.max(start,end-release));
        volume.gain.linearRampToValueAtTime(0,end);
        source.connect(volume);
        volume.connect(channels[2+Math.round(pan/.29)]);
        source.start(Math.max(start,now), Math.max(0,now-start)*speed);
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
  const arpOrders=[[1,3,2,4,1,2,3,4],[1,3,4,3,2,4,3,2],[4,3,2,1,3,2,1,3],[1,3,4,3,2,3,4,3],[1,2,3,4,3,2,3,4]];
  const leadGain={flute:.171,shinobue:.184,shamisen:.213,mallet:.235,brass:.195,keys:.195,neon:.173,koto:.228};
  const endingChord=level=>level===3?'A':'C';
  const harmony=(level,index)=>chords[scores[level].chords[index]||endingChord(level)];
  const routeTile=(level,beat)=>window.Rhythm?.levels[level]?.tiles[Math.floor(beat)]?.code;
  // All positions in this arrangement are eighth notes. The lead, percussion,
  // bass and player cues share the same AudioContext start time at both speeds.
  function render(play,level,beat,index,pattern) {
    const score=scores[level], key=score.shift, step=beat/2;
    const end=index===16, phrase=index>>2, bar=index%4;
    const finale=phrase===3, drop=phrase===2&&bar<2, climb=phrase===2&&bar>=2;
    const train=level===3, dragon=level===4, blossom=level===1;
    // Give the breakdown space before the chase. The count and guide notes
    // stay at a fixed level so the quieter bars are just as easy to play.
    const dynamic=end?1:drop?.77:climb?(bar===2?.87:.98):finale?1.09:phrase===1?1:.92;
    const put=(name,t,n,g,...shape)=>play(name,t,n,g*(name==='wood'?1:dynamic),...shape);
    const chord=harmony(level,index);
    const root=chord[0]+key+(chord[0]+key<32?12:0);
    const hit=(name,t,g,offset=0,pan=0,duration=1.7) =>
      put(name,t*step,60+offset,g,duration,pan,.012);
    const tone=(name,t,n,g,len,pan=0,release=.067)=>
      put(name,t*step,n+key,g,len*step,pan,Math.min(release,len*step*.38));
    function stack(name,t,duration,g,up=0,wide=.58,spread=.006) {
      for(let j=1;j<=4;j++) {
        const note=chord[j]+key+up;
        put(name,t*step+spread*j,note+(j%2?.026:-.026),g,duration*step,
          (j%2===0?wide:-wide),Math.min(.15,duration*step*.35));
      }
    }
    if(end) {
      hit('kick',0,.24); hit('odaiko',0,.225,-1); hit('crash',0,.136,0,.28);
      put('bass',0,root,.201,1.8*beat,0,.25);
      stack('strings',0,5.19,.068);
      stack('brass',0,2.75,.065);
      const ending=train?[57,60,64,69,72,76,81]:[60,64,67,72,76,79,84];
      ending.forEach((n,j)=>tone('koto',j*.17,n,.108,4.21,j/6-.5,.28));
      tone('kane',1.02,ending[6],.064,4.2,.33,.22);
      return;
    }

    // Keep a quiet pulse under every rest. Only target notes get the same
    // bright woodblock as the count-in. The second eighth answers higher.
    const tile=i=>routeTile(level,index*4+i*.5);
    const guide=i=>pattern[i]==='x'&&tile(i)!=='C';
    const air=i=>tile(i)==='C'||tile(i)==='H';
    if(!bar&&!drop) {
      hit('crash',0,finale?.121:phrase===1?.093:.069,-1,.44);
      if(finale||dragon||level===0) hit('odaiko',0,.153,dragon?-2:1,-.12);
      tone('kane',0,chord[4]+12,finale?.077:.047,3.35,.31);
    }
    if(dragon&&(!bar||index===15)) hit('dragon',0,drop?.108:.066,bar===3?1:-2,-.31);
    for(let i=0;i<8;i++) {
      const down=i%2===0, back=i===2||i===6, accent=i===0||i===4;
      const target=guide(i), under=air(i);
      const weight=under?.35:drop?.64:blossom&&!target?.49:1;
      if(target) {
        hit('wood',i,down?.152:.139,down?-1:3,0,.123);
        hit('drum',i,down?.088:.077,down?5:8,0,.172);
      }
      if(tile(i)==='H'&&down) {
        // A single long breath arches over the koi ride, no second attack.
        tone('shinobue',i,chord[4],.117,3.93,.29,.21);
        tone('strings',i,chord[2]+12,.076,4.08,-.29,.23);
      }
      if(down) {
        const pulse=accent?.259:train?.251:dragon?.208:.176;
        hit('kick',i,pulse*(drop?.75:1)*(under?.69:1),blossom?1:0);
        if(back) {
          hit(blossom?'clap':'snare',i,.164*weight,level===2?3:0,-.08);
          if(phrase>0||train) hit('clap',i+.024,.105*weight,2,.32);
        }
      }
      if(!drop||down) {
        const off=train&&!down;
        hit('hat',i,(down?.035:off?.073:.053)*(finale?1.17:1)*weight,down?1:-1,
          down?.24:-.31,off?.18:down?.054:.078);
      }
      if((level===2||finale)&&!down&&!under) hit('hat',i+.5,.028,3,.51,.043);
    }
    if(!drop) {
      if((level===2||dragon)&&!air(3)) hit('kick',3,.167,2);
      if((bar===1||bar===3)&&!blossom&&!air(7)) hit('kick',7,.137,1);
      if(level===0||dragon) {
        if(bar!==0) hit('drum',0,.129,-4,-.33);
        if(!air(3)) hit('drum',3,.084,1,.27);
        hit('drum',4,.127,-5,.23);
      }
      if(dragon||climb) hit('odaiko',4,climb?.126:.102,-3,.26);
    }
    if(bar===3) {
      // A rising rush and an alternating taiko roll lead into the checkpoint.
      const fill=finale?[5,5.5,6,6.5,7,7.5]:climb?[4,5,6,6.5,7,7.5]:[5,6,7,7.5];
      fill.forEach((t,j)=>{
        if(air(t)||blossom&&!guide(Math.floor(t/2)*2))return;
        hit(train&&j%2?'snare':'drum',t,.069+.014*j,6-j*2,j%2?.38:-.31);
      });
      const swell=Math.min(1,step*(climb||finale?3:2));
      put('wind',8*step-swell,60-12*Math.log2(swell),climb||finale?.147:.101,swell,.27,.025);
    }

    const next=harmony(level,index+1)[0]+key;
    const approach=next+(next<32?12:0)-1;
    const bass={O:root+12,F:root+7,A:approach,R:root};
    if(drop) {
      put('bass',0,root,.169,beat*1.48);
      put('bass',beat*2,root+7,.136,beat*1.2);
    } else {
      bassLines[level].forEach(([i,n,d])=>{
        if(bar===3&&i>6&&n!=='A')return;
        put('bass',i*step,bass[n],(i%2?.131:.179)*(blossom?.92:1)*(air(i)?.73:1),d*step,0,.041);
      });
    }

    // The texture opens out at bars 9–10 and builds across bars 11–12.
    if(blossom||train||phrase>0||dragon) stack('strings',0,8.41,drop?.064:finale?.053:.039);
    if(!drop) {
      if(level===0) {
        // Antiphonal shamisen and short brass answers.
        [1,3,5,7].forEach((i,j)=>{
          if(bar===3&&i>5)return;
          if(phrase>0||j%2)stack('brass',i,.69,.041,0,.46,.004);
          else tone('koto',i,chord[3]+12,.103,1.4,.52);
        });
      } else if(blossom) {
        // Broken koto chords leave room around the flute and the rest cues.
        [0,3,5].forEach((i,j)=>stack('keys',i,j?1.67:2.5,j?.035:.042,0,.58,.012));
      } else if(level===2) {
        [1,2.5,5,6.5].forEach((i,j)=>{
          if(!air(i))stack('keys',i,1.43,j%2?.038:.049);
        });
      } else if(train) {
        [1,3,5,7].forEach(i=>{
          if(!air(i))stack('neon',i,.76,guide(i)?.05:.029,0,.48,.003);
        });
      } else {
        // Interlocking short bows and horns in the chase.
        [0,1,3,4,6,7].forEach(i=>{
          if(air(i))return;
          const strong=i===0||i===4;
          if(strong)stack('brass',i,.97,.049,0,.46,.003);
          else tone('fiddle',i,chord[i===3||i===7?3:2],.126,.87,i>4?.28:-.29);
        });
      }
    }
    if(phrase>0||blossom||train) {
      const pluck=['koto','koto','mallet','keys','shamisen'][level];
      arpOrders[level].forEach((j,i)=>{
        if(air(i)||phrase===0&&i%2&&!train)return;
        const note=chord[j]+(i>3&&phrase===2?12:0);
        tone(pluck,i+.026,note,(i%2?.063:.049)*(drop?1.36:1),1.79,i%2?-.52:.51);
        if(train&&finale)tone('keys',i+.5,note+12,.03,.49,.51);
      });
    }
    if(finale&&(dragon||level===0)) {
      // A high string line answers the returning theme. Bowed notes hold
      // together underneath the much shorter attacks of the festival band.
      const answer=(dragon?[[72,69],[71,74],[76,79],[79,76]]:[[67,64],[69,72],[71,74],[76,72]])[bar];
      answer.forEach((note,j)=>{
        tone('strings',j*4,note,.061,4.23,j?.36:-.37,.16);
        tone('brass',j*4,note-12,.049,3.4,j?-.39:.39,.21);
      });
    }
    if(climb||finale&&dragon) {
      const weight=climb?(bar===2?.54:.84):1;
      for(let i=0;i<8;i++) {
        if(air(i)||bar===3&&i>=6)continue;
        const j=[1,2,3,2,1,3,4,3][i];
        tone('fiddle',i+.5,chord[j]+(i>4?12:0),.092*weight,.71,i%2?.54:-.53);
      }
    }

    const voice=score.voices[phrase];
    const notes=score.lead[index].split(' ');
    notes.forEach((token,i)=>{
      if(token==='.'||token==='-')return;
      let ties=0;
      while(notes[i+1+ties]==='-')ties++;
      [...token].forEach((letter,part)=>{
        const t=(i+part/token.length)*step;
        const n=pitch[letter]+key;
        const gate=['koto','shamisen','mallet'].includes(voice)?1.24:.927;
        const length=step*(gate/token.length+(part===token.length-1?ties:0));
        const gain=leadGain[voice]*(i%2?.97:1.12)*(part?.84:1)*(air(i)?.52:1)*(drop?1.13:1);
        put(voice,t,n,gain,length,-.063,Math.min(.084,length*.26));
        if(!finale&&(!dragon||drop)) put(voice,t+step*1.5,n-.07,gain*.117,length,.53,.102);
        if(finale||dragon&&phrase===0) {
          const second=voice==='flute'||voice==='shinobue'?'shamisen':voice==='brass'?'flute':'brass';
          put(second,t+.013,n+(n>69?-12:0)+.048,gain*.43,length,.25,.066);
        }
        if(finale&&i%2===0)put('koto',t,n+12,.057,step*1.23,-.32,.084);
      });
    });
  }
  window.ParadeMusic=function(ctx,output,level,bpm) {
    const beat=60/bpm, player=sampler(ctx,output), key=scores[level].shift;
    return {
      bar(index,when,pattern='........') {
        render(player(when),level,beat,index,pattern);
      },
      tap(when,accent,action='jump',noteBeat=0) {
        const put=player(when),chord=harmony(level,Math.floor(noteBeat/4));
        // Immediate tactile response, independent of the lookahead for music.
        if(action==='ride') {
          put('drum',0,61,.187,.47);
          [1,2,3,4].forEach((j,i)=>{
            put('koto',i*beat*.074,chord[j]+key+12,.106,beat*1.05,i*.29-.42,.127);
          });
          put('glass',beat*.222,chord[4]+key+12,.068,beat*1.56,.31,.171);
        }else if(action==='smash') {
          put('paper',0,60,.233,.264);
          put('drum',0,57,.198,.593);
          put('snare',.008,61,.139,.17);
          put('kane',.014,chord[4]+key+12,.082,.524,.31,.094);
        }else if(action==='dash') {
          put('wood',0,67,.119,.119);
          put('drum',0,64,.183,.235);
          put('glass',0,chord[3]+key+12,.089,.205,.26,.066);
          put('wind',0,91,.107,.168,-.33,.018);
        }else if(action==='bounce') {
          const second=noteBeat%1>.25;
          put('drum',0,second?67:64,.186,.265);
          put('mallet',0,chord[second?4:2]+key+12,.142,.31,second?.27:-.27,.069);
          put('wood',0,second?66:62,.075,.083);
        }else {
          put('drum',0,accent?59:62,accent?.241:.207,.54);
          put('tick',0,accent?56:59,.091,.084);
          put('snare',0,64,.051,.106);
        }
      },
      count(when,accent) {
        const put=player(when);
        put('wood',0,accent?65:59,.309,.147);
        put('drum',0,accent?60:65,.213,.251);
      },
      checkpoint(when,noteBeat=0) {
        const put=player(when);
        const chord=harmony(level,Math.floor(noteBeat/4));
        const triad=[chord[2]+12,chord[3]+12,chord[4]+12];
        triad.forEach((n,i)=>put('glass',i*beat*.126,n+key,.098,beat*.88,i*.29-.29,.107));
      },
      fall(when) {
        const put=player(when);
        [68,63,55].forEach((n,i)=>put('drum',i*.068,n,.167,.282,i*.22-.22,.09));
        put('paper',.142,53,.108,.266,.27);
      },
      win(when) {
        const put=player(when);
        const ending=level===3?[57,60,64,69,76]:[60,64,67,72,79];
        ending.forEach((n,i)=>{
          put('koto',i*.087,n+key,.161,.894,i*.18-.36);
          put('brass',i*.087,n+key-12,.108,i===4?.5:.096);
          if(i>1)put('glass',i*.087,n+key+12,.069,.74,i*.18-.36);
        });
        put('crash',.348,63,.094,1.1);
        put('odaiko',.348,60,.213,.951);
      }
    };
  };
})();
