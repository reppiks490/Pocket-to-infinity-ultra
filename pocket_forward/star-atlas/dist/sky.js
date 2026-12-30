'use strict';
// Dense data stars are painted once per camera move. Only a few lights animate.
function createSky(pick) {
  const sky=$('sky'), stars=$('stars'), sparkle=$('shimmer'),nebula=$('nebula');
  const field=stars.getContext('2d'), light=sparkle.getContext('2d');
  const planets=$('worlds'), line=$('routes'),tip=$('star-tip');
  const hues=['#97ddff','#ffe1b1','#cfafff','#ffad90','#a1fcff','#ff8c70','#86ffdd','#ff90b4','#dfeaff','#9eb4ff','#d5beeb','#cab6ff','#9ce7ff','#ffade6','#d2edff','#ffdd9d'];
  const points=new Map(), contacts=new Map();
  let width=1,height=1,stage=1,scale=1,dx=0,dy=0,zoom=1,
    focus=0,visible=[],all=[],nodes=[],starsByCell=new Map(),
    paused=true,frame=0,paintFrame=0,prevTick=0,twinkles=[],tick=0,panStart=null,
    lastTarget=null,moved=false,selected=null,guided=false,
    byTopic=false,groups=[],groupByName=new Map(),orbitOrder=[],curves=[],flightTimer=0,
    parallaxX=0,parallaxY=0,hoverX=0,hoverY=0;
  const space=$('space'),topicLayer=text('div'),mapSwitch=button('By topic',()=>showTopics(!byTopic),'layers','glass');
  mapSwitch.id='topic-switch';
  mapSwitch.title='Group the current results by topic';
  mapSwitch.setAttribute('aria-pressed','false');
  topicLayer.id='topic-worlds';topicLayer.hidden=true;
  topicLayer.setAttribute('role','group');topicLayer.setAttribute('aria-label','Explore by topic');
  $('map-top').insertBefore(mapSwitch,$('hint'));
  sky.insertBefore(topicLayer,tip);
  const topicHelp=text('span','Choose a topic to filter','topic-help');
  topicHelp.hidden=true;$('map-top').append(topicHelp);
  const heroEarth=asset('assets/sky/earth.webp');
  const isSaved=()=>view.page==='saved';
  const kept=item=>view.saved.has(item.id);
  const colors=['#ace0ff','#c8bcff','#f9f6ff','#bbcaff','#ffffff','#ffe1c8','#b3d6ff','#f3c9f8'];
  function coord(index) {
    if(points.has(index))return points.get(index);
    let s=(index+1)*41927;
    function rnd(){s=Math.imul(s,1664525)+1013904223>>>0;return s/4294967296;}
    const angle=6.28318*rnd(), radius=Math.sqrt(rnd());
    let x=rnd()*1.24-.12,y=rnd()*1.17-.08;
    if (rnd()<.6){
      x=.51+radius*.61*Math.cos(angle);
      y=.409+radius*.246*Math.sin(angle)-(x-.5)*.51;
    }
    if(x<.02||x>.98||y<.025||y>.93) {x=.02+rnd()*.96;y=.03+.84*rnd();}
    const p={x,y,power:Math.pow(rnd(),4),c:Math.floor(8*rnd()),seed:rnd()*6.28};
    points.set(index,p);
    return p;
  }
  const sprite = document.createElement('canvas');
  sprite.width=sprite.height=80;
  const spriteContext=sprite.getContext('2d');
  const center=spriteContext.createRadialGradient(40,40,0,40,40,40);
  [[0,'#fff'],[.08,'#edfaff'],[.17,'#bedbffc4'],[.39,'#96b5ff42'],[1,'#90c8ff00']].forEach(([offset,color])=>center.addColorStop(offset,color));
  spriteContext.fillStyle=center;spriteContext.fillRect(0,0,80,80);
  function project(x,y){
    return [(x-.5)*width*zoom+width/2+dx,(y-.412)*height*zoom+height*.412+dy];
  }
  function topicGroups(){
    const buckets=new Map();
    for(const item of all){
      if(!buckets.has(item.topic))buckets.set(item.topic,[]);
      buckets.get(item.topic).push(item);
    }
    groupByName=new Map();
    groups=Object.entries(CATEGORIES).flatMap(([topic,[tone,,body]])=>{
      const items=buckets.get(topic);
      if(!items?.length)return [];
      const node=button('',()=>{
        showTopics(false);
        $('category').value=topic;
        $('category').dispatchEvent(new Event('change',{bubbles:true}));
        if(document.activeElement===document.body)$('explore').focus({preventScroll:true});
      },null,'topic-point');
      node.setAttribute('aria-label','Filter by '+topic+' · '+int(items.length)+' results');
      node.style.setProperty('--topic-tone',tone);
      const orb=text('span',null,'topic-orb');orb.append(planetImage(body));
      node.append(orb,text('strong',topic),text('small',int(items.length)));
      const group={node,tone,topic,items};
      groupByName.set(topic,group);
      return [group];
    });
    topicLayer.replaceChildren(...groups.map(g=>g.node));
  }
  function showTopics(open,focus=false){
    if(open&&(view.page==='tours'||!all.length))return;
    byTopic=open;clearTip();
    space.classList.toggle('sky-topics',open);
    topicLayer.hidden=!open;planets.hidden=open;line.hidden=open;
    topicHelp.hidden=!open;
    mapSwitch.setAttribute('aria-pressed',String(open));
    mapSwitch.replaceChildren(icon(open?'orbit':'layers'),text('span',open?'Planets':'By topic'));
    mapSwitch.title=open?'Return to planets':'Group the current results by topic';
    if(open)topicGroups();
    if(focus)mapSwitch.focus({preventScroll:true});
    zoom=1;dx=dy=0;refreshButtons();sizeCanvas();
  }
  document.addEventListener('keydown',e=>{
    if(!byTopic||e.key!=='Escape'||$('dialog').open||$('workspace').hidden||e.target.matches('input,textarea,select'))return;
    e.preventDefault();e.stopImmediatePropagation();showTopics(false,true);
  },true);
  function positionTopics(){
    const n=groups.length;
    const cols=Math.min(n,width<495?3:width<770?4:height<378?6:4);
    const rows=Math.ceil(n/cols), top=small.matches?58:75;
    const right=small.matches&&!view.expanded?8:width>790?90:62;
    const sx=(width-right-8)/cols,sy=Math.max(37,(height-top-10)/rows);
    const diameter=clamp(Math.min(sx*.31,sy*.445),18,94);
    const compact=sy<85||sx<110;
    topicLayer.classList.toggle('compact',compact);
    topicLayer.classList.toggle('tiny',sy<59);
    topicLayer.style.setProperty('--topic-size',diameter*clamp(Math.sqrt(zoom),.86,1.3)+'px');
    for(const [i,g] of groups.entries()){
      const row=Math.floor(i/cols),nInRow=Math.min(cols,n-row*cols);
      const x=8+(i%cols+.5+(cols-nInRow)/2)*sx;
      const y=top+(row+.5)*sy+(sy>125?(i%2?.065:-.065)*sy:0);
      [g.x,g.y]=project(x/width,y/height);
      g.rx=sx*.56*zoom;g.ry=sy*.5*zoom;
      g.node.style.left=g.x+'px';g.node.style.top=g.y+'px';
      g.node.style.maxWidth=Math.max(72,sx-3)+'px';
    }
  }
  function topicStar(p,group){
    const t=p.seed,r=.14+Math.sqrt(p.y)*.95;
    return [group.x+Math.cos(t+p.x*3)*r*group.rx,group.y+Math.sin(t+p.x*3)*r*group.ry];
  }
  function backdrop(){
    const factor=clamp(Math.pow(zoom,.52),.93,1.66);
    const marginX=width*(factor*1.26-1)*.46,marginY=height*(factor*1.13-1)*.44;
    const backdropX=clamp(dx*.35+parallaxX,-marginX,marginX),backdropY=clamp(dy*.32+parallaxY,-marginY,marginY);
    nebula.style.transform='translate3d('+backdropX+'px,'+backdropY+'px,0) scale('+factor+')';
  }
  function paint(){
    paintFrame=0;
    if(width<2||height<2)return;
    const placed=byTopic?new Set():layout();
    if(byTopic)positionTopics();
    field.clearRect(0,0,width,height);
    starsByCell=new Map();twinkles=[];
    const density=clamp(Math.sqrt(900/Math.max(1,all.length)),.42,1);
    const smallScale=width<600?.75:1;
    const cell=(x,y)=>Math.floor(x/24)+Math.floor(y/24)*4096;
    const favorites=[];
    for(const item of all){
      if(placed.has(item))continue;
      const p=coord(item.index),group=byTopic&&groupByName.get(item.topic);
      const [x,y]=group?topicStar(p,group):project(p.x,p.y);
      if(x<-5||x>width+5||y<-5||y>height+5)continue;
      const favorite=!byTopic&&kept(item);
      let size=(.55+1.6*p.power)*smallScale*Math.min(1.65,Math.sqrt(zoom));
      const key=cell(x,y),star={x,y,item,size,seed:p.seed,power:p.power,favorite};
      if(!starsByCell.has(key))starsByCell.set(key,[]);
      starsByCell.get(key).push(star);
      const standout=favorite||all.length<160||p.power>.948;
      const tint=group?group.tone:favorite?'#ffd9a4':colors[p.c];
      field.globalAlpha=Math.min(1,density*(.28+p.power*.67)*(group?1.35:1));
      field.fillStyle=tint;
      if(standout) {
        size=clamp(size*(favorite?2.8:all.length<160?2.4:1.25),favorite?3:2.2,5);
        const dim=size*(all.length<160||favorite?9:5);
        field.globalAlpha=density*.96;
        field.drawImage(sprite,x-dim/2,y-dim/2,dim,dim);
        if(favorite||p.power>.974||all.length<160)twinkles.push(star);
        field.globalAlpha=.9;
      }
      if(favorite){
        favorites.push(star);
        const a=size*1.55,b=size*.37;
        field.beginPath();field.moveTo(x,y-a);
        for(const [dx,dy] of [[b,-b],[a,0],[b,b],[0,a],[-b,b],[-a,0],[-b,-b]])field.lineTo(x+dx,y+dy);
        field.closePath();field.fill();
      }else{
        field.beginPath();field.arc(x,y,size/2,0,Math.PI*2);field.fill();
      }
    }
    field.globalAlpha=1;
    if(isSaved()&&!byTopic)constellation(favorites);
    backdrop();drawLight();
  }
  // A sparse tree joins extra bookmarks to their nearest visible neighbours.
  function constellation(stars){
    if(!stars.length||!curves.length)return;
    const anchors=curves.flatMap(c=>[c.a,c.b]);
    field.strokeStyle='#ffd4ac62';field.lineWidth=1;
    field.setLineDash([2,5]);field.beginPath();
    for(const {x,y} of stars.slice(0,220)){
      let near=anchors[0],dist=Infinity;
      for(const p of anchors){
        const d=(x-p.x)**2+(y-p.y)**2;
        if(d<dist){dist=d;near=p}
      }
      field.moveTo(near.x,near.y);field.lineTo(x,y);
      anchors.push({x,y});
    }
    field.stroke();field.setLineDash([]);
  }
  function queue(){if(!paintFrame)paintFrame=requestAnimationFrame(paint)}
  function drawLight(){
    light.clearRect(0,0,width,height);
    if(!byTopic){
      for(const {a,b,cx,cy,duration,phase} of curves){
        const u=(tick/duration+phase)%1,v=1-u;
        const x=v*v*a.x+2*u*v*cx+u*u*b.x;
        const y=v*v*a.y+2*u*v*cy+u*u*b.y;
        const r=guided?32:23;
        light.globalAlpha=guided?.95:.72;
        light.drawImage(sprite,x-r/2,y-r/2,r,r);
        light.fillStyle=isSaved()?'#ffdda8':'#f5fbff';
        light.beginPath();light.arc(x,y,guided?2:1.45,0,Math.PI*2);light.fill();
      }
    }
    for(const p of twinkles){
      const a=(1+Math.cos(tick*.0015+p.seed))/2;
      const r=6+12*a;
      light.globalAlpha=.1+.65*a;
      light.drawImage(sprite,p.x-r/2,p.y-r/2,r,r);
    }
    light.globalAlpha=1;
    if(lastTarget){
      const {x,y}=lastTarget;
      light.drawImage(sprite,x-20,y-20,40,40);
      light.beginPath();light.arc(x,y,9,0,Math.PI*2);
      light.lineWidth=1;light.strokeStyle='#dbe8ffa8';light.stroke();
    }
  }
  function animate(now){
    if(now-prevTick>32){
      tick+=Math.min(90,now-prevTick);prevTick=now;
      if(Math.abs(hoverX-parallaxX)>.04||Math.abs(hoverY-parallaxY)>.04){
        parallaxX+=(hoverX-parallaxX)*.13;parallaxY+=(hoverY-parallaxY)*.13;backdrop();
      }
      if(width>1&&height>1)drawLight();
    }
    frame=requestAnimationFrame(animate);
  }
  function pause(value){
    paused=value;cancelAnimationFrame(frame);
    if(!paused)frame=requestAnimationFrame(animate);
    else if(parallaxX||parallaxY){parallaxX=parallaxY=hoverX=hoverY=0;backdrop()}
    sky.classList.toggle('paused',paused);
  }
  // The selected world always has the generous foreground slot. Swapping with its
  // previous occupant keeps all the other destinations in familiar positions.
  function framing(){
    const count=visible.length, narrow=width<465, compact=width<660;
    const short=stage<220,flat=stage<160,roomy=stage>380;
    const maxCount=flat?(width<465?2:3):narrow?(roomy?4:3):compact||short?4:width<790||stage<310?5:6;
    const shown=Math.min(count,maxCount);
    const diameter=Math.max(36,Math.min(stage*(compact?.47:.46),width*(narrow?.325:compact?.299:.235),300));
    // Each slot specifies the centre, its diameter relative to the foreground
    // world, and the available label width as a fraction of the map width.
    let slots=[
      [.291,.534,1,.348],[.742,.344,.475,.242],[.499,.231,.295,.218],
      [.104,.283,.242,.194],[.581,.746,.342,.239],[.856,.766,.304,.221]
    ];
    if(shown===5)slots=[
      [.248,.523,1,.41],[.706,.331,.49,.28],[.458,.211,.322,.24],
      [.554,.763,.305,.243],[.846,.732,.344,.224]
    ];
    if(shown===4)slots=narrow?[
      [.26,.527,1,.47],[.705,.356,.467,.47],[.327,.156,.324,.45],[.738,.757,.384,.466]
    ]:[
      [.256,.506,1,.44],[.702,.314,.464,.242],[.503,.723,.328,.247],[.849,.708,.352,.23]
    ];
    if(shown===3)slots=short&&width>470?[
      [.204,.519,1,.356],[.503,.416,.502,.26],[.767,.623,.41,.28]
    ]:[
      [.277,.473,1,.497],[.696,.31,.478,.45],[.728,.731,.393,.461]
    ];
    if(shown===2)slots=[[.292,.48,1,.49],[.704,.437,.51,.41]];
    if(shown===1)slots=[[.375,.467,1.17,.623]];
    return {count:shown,diameter,slots,compact,narrow,short,flat};
  }
  function layout(){
    const {count,diameter,slots,compact,narrow,short,flat}=framing();
    const coords=[],placed=new Set(),order=orbitOrder.slice(0,count);
    const mapTop=$('map-top').offsetTop+$('map-top').offsetHeight;
    const safeLeft=$('map-top').offsetLeft+$('map-top').offsetWidth;
    for(const [i,el] of nodes.entries()){
      const index=order.indexOf(i),spot=slots[index];
      if(!spot){el.hidden=true;continue}
      const item=visible[i], chosen=item===selected, hasRings=ringed(item.body);
      const size=diameter*spot[2]*clamp(Math.sqrt(zoom),.82,1.42);
      const d=Math.min(Math.max(chosen?36:22,hasRings?size*.825:size),height*.69);
      const labelWidth=Math.min(spot[3]*width,chosen?330:239);
      const pad=Math.max(d*(hasRings?1.155:.665),labelWidth*.5+7);
      const canLabel=!flat&&!(short&&!chosen&&narrow)&&!(stage<188&&!chosen);
      const extra=canLabel?(chosen?(compact?37:43):compact?30:37):0;
      const x0=clamp(spot[0]*width,pad,width-pad);
      const nearTop=x0-d*.65<safeLeft+5;
      const yMax=Math.max(35,stage-d*(chosen?.632:.54)-extra);
      const yMin=Math.min(yMax,d*(chosen?.632:.535)+(nearTop?mapTop+10:12));
      const y0=clamp(spot[1]*stage,yMin,yMax);
      const [x,y]=project(x0/width,y0/height);
      el.hidden=x<-d||y<-d||x>width+d||y>height+d;
      if(el.hidden)continue;
      placed.add(item);
      el.style.left=x+'px';el.style.top=y+'px';
      el.style.setProperty('--size',d.toFixed(2)+'px');
      el.style.setProperty('--label-width',Math.max(65,labelWidth)+'px');
      el.setAttribute('aria-pressed',String(chosen));
      el.classList.toggle('is-kept',kept(item));
      el.querySelector('.name').hidden=!canLabel||y+d*.67>stage+30;
      const faded=y>stage+8&&x<width*.76;
      el.classList.toggle('behind',faded);
      coords.push({x,y,i,index,d});
    }
    line.replaceChildren();curves=[];
    if(coords.length<2)return placed;
    const sorted=coords.slice().sort((a,b)=>guided?a.i-b.i:a.index-b.index);
    // Routes for guided tours follow the sequence of stops. Other maps form
    // orbits around the focal world without running through the label row.
    const links=guided?sorted.slice(1).map((_,i)=>[i,i+1]):({
      2:[[0,1]],3:[[0,1],[1,2],[2,0]],4:[[0,1],[1,3],[3,2],[2,0]],
      5:[[0,2],[2,1],[1,4],[4,3],[3,0]],
      6:[[0,3],[3,2],[2,1],[1,5],[5,4],[4,0]]
    })[coords.length];
    for(const [j,[first,last]] of links.entries()){
      const a=sorted[first],b=sorted[last],x=a.x,y=a.y,u=b.x,v=b.y;
      const len=Math.max(1,Math.hypot(x-u,y-v));
      const bend=Math.min(88,len*(guided?.166:.201))*(guided&&j%2?1:-1);
      const cx=(x+u)/2-bend*(v-y)/len,cy=(y+v)/2+bend*(u-x)/len;
      const curve=document.createElementNS(line.namespaceURI,'path');
      curve.setAttribute('d','M'+x+' '+y+' Q'+cx+' '+cy+' '+u+' '+v);
      if(guided)curve.setAttribute('class','guided');
      else if(isSaved())curve.setAttribute('class','constellation');
      line.append(curve);
      curves.push({a,b,cx,cy,duration:7500+j*750,phase:(.44+j*.304)%1});
    }
    return placed;
  }
  function stopFlight(){
    clearTimeout(flightTimer);
    sky.classList.remove('orbital-shift');
  }
  function refresh(list,position,tour=false,reset=false){
    const changed=all!==list,prev=selected;
    if(changed||reset){zoom=1;dx=dy=0;refreshButtons();}
    all=list;focus=position;guided=tour;
    selected=list[focus];
    if(byTopic)showTopics(false);
    mapSwitch.hidden=view.page==='tours'||!all.length;
    const start=guided?0:Math.floor(focus/6)*6;
    const page=all.slice(start,start+6);
    const newPage=changed||page.length!==visible.length||page.some((p,i)=>p!==visible[i]);
    if(newPage){
      stopFlight();
      visible=page;
      orbitOrder=page.map((_,i)=>i);
      planets.replaceChildren();
      nodes=visible.map((item,i)=>{
        const el=text('button',null,'world intro'+(ringed(item.body)?' is-ring':''));
        el.type='button';el.setAttribute('aria-label','Visit '+item.name);
        el.title=item.name;
        el.style.setProperty('--glow',hues[item.body]);
        el.style.animationDelay=(i*35)+'ms';
        const body=text('span',null,'body');
        const img=item.body===0?new Image():planetImage(item.body);
        if(item.body===0){
          img.className='planet atlas-earth';img.alt='';img.draggable=false;
          img.src=heroEarth;
          img.onerror=()=>{img.onerror=null;img.classList.remove('atlas-earth');img.src=asset('assets/planets/0.webp')};
          el.classList.add('terrestrial');
        }
        body.append(img);
        const label=text('span',item.name,'name');
        el.append(body,text('span',null,'halo'),label);
        el.addEventListener('click',e=>{if(!moved||e.detail===0)pick(start+i,selected===item)});
        el.addEventListener('animationend',e=>{if(e.target===el)el.classList.remove('intro')});
        planets.append(el);return el;
      });
    }
    const target=orbitOrder.indexOf(visible.indexOf(selected));
    if(target>0){
      [orbitOrder[0],orbitOrder[target]]=[orbitOrder[target],orbitOrder[0]];
      if(!newPage&&prev!==selected&&!paused&&!contacts.size){
        stopFlight();sky.classList.add('orbital-shift');
        flightTimer=setTimeout(stopFlight,500);
      }
    }
    clearTip();sizeCanvas();
  }
  function sizeCanvas(){
    const rect=sky.getBoundingClientRect();
    width=Math.max(1,rect.width);height=Math.max(1,rect.height);
    const top=byTopic?height:$('selection').hidden?height*.81:$('selection').offsetTop;
    stage=Math.max(100,top-6);
    scale=Math.min(2,devicePixelRatio||1);
    for(const ctx of [field,light]){
      if(ctx.canvas.width!==Math.round(width*scale)||ctx.canvas.height!==Math.round(height*scale)){
        ctx.canvas.width=Math.round(width*scale);
        ctx.canvas.height=Math.round(height*scale);
        ctx.setTransform(scale,0,0,scale,0,0);
      }
    }
    constrain();queue();
  }
  function refreshButtons(){
    $('zoom-in').disabled=zoom>=3.2;
    $('zoom-out').disabled=zoom<=.78;
    $('center').title='Recenter galaxy ('+Math.round(zoom*100)+'%)';
  }
  function constrain(){
    dx=clamp(dx,-width*zoom*.49,width*zoom*.49);
    dy=clamp(dy,-height*zoom*.58,height*zoom*.42);
  }
  function zoomAt(next,x=width/2,y=height*.412){
    stopFlight();
    const z=clamp(next,.78,3.2);
    dx=(dx-(x-width*.5))*z/zoom+x-width*.5;
    dy=(dy-(y-height*.412))*z/zoom+y-height*.412;
    zoom=z;constrain();clearTip();refreshButtons();queue();
  }
  function reset(){stopFlight();zoom=1;dx=dy=0;clearTip();refreshButtons();queue()}
  function near(x,y,r=6) {
    let best=null,min=r*r;
    const bx=Math.floor(x/24),by=Math.floor(y/24);
    for(let i=bx-1;i<=bx+1;i++)for(let j=by-1;j<=by+1;j++){
      for(const star of starsByCell.get(i+j*4096)||[]){
        const q=(star.x-x)**2+(star.y-y)**2;
        if(q<=min) {best=star;min=q;}
      }
    }
    return best;
  }
  function clearTip(){
    if(lastTarget){lastTarget=null;tip.hidden=true;sky.style.cursor='';drawLight()}
  }
  function position(e){
    const rect=sky.getBoundingClientRect();
    return {x:e.clientX-rect.left,y:e.clientY-rect.top};
  }
  function hover(e){
    if(e.pointerType==='touch')return clearTip();
    const {x,y}=position(e);
    if(!paused){hoverX=clamp((.5-x/width)*20,-10,10);hoverY=clamp((.5-y/height)*14,-7,7)}
    if(e.target.closest('.world,.topic-point'))return clearTip();
    if(y>stage+20&&x<width*.74)return clearTip();
    const s=near(x,y,all.length<600?9:4);
    if(!s)return clearTip();
    if(lastTarget!==s){
      lastTarget=s;
      tip.replaceChildren(text('strong',s.item.name),text('small',s.item.topic+' · '+s.item.caption));tip.hidden=false;
      tip.style.left=clamp(s.x+15,8,width-tip.offsetWidth-12)+'px';
      tip.style.top=clamp(s.y-60,8,height-60)+'px';
      sky.style.cursor='pointer';drawLight();
    }
  }
  function gestureStart(){
    const [p,q]=contacts.values();
    if(!p)return;
    const midX=q?(p.x+q.x)/2:p.x,midY=q?(p.y+q.y)/2:p.y;
    panStart={x:midX,y:midY,dx,dy,zoom,length:q?Math.max(1,Math.hypot(p.x-q.x,p.y-q.y)):1};
  }
  sky.addEventListener('pointerdown',e=>{
    if(e.button!==0||contacts.size>=2)return;
    if(!contacts.size)moved=false;
    stopFlight();
    contacts.set(e.pointerId,position(e));clearTip();
    (e.target.closest('.world,.topic-point')||sky).setPointerCapture(e.pointerId);
    gestureStart();
  });
  sky.addEventListener('pointermove',e=>{
    if(!contacts.has(e.pointerId))return hover(e);
    contacts.set(e.pointerId,position(e));
    const [p,q]=contacts.values(),start=panStart;
    if(q){
      const l=Math.hypot(p.x-q.x,p.y-q.y);
      const z=clamp(start.zoom*l/start.length,.78,3.2);
      dx=(start.dx-(start.x-width*.5))*z/start.zoom+(p.x+q.x)/2-width*.5;
      dy=(start.dy-(start.y-height*.412))*z/start.zoom+(p.y+q.y)/2-height*.412;
      zoom=z;moved=true;refreshButtons();
    }else{
      if(Math.hypot(p.x-start.x,p.y-start.y)>5)moved=true;
      if(!moved)return;
      dx=start.dx+p.x-start.x;dy=start.dy+p.y-start.y;
    }
    sky.classList.add('grabbing');
    constrain();queue();
  });
  function pointerEnd(e){
    if(!contacts.has(e.pointerId))return;
    contacts.delete(e.pointerId);
    if(contacts.size) {gestureStart();return;}
    sky.classList.remove('grabbing');
    if(!moved&&e.type==='pointerup'&&!e.target.closest('.world,.topic-point')){
      const {x,y}=position(e);
      if(y>stage&&x<width*.74)return;
      const star=near(x,y,e.pointerType==='touch'?13:6);
      if(star)pick(all.indexOf(star.item),false,true);
    }
  }
  sky.addEventListener('pointerup',pointerEnd);
  sky.addEventListener('pointercancel',pointerEnd);
  sky.addEventListener('lostpointercapture',pointerEnd);
  sky.addEventListener('pointerleave',()=>{clearTip();hoverX=hoverY=0});
  topicLayer.addEventListener('click',e=>{
    if(moved&&e.detail!==0){e.stopPropagation();e.preventDefault()}
  },true);
  sky.addEventListener('wheel',e=>{
    if(e.ctrlKey&&Math.abs(e.deltaY)>50)return;
    e.preventDefault();
    const {x,y}=position(e);
    const delta=e.deltaY*(e.deltaMode===1?18:e.deltaMode===2?height:1);
    zoomAt(zoom*Math.exp(-clamp(delta,-200,200)*.00165),x,y);
  },{passive:false});
  sky.addEventListener('dblclick',e=>{
    if(e.target===sky){const {x,y}=position(e);zoomAt(zoom>=2?1:zoom*1.5,x,y)}
  });
  $('zoom-in').onclick=()=>zoomAt(zoom*1.24);
  $('zoom-out').onclick=()=>zoomAt(zoom/1.24);
  $('center').onclick=reset;
  const observer=new ResizeObserver(sizeCanvas);
  observer.observe(sky);observer.observe($('selection'));
  let savedSignature='';
  new MutationObserver(()=>{
    const signature=[...view.saved].join('|');
    if(savedSignature!==signature){savedSignature=signature;queue()}
  }).observe($('star'),{attributes:true,attributeFilter:['aria-pressed']});
  document.fonts?.ready.then(sizeCanvas);
  return {refresh,reset,pause,resize:sizeCanvas};
}

