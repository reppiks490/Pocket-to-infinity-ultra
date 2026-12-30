// Original atlas plates. All geometry is local, reproducible and free of remote assets.
function illustrate(item = {}) {
  const id = 'ptiPlate' + (illustrate.serial = (illustrate.serial || 0) + 1) + '-';
  const ink = /^#[\da-f]{6}$/i.test(item.color) ? item.color : '#70eaff';
  const lavender = '#b7a1ff', pale = '#effcff', amber = '#ffd18c', cyan = '#73eeff';
  const seedText = [item.id, item.kind, item.name].join('|');
  let seed = 12345;
  for (const c of seedText) seed = Math.imul(seed ^ c.charCodeAt(0), 16777619);
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  const {cos, sin, PI} = Math, round = n => Math.round(n*10) / 10;
  const phase = random() * 2 * PI;
  const ring = (r,t,z=1) => [round(r*cos(t)),round(r*sin(t)*z)];
  const loop = (n,fn) => Array.from({length:n},(_,i)=>fn(i)).join('');
  const ref = name => 'url(#' + id + name + ')';
  const group = (content, attrs='') => '<g '+attrs+'>'+content+'</g>';
  const at = (x,y,content,attrs='') => group(content,'transform="translate('+x+' '+y+')" '+attrs);
  const turn = (r,content) => group(content,'transform="rotate('+round(r)+')"');
  const path = (d,stroke=ink,width=1,opacity=1,fill='none',attrs='') =>
    `<path d="${d}" stroke="${stroke}" stroke-width="${width}" fill="${fill}" opacity="${opacity}" ${attrs}/>`;
  const line = (a,b,...rest)=>path('M'+a+'L'+b,...rest);
  const ellipse = (x,y,rx,ry,color=ink,opacity=1,fill='none',attrs='') =>
    `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" stroke="${color}" opacity="${opacity}" fill="${fill}" ${attrs}/>`;
  const dot = (x,y,r,color=pale,opacity=1,attrs='') => ellipse(x,y,r,r,'none',opacity,color,attrs);
  const frame = (x,y,w,h,r=8,fill=ref('glass'),stroke=ink,attrs='') =>
    `<rect x="${x}" y="${y}" rx="${r}" width="${w}" height="${h}" fill="${fill}" stroke="${stroke}" ${attrs}/>`;
  const flare = (x,y,r=6,color=ink) => at(x,y,
    dot(0,0,r*3.8,ref('aura'),.86) + dot(0,0,r,color,.28) + dot(0,0,r*.52,pale));
  const gem = (x,y,r) => dot(x,y,r+1,pale,.4) + dot(x,y,r,ref('pearl')) +
    dot(round(x-r*.33),round(y-r*.43),r*.14,pale,.96);
  const shine = (d,color=ink) => path(d,color,5,.25,'none','filter="'+ref('blur')+'"') + path(d,color,1.7);
  const motion = (name,content) => group(content,'class="pi-'+name+'"');
  const rotate = content => motion('orbit',content);
  const pulse = content => motion('pulse',content);
  const sweep = d => path(d,pale,2.2,.94,'none','class="pi-stream" pathLength="100" stroke-dasharray="6 94"');
  function gradient(name,colors,radial=false,attrs='') {
    const tag=radial?'radialGradient':'linearGradient';
    return '<'+tag+' id="'+id+name+'" '+attrs+'>'+colors.map(([c,o=1],i)=>
      `<stop offset="${i/(colors.length-1)}" stop-color="${c}" stop-opacity="${o}"/>`).join('')+'</'+tag+'>';
  }
  const defs = '<defs>' +
    gradient('aura', [[ink,.98],[ink,.33],[ink,.07],[ink,0]],true) +
    gradient('pearl', [[pale],[ink],['#5940ae'],['#100d36']],true,'cx="28%" cy="24%" r="82%"') +
    gradient('planet', [[pale],[cyan],[ink],['#554cc0'],['#241750'],['#090e24']],true,'cx="20%" cy="14%" r="78%"') +
    gradient('edge', [['#090828',.1],['#090828',0],['#18123b',0],['#11112d',.28],[ink,.53]],true) +
    gradient('glass', [[ink,.55],['#5d51d6',.47],['#110e36',.92]],false,'x1="0" y1="0" x2=".55" y2="1"') +
    gradient('light', [[pale],[ink],[lavender]],false,'x1="0" y1="0" x2=".8" y2="1"') +
    gradient('under', [[ink,.42],['#7667fe',.16],['#322373',0]],false,'x1="0" y1="0" x2="0" y2="1"') +
    `<clipPath id="${id}disc"><circle r="112"/></clipPath><filter id="${id}blur" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3"/></filter></defs>`;
  let art, alt;
  const title = String(item.name || '').toLowerCase();
  let subject = item.topic;
  if (/neuralgcm|weather|geo(pandas|spatial)|climate|earthquake/.test(title)) subject = 'Science';
  else if (/mujoco|cadquery|mesh|blender|trellis|physicsnemo|dolfinx|3d model/.test(title)) subject = 'Engineering';
  else if (/speaker|whisper|transcrib|audio|text.to.speech/.test(title)) subject = 'Audio';
  else if (/lean(dojo|copilot)|math|proof|geometry|sympy|prover/.test(title)) subject = 'Mathematics';
  else if (/video|framepack|remotion|image generation|comfyui/.test(title)) subject = 'Visual media';
  else if (/forecast|regression|timeseries|moving_average/.test(title)) subject='Business';
  else if (/agent|ruflo|orchestrat|workflow|noca|ultrawork/.test(title)) subject='Agents';
  switch(subject) {
    case 'Science': {
      if (/molecul|chem|rdkit|openmm|atom|deepmd/.test(title)) {
        alt = 'Molecular graph with highlighted bonds and atoms';
        const atoms = Array.from({length:6},(_,i)=>ring(74,phase+i*PI/3));
        art = motion('float', atoms.map((p,i)=>{
          const q=atoms[(i+1)%6], r=ring(130,phase+i*PI/3);
          return line(p,q,lavender,6,.6)+line(p,q,pale,2)+line(p,r,ink,3)+gem(...r,10+random()*7)+gem(...p,17);
        }).join('')+pulse(flare(0,0,19)));
      } else if (/astro|cosm|orbit|space|planet|stellar/.test(title)) {
        alt = 'Orbit calculations around a luminous star';
        art = turn(-24,loop(4,i=>{
          const r=49+i*41, orb = ring(r,phase+i*1.9,.52);
          return ellipse(0,0,r,r*.52,ink,.6)+gem(...orb,i===2?17:7);
        }))+pulse(dot(0,0,108,ref('aura')))+gem(0,0,29);
      } else {
        alt='Atmospheric circulation and pressure bands across a rotating globe';
        const bands=loop(33,i=>{
          const y=i*8-128;
          const d='M-153 '+y+loop(34,j=>{
            const x=j*9-144, v=y+12*sin(.045*x+.054*y+phase)+5*cos(.086*x-.031*y)+10*sin(y*.052+phase);
            return 'L'+x+' '+round(v);
          });
          return path(d,i%4?cyan:pale,random()*3+.45,.36+random()*.45)+
            (i%4?'':sweep(d));
        });
        const spiral = (x,y,r) => at(x,y,loop(3,i=>path('M0 0'+loop(69,j=>'L'+ring(j*r/69,i*2.094+j*.16,.72)),pale,1.5,.64)));
        const lines = loop(11,i=>ellipse(0,0,round(112*sin((i+1)*PI/22)),112,pale,.18)) +
          loop(11,i=>ellipse(0,(i-5)*19,round(Math.sqrt(112*112-((i-5)*19)**2)),round(8*cos(i*.23)+11),pale,.12));
        const trail='M-191 4C-167 67 185 67 191 4';
        art=turn(-18,ellipse(0,0,191,50,lavender,.6)+dot(0,0,121,ink,.36,'filter="'+ref('blur')+'"')+
          dot(0,0,112,ref('planet'))+group(rotate(bands+spiral(47,-28,29)+spiral(-64,32,24))+lines,'clip-path="'+ref('disc')+'"')+
          dot(0,0,112,ref('edge'))+ellipse(0,0,112,112,pale,.75)+
          path(trail,'#101230',6,.9)+shine(trail,amber)+sweep(trail)+flare(137,34,7,amber));
      }
      break;
    }
    case 'Mathematics': {
      alt='A geometric construction connecting hypotheses and a verified conclusion';
      const t=phase/6-2.1, v=[t,t+1.86,t+4.2].map(x=>ring(126,x)), p=ring(48,phase);
      art=ellipse(0,0,126,126,ink,.86)+ellipse(0,0,92,92,lavender,.4,'none','stroke-dasharray="4 7"')+
        rotate(loop(8,i=>line(ring(134,PI*i/4),ring(143,PI*i/4),amber,2)))+
        path('M'+v.join('L')+'Z',pale,1.5,1,ref('glass'))+sweep('M'+v.join('L')+'Z')+
        v.map((u,i)=>{
          const mid=u.map((j,k)=>round((j+v[(i+1)%3][k])/2));
          return line(mid,v[(i+2)%3],cyan,1,.9)+line(p,u,amber,1.6)+dot(...mid,3,ink)+gem(...u,9);
        }).join('')+pulse(flare(...p,14,amber))+dot(...p,3);
      break;
    }
    case 'Visual media': {
      alt='A sequence of illustrated frames layered into a moving scene';
      const skyline=(h,r,b)=>'M-131 '+h+loop(27,i=>'L'+(i*10-129)+' '+round(h+r*sin(i*.31+phase)+random()*b))+'V75H-131Z';
      art=motion('float',turn(-9,loop(3,i=>at((i-1)*31,(i-1)*30,
        frame(-145,-90,290,180,10,'#100e2b')+frame(-145,-90,290,180,10,ref('glass'),i===2?pale:lavender)+
        loop(14,j=>frame(-134+j*20,-84,8,4,1,ink,'none')+frame(-134+j*20,80,8,4,1,ink,'none'))+
        (i!==2?'':dot(53,-21,54,ref('aura'))+dot(53,-21,30,amber)+
        path(skyline(-7,34,13),lavender,1,.9,'#6c59b6')+path(skyline(6,28,21),ink,1.3,1,'#2c2966')+
        path(skyline(35,16,13),cyan,1,1,'#121230')+sweep('M-129 70H129')+dot(-49,-16,26,'#070725',.76)+
        path('M-55 -28L-36 -16L-55 -4Z',pale,2,1,pale))))));
      break;
    }
    case 'Audio': {
      alt='An audio waveform and its changing frequency envelope';
      art=loop(7,i=>ellipse(0,0,70+i*14,70+i*14,lavender,.15))+
        loop(69,i=>{
          const x=(i-34)*5, y=round(5+(sin(PI*i/68)**1.6)*(.34+.68*random())*(77+52*cos(i*.36+phase)));
          return path('M'+x+' '+(-y)+'V'+y,x<0?ink:lavender,3.4,.96,'none','class="pi-note" style="animation-delay:-'+round(i*.12)+'s"');
        })+loop(2,i=>path('M-183 0'+loop(123,j=>'L'+(j*3-183)+' '+round(23*sin(j*.16+phase)*sin(j*.051+1+i*3))),pale,1,.94))+
        pulse(flare(0,0,9,amber));
      break;
    }
    case 'Engineering': {
      alt='A projected three-dimensional mesh showing a computed surface';
      const project=(i,j)=>{
        let x=(i-13)/13,y=(j-13)/13;
        let z=54*sin(3*x+phase)*cos(3*y+phase*.3)+19*sin(x*3+y*2.3);
        return [round(84*(x-y)),round(39*(x+y)-z)];
      };
      const arc=(i,s)=>'M'+Array.from({length:27},(_,j)=>s?project(i,j):project(j,i)).join('L');
      const iso=loop(27,i=>path(arc(i,true)+'L'+project(i,26)[0]+',100L'+project(i,0)[0]+',100Z','none',0,.025,ink));
      art=motion('float',at(0,7,iso+loop(27,i=>path(arc(i,true),ink,i%5?.8:1.7,.96)+
        path(arc(i,false),i%5?lavender:pale,i%5?.8:1.6,.84)+(i%8?'':sweep(arc(i,false))))+
        loop(4,i=>{let p=project(i*6+3,Math.floor(random()*23)+1);return line(p,[p[0],137],ink,1,.38,'none','stroke-dasharray="3 4"')+flare(...p,5,amber)})));
      break;
    }
    case 'Security': {
      alt='A shield and check mark verifying the integrity of a protected object';
      const shell='M0 -133Q54 -95 110 -91V-12Q106 85 0 135Q-106 85 -110 -12V-91Q-54 -95 0 -133Z';
      art=loop(5,i=>turn(i*72+phase*15,line([0,-133],[0,-166],ink,1.5)+flare(0,-158,4)))+
        path(shell,ink,1.75,1,ref('glass'))+sweep(shell)+group(path(shell,pale,1,.72),'transform="scale(.88)"')+
        ellipse(0,-4,58,58,lavender,.9,'#080e2b','stroke-dasharray="3 3"')+
        path('M-30 -4L-9 17L32 -26',cyan,10,.7,'none','filter="'+ref('blur')+'"')+
        path('M-30 -4L-9 17L32 -26',pale,5)+pulse(flare(32,-26,9));
      break;
    }
    case 'Development': {
      alt='Code editor with branching revisions and highlighted changes';
      art=turn(-5,frame(-151,-102,295,202,13,'#0a0d23')+frame(-151,-102,295,202,13)+
        line([-151,-70],[144,-70],pale,.5,.6)+loop(3,i=>dot(-131+i*14,-86,3.5,[amber,lavender,cyan][i]))+
        loop(7,i=>path('M-129 '+(-48+i*21)+'h5',lavender,3,.8)+
          path('M'+(-106+(i%4)*14)+' '+(-48+i*21)+'h'+round(random()*61+50),[pale,ink,amber][i%3],5,.92))+
        line([45,-70],[45,100],pale,1,.23)+line([77,-49],[77,75],ink,2)+
        path('M77 55C77 28 113 26 113 -2V-37',amber,2)+loop(3,i=>gem(77,-42+i*44,6))+gem(113,-24,7))+
        motion('float',at(113,65,frame(-56,-35,112,70,12,'#201944',lavender)+path('M-22 -10L-34 0L-22 10M22 -10L34 0L22 10M5 -19L-5 19',pale,3)));
      break;
    }
    case 'Research': {
      alt='A magnifying lens resolving connected evidence in a field of data';
      art=loop(74,i=>dot(round(random()*280-156),round(random()*182-96),1+random()*2,ink,.18+.3*random()))+
        motion('float',at(-21,-18,path('M68 69L142 141',lavender,21,.97)+path('M68 69L142 141',pale,10,.7)+
        ellipse(0,0,109,109,pale,.91,'#0a1233','stroke-width="3"')+
        ellipse(0,0,101,101,ink,.92,ref('glass'))+
        loop(6,i=>line([0,0],ring(75,i*PI/3+phase),cyan,1.2)+line(ring(75,i*PI/3+phase),ring(75,(i+1)*PI/3+phase),ink,1,.5))+
        loop(6,i=>gem(...ring(75,i*PI/3+phase),6+random()*7))+gem(0,0,18)+sweep('M0 -97A97 97 0 1 1 -.1 -97')));break;
    }
    case 'Business': {
      alt='A plotted trend over a series of measured observations';
      const values=Array.from({length:11},(_,i)=>[-141+28*i,round(48-i*14+sin(.85*i+phase)*20-random()*25)]);
      art=loop(6,i=>line([-164,-109+43*i],[164,-109+43*i],ink,1,.27,'none','stroke-dasharray="4 5"'))+
        values.map(([x,y])=>frame(x-8,y+12,16,94-y,4,ref('glass'),ink,'opacity=".76"')).join('')+
        shine('M'+values.join('L'),amber)+values.map(v=>dot(...v,3,pale)).join('')+
        sweep('M'+values.join('L'))+pulse(flare(...values[10],10,amber));break;
    }
    case 'Productivity': {
      alt='A task list organized into a completed document';
      art=motion('float',turn(-16,frame(-109,-122,184,238,11,ref('glass'),lavender))+
        turn(5,frame(-86,-128,190,246,12,'#10132e')+frame(-86,-128,190,246,12)+
          path('M-59 -94H48',pale,7)+loop(4,i=>at(-60,-57+i*41,frame(0,0,16,16,4,'none',cyan)+
          path('M3 7l5 6L19 -3',pale,2)+path('M33 5h'+round(60+random()*38),ink,4)+
          path('M33 14h'+round(36+random()*39),lavender,3,.6))))+
          at(98,84,ellipse(0,0,36,36,pale,1,ref('pearl'))+path('M-15 0l10 11 20 -23',pale,4)));break;
    }
    case 'Design': {
      alt='Bézier control points shaping a layered vector form';
      const a=round(85+random()*42), curve='M-131 66C-45 -'+a+' 49 '+a+' 131 -66';
      art=turn(-12,loop(3,i=>at(-40+40*i,0,ellipse(0,0,83,119,[ink,pale,lavender][i],.8,ref('glass')))))+
        path(curve,amber,4)+sweep(curve)+line([-131,66],[-45,-a],pale,1.4)+line([49,a],[131,-66],pale,1.4)+
        [[-45,-a],[49,a],[-131,66],[131,-66]].map(([x,y])=>frame(x-6,y-6,12,12,1,ink,pale)).join('')+
        motion('float',path('M9 8L24 71L37 50L61 43Z',pale,1.6,1,ref('pearl')));break;
    }
    default: {
      alt='Agents sharing information through a central coordinating node';
      const count=6+Math.floor(random()*4);
      const pts=Array.from({length:count},(_,i)=>ring(124,phase+i*2*PI/count,.87));
      art=rotate(pts.map((v,i)=>line(v,pts[(i+2)%count],ink,1,.6)+line([0,0],v,lavender,2)+
        sweep('M0 0L'+v)).join('')+pts.map(([x,y],i)=>ellipse(x,y,21,21,ink,.5)+gem(x,y,i%3?11:16)).join(''))+
        pulse(dot(0,0,94,ref('aura')))+gem(0,0,42)+ellipse(0,0,54,54,amber,.9,'none','stroke-dasharray="4 8"');
    }
  }
  const dust = loop(133,()=>dot(round(random()*460-230),round(random()*358-179),round(.34+random()*.95),pale,round(.1+random()*.69)));
  const dial = ellipse(0,0,155,155,ink,.2)+ellipse(0,0,166,166,lavender,.26,'none','stroke-dasharray="28 22 1 17"')+
    loop(72,i=>line(ring(157,PI*i/36),ring(i%6?159:164,PI*i/36),ink,1,i%6?.28:.8));
  const css = `<style>
    @keyframes piOrbit{to{transform:rotate(360deg)}}@keyframes piFloat{to{transform:translateY(-8px)}}
    @keyframes piPulse{to{opacity:.52}}@keyframes piFlow{to{stroke-dashoffset:-100}}@keyframes piNote{to{transform:scaleY(.45)}}
    .pi-art .pi-orbit{animation:piOrbit 58s linear infinite}
    .pi-art .pi-float{animation:piFloat 4s ease-in-out infinite alternate}
    .pi-art .pi-pulse{animation:piPulse 2s ease-in-out infinite alternate}
    .pi-art .pi-stream{animation:piFlow 5s linear infinite}
    .pi-art .pi-note{animation:piNote 1.35s ease-in-out infinite alternate}
    .still .pi-art *{animation:none!important}
    @media(prefers-reduced-motion:reduce){.pi-art *{animation:none!important}}
  </style>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" class="pi-art" viewBox="0 0 480 380" role="img" aria-label="${alt}" fill="none" stroke-linejoin="round" stroke-linecap="round">${defs+css+at(240,190,dot(0,0,185,ref('aura'),.33)+dust+dial+art)}</svg>`;
}
