/* Procedural galaxy. Each record owns a 3-D point. The softer light below
   the points is a cached density map, so reduced motion and slow GPUs do
   not require a different catalog or a network connection. */
function createGalaxy(canvas, items, onPick) {
  const ctx = canvas.getContext('2d', {alpha: false});
  const TAU = Math.PI * 2, {sin, cos, sqrt, pow, min, max, exp, abs} = Math;
  const clamp = (x, a, b) => min(b, max(a, x));
  const random = seed => () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const smooth = x => x <= 0 ? 0 : x >= 1 ? 1 : x*x*(3-2*x);
  const offscreen = (w,h) => {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    return c;
  };
  const cores = navigator.hardwareConcurrency || 4;
  const lowPower = cores <= 2 || (navigator.deviceMemory || 8) < 3;
  const rng = random(133713);
  const gaussian = r => r()+r()+r()+r()-2;
  const safeColor = c => /^#[0-9a-f]{6}$/i.test(c) ? c : '#adcbff';

  function halo(g,x,y,size,rgb,alpha=1) {
    const fill = g.createRadialGradient(x,y,0,x,y,size);
    for (const [p,l] of [[0,1],[.065,.84],[.17,.46],[.35,.205],[.61,.063],[1,0]]) {
      fill.addColorStop(p, 'rgba('+rgb+','+(l*alpha)+')');
    }
    g.fillStyle=fill;
    g.fillRect(x-size,y-size,2*size,2*size);
  }
  function sprite(col) {
    const c=offscreen(96,96), g=c.getContext('2d');
    const rgb=[1,3,5].map(i=>parseInt(col.slice(i,i+2),16)).join(',');
    halo(g,48,48,48,rgb,.5);
    halo(g,48,48,20,rgb,.9);
    halo(g,48,48,8,'255,255,255');
    g.fillStyle='white';
    g.beginPath();g.arc(48,48,2.8,0,TAU);g.fill();
    return c;
  }
  const sprites = ['#63cbff','#828aff','#deafff','#ffd8ab','#fdf5ff'].map(sprite);
  const spark = (g,tex,x,y,r) => g.drawImage(tex,x-r,y-r,r*2,r*2);
  function flare(g,tex,x,y,r) {
    spark(g,tex,x,y,r);
    g.drawImage(tex,x-r*1.3,y-r*.034,r*2.6,r*.068);
    g.drawImage(tex,x-r*.042,y-r*.97,r*.084,r*1.94);
  }

  /* Fractal interstellar dust. Sublayers share a grid of values, sampled
     at different powers of two to keep filament detail at every scale. */
  function* turbulence(n,rand) {
    const field = new Float32Array(n*n);
    let amplitude=1.16;
    for (let step=128;step>=1;step>>=1) {
      const m=Math.ceil(n/step)+1, base=new Float32Array(m*m);
      for(let i=0;i<base.length;i++) base[i]=(rand()-.5)*amplitude;
      for(let y=0,j=0;y<n;y++){
        if((y&127)===0)yield;
        let row=(y/step|0)*m, f=(y%step)/step;
        f=f*f*(3-2*f);
        for(let x=0;x<n;x+=step){
          const k=row+(x/step|0), v=base[k]*(1-f)+base[k+m]*f;
          const d=base[k+1]*(1-f)+base[k+m+1]*f-v;
          for(let dx=0;dx<step&&x+dx<n;dx++){
            const t=dx/step;
            field[j++]+=v+d*t*t*(3-2*t);
          }
        }
      }
      amplitude*=.818;
    }
    return field;
  }
  // Physical disk viewed face-on. Individual arms branch and curl as
  // angular velocity falls with distance from the centre.
  const spiral = r => 5.55*Math.log(r+.175)+.075*sin(29*r)+1.51;
  function* makeDisk(n,count) {
    const c=offscreen(n,n),g=c.getContext('2d'),im=g.createImageData(n,n);
    const rand=random(23981), noise=yield* turbulence(n,rand), density=new Float32Array(n*n);
    const mass=(n*n)/count;
    for(let j=0;j<count;j++) {
      if((j&32767)===0)yield;
      const r=.012+rand()*.96, arm=j%4;
      const t=spiral(r)+arm*TAU/4+(arm%2?.22:0);
      const spread=rand(), s=spread>.92?.26:spread>.60?.088:.025;
      const a=t+(s+r*.04)*gaussian(rand);
      let x=((r*cos(a)+1+s*gaussian(rand))*.5*n)|0;
      let y=((r*sin(a)+1+s*gaussian(rand))*.5*n)|0;
      if(x<0||x>=n||y<0||y>=n)continue;
      const v=rand(),q=v*v*v*v;
      density[x+y*n]+=mass*(.18+q*q*q*3.7)*(arm%2?.56:1)*(1-r)*(1-r);
    }
    const pixels=im.data;
    for(let j=0,y=0;y<n;y++){
      if((y&15)===0)yield;
      const v=(2*y-n)/n;
      for(let x=0;x<n;x++,j++){
        let u=(2*x-n)/n,r=sqrt(v*v+u*u);
        pixels[4*j+3]=255;
        if(r>1)continue;
        let a=Math.atan2(v,u),gas=noise[j], finer=noise[(j+76542)%noise.length];
        let phase=(2*(a-spiral(r)))+gas*.73, arm=.5+.5*cos(phase);
        const fade=smooth((1-r)*1.55);
        let cloud=(.29+arm*arm*arm)*exp(1.8*gas)*fade;
        let lane=(.5+.5*cos(phase+1.29+.5*finer));
        let stars=density[j]*exp(1.15*gas)*(.61+1.2*arm);
        let extinction=.98-.88*smooth(lane*lane+.42*finer)*smooth(r*7.1);
        let bright=(.24*cloud+.063*stars+.068*exp(-3.1*r)*fade)*extinction;
        let violet=.5+.5*sin(a*2.7+2.8*gas+2.2*r);
        let warm=exp(-7.5*r);
        let ember=warm*exp(1.02*gas)*(.19*cloud+.052*stars)*extinction;
        const low=warm*.51*extinction;
        const knee=1/(1.0+.42*bright+.62*ember);
        pixels[4*j]=255*knee*(low+ember*2.25+bright*(.23+.67*violet+warm*.94));
        pixels[4*j+1]=255*knee*(low*.74+ember*.79+bright*(.88-.50*violet));
        pixels[4*j+2]=255*knee*(low*.78+ember*.12+bright*(1.53-.20*violet)*(1-.85*warm));
      }
    }
    g.putImageData(im,0,0);
    g.globalCompositeOperation='lighter';
    for(let i=0;i<n*1.7;i++){
      const r=.05+.79*rand(),t=spiral(r)+(i%4)*TAU/4+gaussian(rand)*.2;
      const x=n*.5*(1+r*cos(t)+gaussian(rand)*.065);
      const y=n*.5*(1+r*sin(t)+gaussian(rand)*.065);
      g.globalAlpha=(1-r)*(.2+.68*rand());
      spark(g,sprites[rand()<.33?0:2],x,y,(.65+3.7*rand())*n/1420);
    }
    g.globalAlpha=1;
    halo(g,n/2,n/2,n*.171,'254,169,107',.54);
    halo(g,n/2,n/2,n*.058,'255,240,202',.94);
    return c;
  }
  function makeSpace() {
    const c=offscreen(1536,1080),g=c.getContext('2d'),rand=random(7492);
    g.fillStyle='#030511';g.fillRect(0,0,c.width,c.height);
    g.globalCompositeOperation='lighter';
    halo(g,1060,160,650,'30,30,123',.22);
    halo(g,446,521,742,'58,26,109',.31);
    halo(g,1360,626,585,'10,50,83',.20);
    for(let j=0;j<24700;j++){
      let x=rand()*1536,y=rand()*1080,v=rand(),r=.5+1.5*v*v*v*v;
      g.globalAlpha=(.18+.81*rand())*v;
      if(j%260===0)flare(g,sprites[j%4],x,y,6+13*rand());
      else if(j%19===0)spark(g,sprites[j%5],x,y,2+rand()*4);
      else{g.fillStyle=j%3===0?'#cab4cc':'#8499e7';g.fillRect(x,y,r*.7,r*.7)}
    }
    return c;
  }
  const backdrop=makeSpace();
  const points=items.map((item,i)=>{
    let r=.086+.77*rng(),a=spiral(r)+(i%4)*TAU/4+gaussian(rng)*.35;
    if(i===0){r=.278;a=-.29}
    const color=safeColor(item.color);
    return {r,a,color,z:gaussian(rng)*.106,b:pow(rng(),4),phase:rng()*TAU,tex:sprites[(rng()*5)|0],x:0,y:0};
  });
  let pool=items.map((_,i)=>i), selected=pool[0]??-1, highlight=null;
  const trails=Array.from({length:1450},()=>[rng()*TAU,rng(),rng(),rng()]);
  let w,h,scale,axis,ratio,angle=0,tilt=.47,turn=-.353,clock=0,stamp=0;
  let frame=0,flight=null,timer=0,dead=false,freeze=matchMedia('(prefers-reduced-motion: reduce)').matches;
  let drag=null,lastSelected=-1,markerAt=0;
  let gen=makeDisk(448,145000),result;
  do {result=gen.next()}while(!result.done);
  let disk=result.value, improved=null, fadeStart=0; gen=null;result=null;
  function request(){if(!dead&&!frame&&!document.hidden)frame=requestAnimationFrame(tick)}
  function resize(){
    if(dead)return;
    const box=canvas.getBoundingClientRect();
    w=box.width;h=box.height;
    if(!w||!h)return;
    ratio=min(devicePixelRatio||1,1.8,sqrt((lowPower?1400000:3100000)/(w*h)));
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    ctx.setTransform(ratio,0,0,ratio,0,0);
    scale=clamp(w*.91,h*.66,h*1.49);
    axis=h*(h<350?.385:.42);
    request();
  }
  // Use direct projection for the catalog points, preserving depth off
  // the disk plane. The tracking reticle stays in view near the edges.
  function project(p,c,s,f,base,x,y) {
    const t=p.a+angle, vx=p.r*cos(t),vy=p.r*sin(t)*f+p.z;
    p.x=x+base*(c*vx-s*vy);p.y=y+base*(s*vx+c*vy);
  }
  function track(p){
    const l=min(1,.415*w/(.1+abs(p.x-w*.5)),.241*h/(.1+abs(p.y-axis)));
    p.x=w*.5+(p.x-w*.5)*l;p.y=axis+(p.y-axis)*l;
  }
  function target(g,x,y,t) {
    if(lastSelected!==selected){
      lastSelected=selected;
      highlight=sprite(points[selected].color);
      markerAt=t;
    }
    const accent=points[selected].color;
    g.save();g.translate(x,y);
    g.globalCompositeOperation='source-over';
    const radius=clamp(w*.035,20,32),wave=.5+.5*sin(t*2);
    g.lineWidth=2.6;g.strokeStyle='rgba(7,10,29,.49)';
    g.beginPath();g.arc(0,0,radius,0,TAU);g.stroke();
    g.beginPath();g.arc(0,0,radius,0,TAU);
    g.fillStyle='rgba(7,10,29,.55)';g.fill();
    g.lineWidth=.85;g.strokeStyle='#eff8ff';g.stroke();
    g.globalCompositeOperation='lighter';
    flare(g,highlight,0,0,radius*(1.9+.24*wave));
    g.fillStyle='#ffffff';g.beginPath();g.arc(0,0,4.7,0,TAU);g.fill();
    g.rotate(t*.29);
    g.strokeStyle=accent;g.globalAlpha=.65;
    g.lineWidth=1.3;
    for(let j=0;j<4;j++){
      g.beginPath();g.arc(0,0,radius+5,-.33,.33);g.stroke();g.rotate(TAU/4);
    }
    let pulse=freeze?.27:((t-markerAt)/2.3)%1;
    g.globalAlpha=(1-pulse)*.5;
    g.beginPath();g.arc(0,0,radius+8+22*pulse,0,TAU);g.stroke();
    g.restore();
  }
  function warp(t,u,x,y){
    const g=ctx, power=sin(Math.PI*u), m=max(w,h);
    g.globalCompositeOperation='source-over';
    g.fillStyle='#020417';g.globalAlpha=power*.74;
    g.fillRect(0,0,w,h);g.globalCompositeOperation='lighter';
    for(let [a,z,d,b] of trails){
      const v=(z+u*(1+d*3))%1,th=a+u*(1.6-b*.82);
      const r=v*v*m*.88, tail=r*power*(.09+.49*d);
      const ax=x+cos(th)*(r-tail),ay=y+sin(th)*(r-tail);
      const bx=x+cos(th+power*.054)*r,by=y+sin(th+power*.054)*r;
      if(min(ax,bx)>w||max(ax,bx)<0||min(ay,by)>h||max(ay,by)<0)continue;
      g.globalAlpha=power*v*(.21+.76*b);
      g.strokeStyle=b<.12?'#ffc7af':b<.4?'#a98cff':b<.65?'#83bbff':b<.91?'#d9ebff':points[selected].color;
      g.lineWidth=.4+1.9*b*v;
      g.beginPath();g.moveTo(ax,ay);g.lineTo(bx,by);g.stroke();
      if(v>.42&&b>.88)spark(g,sprites[(a*.75)|0],bx,by,22*v);
    }
    g.globalAlpha=1;
    const p=points[selected];
    flare(g,highlight||p.tex,p.x,p.y,54+pow(t,7)*m*.56);
    halo(g,p.x,p.y,22+pow(t,12)*m*1.4,'214,229,255',.81);
  }
  function draw(now) {
    if(!w||!h)return;
    const t=clock*.001, g=ctx;
    const jump=flight?clamp((now-flight.at)/2020,0,1):0, u=smooth(jump);
    const travel=sin(Math.PI*u);
    const roll=turn+.027*sin(t*.14)+u*2.73, c=cos(roll),s=sin(roll);
    let f=tilt+.026*sin(.21*t)-travel*.16;
    let x=w*.5,y=axis,m=scale;
    const k=points[selected];
    const centerX=w*(.5+.22*sin(u*TAU)*travel),centerY=h*(.5-.245*travel);
    if(flight&&k){
      m*=1+2.6*pow(u,1.5)+13*pow(u,6);
      project(k,c,s,f,m,0,0);
      const factor=pow(u,.92);
      x+=(centerX-x)*factor-k.x*factor;
      y+=(centerY-y)*factor-k.y*factor;
    }
    g.globalCompositeOperation='source-over';
    g.globalAlpha=1;
    const bw=max(w,h*1.421),bh=bw/1.421;
    g.drawImage(backdrop,(w-bw)*.5,(h-bh)*.5,bw,bh);
    g.globalCompositeOperation='lighter';
    g.save();g.translate(x,y);g.rotate(roll);g.scale(m,m*f);
    g.rotate(angle);
    if(improved){
      const blend=freeze?1:smooth((now-fadeStart)/690);
      if(blend>=1){disk=improved;improved=null}
      else{
        g.globalAlpha=blend;
        g.drawImage(improved,-1,-1,2,2);
        g.globalAlpha=1-blend;
      }
    }
    g.drawImage(disk,-1,-1,2,2);
    g.restore();
    if(!flight||u<.72){
      halo(g,x,y,m*.174,'245,140,106',.29);
      halo(g,x,y,m*.082,'255,201,161',.57);
      halo(g,x,y,m*.045,'245,252,255',.91);
      glowCore(g,x,y,m,roll);
    }
    const filterGain=pool.length<150?2.8:pool.length<1000?1.6:1;
    for(let j=0;j<pool.length;j++){
      const i=pool[j],p=points[i];
      project(p,c,s,f,m,x,y);
      if(i===selected){
        if(!flight)track(p);
        else if(u<.09){
          const rawX=p.x,rawY=p.y, blend=smooth(u/.09);
          track(p);p.x+=(rawX-p.x)*blend;p.y+=(rawY-p.y)*blend;
        }
        continue;
      }
      if(p.x<0||p.x>w||p.y<0||p.y>h)continue;
      const sz=filterGain*(.54+1.49*p.b)*(1+u*1.55);
      const value=.74+.26*sin(p.phase+t*2);
      g.globalAlpha=value*(.37+.61*p.b);
      if(p.b>.83||filterGain>2.5){
        if(p.b>.977)flare(g,p.tex,p.x,p.y,sz*12.5);
        else spark(g,p.tex,p.x,p.y,sz*5);
      }
      g.fillStyle=p.color;
      g.fillRect(p.x-sz*.5,p.y-sz*.5,sz,sz);
    }
    g.globalAlpha=1;
    if(flight&&k)warp(jump,u,centerX,centerY);
    else if(k&&pool.length)target(g,k.x,k.y,t);
    g.globalCompositeOperation='source-over';g.globalAlpha=1;
  }
  function glowCore(g,x,y,m,roll){
    g.save();g.translate(x,y);g.rotate(roll*.15);g.scale(1,.036);
    halo(g,0,0,.31*m,'255,211,174',.24);
    g.restore();
  }
  function tick(now) {
    frame=0;
    if(dead||document.hidden)return;
    let elapsed=stamp?clamp(now-stamp,0,60):0;
    if(flight||freeze||!stamp||elapsed>=(lowPower?38:26)){
      if(!freeze){clock+=elapsed;angle+=.000025*elapsed}
      stamp=now;draw(now);
      if(flight&&now-flight.at>=2020)finish();
    }
    if(!freeze||flight)request();
  }
  function cancel(){
    clearTimeout(timer);flight=null;stamp=0;request();
  }
  function finish(){
    const done=flight?.onDone;cancel();if(typeof done==='function')done();
  }
  function select(i){
    if(dead)return;
    if(!points[i])i=-1;
    if(i!==selected){selected=i;lastSelected=-1;stamp=0;request()}
  }
  function fly(i,onDone){
    if(dead)return;
    cancel();select(i);
    if(freeze||!points[i]){onDone?.();return}
    highlight=sprite(points[i].color);
    flight={at:performance.now(),onDone};timer=setTimeout(finish,2150);request();
  }
  function filter(indices) {
    pool=indices.filter(i=>Number.isInteger(i)&&points[i]);
    if(!pool.includes(selected))select(pool[0]??-1);
    stamp=0;request();
  }
  function pause(value){
    freeze=!!value;
    if(freeze&&flight)finish();
    stamp=0;request();
  }
  function down(e){
    if(flight||!e.isPrimary||e.button!==0)return;
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,a:angle,t:tilt,moved:false};
    canvas.setPointerCapture?.(e.pointerId);
  }
  function move(e){
    if(!drag||drag.id!==e.pointerId)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(dx*dx+dy*dy>49)drag.moved=true;
    if(!drag.moved)return;
    angle=drag.a+dx*4/max(w,320);
    tilt=clamp(drag.t+dy/max(h,400),.25,.72);
    stamp=0;request();
  }
  function up(e){
    if(!drag||drag.id!==e.pointerId)return;
    let moved=drag.moved;drag=null;
    if(moved||flight||!pool.length)return;
    const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
    let nearest=selected,best=Infinity;
    if(!points[selected]||Math.hypot(points[selected].x-x,points[selected].y-y)>31){
      for(const i of pool){
        const p=points[i];
        if(p.x<0||p.x>w||p.y<0||p.y>h)continue;
        const d=((p.x-x)**2+(p.y-y)**2)/(1+1.4*p.b);
        if(d<best){best=d;nearest=i}
      }
      if(best>(e.pointerType==='touch'?26:15)**2)nearest=selected;
    }
    if(nearest>=0)onPick?.(nearest);
  }
  function release(){drag=null}
  const originalTouch=canvas.style.touchAction;
  canvas.style.touchAction='none';
  const handlers={pointerdown:down,pointermove:move,pointerup:up,pointercancel:release,lostpointercapture:release};
  for(const name in handlers)canvas.addEventListener(name,handlers[name]);
  const observer=typeof ResizeObserver==='function'?new ResizeObserver(resize):null;
  observer?.observe(canvas);window.addEventListener('resize',resize);document.addEventListener('visibilitychange',request);
  resize();draw(performance.now());
  let job=0,first=0;
  const n=lowPower?864:w<490?1080:cores<6?1440:1920;
  const nextDisk=makeDisk(n,n>1400?2600000:1300000);
  const upgrade=()=>{
    if(dead)return;
    if(flight||drag){job=setTimeout(upgrade,360);return}
    const end=performance.now()+7;
    do {
      const step=nextDisk.next();
      if(step.done){improved=step.value;fadeStart=performance.now();stamp=0;request();return}
    }while(performance.now()<end);
    job=setTimeout(upgrade,8);
  };
  first=requestAnimationFrame(()=>{job=setTimeout(upgrade,42)});
  function destroy() {
    dead=true;cancelAnimationFrame(frame);cancelAnimationFrame(first);clearTimeout(timer);clearTimeout(job);
    observer?.disconnect();window.removeEventListener('resize',resize);document.removeEventListener('visibilitychange',request);
    for(const name in handlers)canvas.removeEventListener(name,handlers[name]);
    canvas.style.touchAction=originalTouch;flight=null;
  }
  return {select,filter,fly,cancel,pause,resize,destroy};
}
