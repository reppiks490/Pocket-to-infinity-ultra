/* Deterministic offline illustrations. All points, lenses and orbital geometry are
   drawn locally. The Field image is a separate orthographic map from Field Atlas. */
const tau=2*Math.PI;
function setup(id,w,h,seed){
  const canvas=document.getElementById(id);
  canvas.width=w;canvas.height=h;
  const c=canvas.getContext('2d');
  function r(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
  function bell(){return (r()+r()+r()+r()-2)*1.64;}
  function glow(x,y,rx,ry,tint,alpha=1,angle=0){
    c.save();c.translate(x,y);c.rotate(angle);c.scale(rx,ry);c.globalAlpha=alpha;
    const g=c.createRadialGradient(0,0,0,0,0,1);
    for(const [at,f] of [[0,1],[.16,.84],[.42,.39],[.7,.105],[1,0]])g.addColorStop(at,'rgba('+tint+','+f+')');
    c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore();
  }
  function flare(x,y,s,color='203,221,255'){
    glow(x,y,s*4,s*4,color,.28);
    glow(x,y,s*.18,s*4.6,color,.77);
    glow(x,y,s*3.8,s*.22,color,.77);
    glow(x,y,s*1.1,s*1.1,'255,255,255');
  }
  function stars(amount){
    c.save();
    for(let i=0;i<amount;i++){
      const s=.46+r()**5*2.7,x=r()*w,y=r()*h;
      c.globalAlpha=.22+r()*.77;c.fillStyle=['#afbdff','#fcf6ff','#7feeff','#ffd8b8'][i%4];
      c.fillRect(x,y,s,s);
    }
    c.restore();
  }
  function oval(x,y,a,b,t,stroke,width=1,start=0,end=tau){
    c.beginPath();c.ellipse(x,y,a,b,t,start,end);c.strokeStyle=stroke;c.lineWidth=width;c.stroke();
  }
  return {c,w,h,r,bell,glow,flare,stars,oval};
}
function spiral(){
  const {c,r,bell,glow,flare,stars,oval}=setup('spiral',1250,720,397);
  const ox=662,oy=345,tilt=-.345;
  stars(1600);
  glow(746,364,625,434,'65,69,191',.43,tilt);
  glow(791,303,450,310,'118,63,228',.26,tilt);
  c.save();c.translate(ox,oy);c.rotate(tilt);c.scale(1,.51);
  c.globalCompositeOperation='lighter';
  glow(0,0,486,456,'89,55,157',.58);
  // Curved dust lanes, diffuse hydrogen clouds, then individual luminous stars.
  const inks=['127,91,235','84,109,253','73,148,252','177,91,231','249,134,208','255,194,155'];
  const dots=['#d7c5ff','#9cc9ff','#c7ccff','#96aafe','#f6b3f4','#fff1db'];
  for(let pass=0;pass<3;pass++){
    const n=[1250,3800,30500][pass];
    for(let j=0;j<n;j++){
      const t=r(),arm=(j%4)*Math.PI/2;
      const a=arm+Math.log(.079+t)*3.27+t*.81+.92+bell()*(pass===1?.046:.093);
      const width=13+22*t,rad=16+t*482+bell()*width;
      const x=Math.cos(a)*rad+bell()*width,y=Math.sin(a)*rad+bell()*width;
      const intensity=(1-Math.pow(t,3))*(j%2?.52:1);
      const hue=t<.24&&r()<.74?4+(j%2):r()<.42?Math.floor(r()*3):3+(j%2);
      if(pass===0){
        const s=(18+46*r())*(.8+t);
        glow(x,y,s*2.5,s,inks[hue],intensity*.085,a+1.05);
      }else if(pass===1){
        const s=r()*20+3;
        glow(x,y,s*1.45,s,inks[hue],intensity*.18,a+.95);
      }else{
        c.fillStyle=dots[hue];c.globalAlpha=intensity*(.11+r()*.69);
        const s=r()**6*2+.36;c.fillRect(x,y,s,1.68*s);
      }
    }
  }
  c.globalAlpha=1;
  glow(0,0,208,212,'238,126,133',.56);
  glow(0,0,110,116,'254,171,117',.92);
  glow(0,0,66,78,'255,235,180',.99);
  glow(0,0,166,14,'240,202,154',.8);
  c.restore();
  c.globalCompositeOperation='lighter';
  for(let i=0;i<268;i++){
    const x=r()*1050+150,y=r()*720;
    if(i%11===0)flare(x,y,1.8+r()*4.1,i%4?'177,192,255':'255,187,221');
    else glow(x,y,3,3,'200,211,255',r()*.86);
  }
  for(const [x,y,s]of [[528,118,7],[323,413,6],[806,160,5],[1036,418,8],[864,551,5],[684,598,4],[490,307,4],[1087,182,4]])flare(x,y,s);
  c.globalCompositeOperation='source-over';
  oval(ox,oy,559,217,-.365,'#bdaeec5e',1.25,.2,4.84);
  oval(ox,oy,564,217,-.365,'#e9dfff27',1.25,1.2,4.32);
  oval(ox,oy,647,273,-.41,'#9bacde5c',1.2,4.31,6.48);
  c.setLineDash([1,11]);oval(ox,oy,610,255,-.36,'#c9e6ffaa',1.7);c.setLineDash([]);
  for(const a of [.48,2.97,4.36]){
    const x=559*Math.cos(a),y=217*Math.sin(a),t=-.365;
    flare(ox+x*Math.cos(t)-y*Math.sin(t),oy+x*Math.sin(t)+y*Math.cos(t),a===.48?9:5,'246,237,255');
  }
}
function paintCard(id,key){
  const {c,w,h,stars,glow,flare,oval,r}=setup(id,640,300,key+13);
  const tint=['111,81,225','62,115,225','48,154,180','203,94,186'][key];
  glow(294,175,457,275,tint,.45,-.3);stars(380);
  if(key===0){
    const x=312,y=144;
    c.save();c.translate(x,y);c.rotate(-.23);
    for(let i=1;i<=4;i++)oval(0,14,52+i*64,13+i*23,0,'#c8c2ff7a',1.65);
    for(const [x0,y0,s,a,b] of [[-188,-21,14,'#daccff','#6043a8'],[168,27,31,'#e3d6ff','#513182'],[-96,41,21,'#a4dbff','#302277'],[90,-19,8,'#fff','#a387d7']]){
      const g=c.createRadialGradient(x0*.96,y0*.94,1,x0*1.05,y0*1.05,s*1.05);
      g.addColorStop(0,a);g.addColorStop(.7,b);g.addColorStop(1,'#17152f');
      c.fillStyle=g;c.beginPath();c.arc(x0,y0,s,0,tau);c.fill();
    }
    c.restore();
    glow(x,y,142,142,'198,134,255',.48);glow(x,y,105,97,'255,165,146',.76);
    glow(x,y,56,56,'255,213,158');glow(x,y,40,40,'255,255,212');
    flare(x,y,17,'255,225,175');flare(111,100,4);flare(529,66,5);
  }else if(key===1){
    const chain=[[91,214,5],[160,168,7],[253,170,5],[313,125,8],[419,156,5],[475,84,8],[376,50,5],[313,125,8]];
    glow(293,138,244,113,'107,161,249',.31,-.34);
    c.beginPath();for(const [x,y] of chain)c.lineTo(x,y);
    c.strokeStyle='#a3dbffbd';c.lineWidth=2.3;c.stroke();
    for(const [x,y,s]of chain){
      glow(x,y,s*5,s*5,'124,211,255',.45);flare(x,y,s*1.45);
      c.fillStyle='#f8ffff';c.beginPath();c.arc(x,y,s*.65,0,tau);c.fill();
    }
    flare(234,63,5);flare(530,215,5);
  }else if(key===2){
    glow(307,211,256,211,'55,213,238',.26);
    flare(117,101,4);flare(494,66,6);
  }else{
    for(let k=0;k<54;k++){
      c.beginPath();
      for(let x=0;x<=w;x+=3){
        const y=130+k*1.9+Math.sin(x/86+k*.045)*27+Math.cos(x/48+k*.01)*21
          -Math.exp(-Math.pow((x-405+k*1.75)/122,2))*105;
        c.lineTo(x,y);
      }
      c.lineWidth=1.5;c.strokeStyle='hsla('+(318-k*1.43)+',94%,'+(72+Math.sin(k/4)*13)+'%,'+(.33+r()*.4)+')';c.stroke();
    }
    glow(348,100,143,84,'255,121,189',.24,-.43);flare(216,105,5,'255,190,229');flare(452,65,3);
  }
}
export function artwork(earth){
  document.getElementById('earth-art').src=earth;
  if(!document.getElementById('spiral').getContext('2d'))return;
  spiral();
  ['galaxy-art','atlas-art','field-art','bench-art'].forEach(paintCard);
}
