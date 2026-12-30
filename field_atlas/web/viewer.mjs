import {D,round,clamp,wrap,esc} from '../lib/core.mjs';
import {basis,pick,project,paintGlobe,surfaceData} from '../lib/globe.mjs';
import {subsolar} from '../lib/sky.mjs';
import {worldSvg,skySvg,starfield} from '../lib/visual.mjs';
import {arc} from '../lib/geometry.mjs';
import {$,icon,degree,entry,km} from './widgets.mjs';

export function viewer(atlas,data,state,changePlace) {
  const surface=surfaceData(data.earth,data.places.cities);
  const canvas=$('planet'),ctx=canvas.getContext('2d',{alpha:true});
  const handle=$('control-surface');
  let view,center,frame=0,cacheKey='',snapshot,flat=false;
  const bg='<svg viewBox="0 0 1000 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'+starfield(1000,900,1250)+
    '<g fill="#d7dcff" opacity=".7">'+[[102,195],[823,670],[925,321],[259,731],[720,119],[104,568],[441,812]].map(([x,y])=>
      '<path transform="translate('+x+' '+y+')" d="M-6,0 Q0,-.25 0,-7 Q0,.1 6,0 Q0,.25 0,7 Q0,-.1 -6,0Z"/>').join('')+'</g></svg>';
  $('space').innerHTML=bg;
  function aim() {
    const p=state.p;
    center={lat:clamp(p.lat*.70,-80,80),lon:wrap(p.lon-18)};
    if(state.view==='route') {
      const to=state.stops.at(-1);
      try {center=arc(p,to).at(.5);} catch {}
    }
    view=basis(center);
  }
  function paint(fast=false) {
    const n=fast?260:clamp(Math.round(canvas.clientWidth*(window.devicePixelRatio||1)*1.2),440,960);
    if(!snapshot || snapshot.width!==n) {
      canvas.width=canvas.height=n;snapshot=ctx.createImageData(n,n);
    }
    paintGlobe(surface,view,subsolar(state.ms),n,snapshot.data);
    ctx.putImageData(snapshot,0,0);
    const q=project(state.p,view),pin=$('pin-label');
    let layers='';
    if(state.view==='route') {
      const points=state.stops;
      for(let i=1;i<points.length;i++) {
        const leg=arc(points[i-1],points[i]);
        const k=Math.max(8,Math.ceil(leg.km/85));
        let path='',inside=false;
        for(let j=0;j<=k;j++) {
          const pos=project(leg.at(j/k),view);
          if(pos.z<0) {inside=false;continue;}
          path+=(inside?'L':'M')+round(270+pos.x*270,2)+' '+round(270+pos.y*270,2);
          inside=true;
        }
        layers+='<path d="'+path+'" fill="none" stroke="#342544" stroke-width="6" opacity=".65"/>'+
          '<path d="'+path+'" stroke="#ffdc9d" fill="none" stroke-width="3.4" stroke-linecap="round"/>';
      }
      for(const [i,p] of points.entries()) {
        const a=project(p,view);
        if(a.z<=0) continue;
        layers+='<g transform="translate('+(270+270*a.x)+' '+(270+270*a.y)+')"><circle r="12" fill="#101b34" stroke="#fff1c8" stroke-width="2"/>'+
          '<text fill="#ffead1" y="5" text-anchor="middle" font-size="15" font-weight="600">'+(i+1)+'</text></g>';
      }
    } else if(q.z>0) {
      layers+='<g transform="translate('+(270+q.x*270)+' '+(270+q.y*270)+')">'+
        '<circle r="18" fill="#6af3ed" fill-opacity=".16" stroke="#8ffef5" stroke-opacity=".35"/>'+
        '<circle r="9.5" fill="#0c3342" stroke="#f2ffed" stroke-width="2.4"/><circle r="5" fill="#8dfce3"/></g>';
    }
    $('markers').innerHTML=layers;
    pin.hidden=q.z<.14 || state.view==='route';
    pin.textContent=state.p.name;
    pin.style.left=clamp((q.x+1)*50,8,92)+'%';pin.style.top=(q.y+1)*50+'%';
    canvas.setAttribute('aria-label','Day and night on Earth. Center '+degree(center.lat,center.lon));
  }
  function queue(fast) {
    cancelAnimationFrame(frame);
    frame=requestAnimationFrame(()=>{frame=0;if(state.view!=='sky' && !(flat&&state.view==='route')) paint(fast);});
  }
  function draw(reset=false,fast=false) {
    const sky=state.view==='sky',route=state.view==='route',map=route&&flat;
    if(!view || reset) aim();
    $('map-pick').hidden=true;
    $('globe').hidden=sky||map;$('sky-view').hidden=!sky;$('flat-view').hidden=!map;
    $('hero-title').textContent=sky?'Sky overhead':route?'Direct route':'Solar illumination';
    $('hint').textContent=sky?'East is left · Tap to identify':map?'Dark shading shows night':'Drag to rotate · Tap to explore';
    $('coordinates').textContent=route?state.stops.length+' stops':degree(state.p.lat,state.p.lon);
    $('stage-action').innerHTML=sky?icon('star')+'Choose target':route?icon(map?'earth':'map')+(map?'Globe':'World map'):icon('locate')+'Recenter';
    const key=[state.view,state.p.lat,state.p.lon,state.ms,state.target,state.stops.map(x=>x.lat+','+x.lon).join(' '),flat].join('|');
    if(sky) {
      if(key!==cacheKey) $('sky-view').innerHTML=skySvg(atlas.sky,state.p,state.ms,{focus:state.target,compact:true,maxMagnitude:5.5});
    } else if(map) {
      if(key!==cacheKey) $('flat-view').innerHTML=worldSvg(data.earth,state.stops,state.ms);
    } else queue(fast);
    cacheKey=key;
  }
  let start=null;
  handle.onpointerdown=e=>{
    if(e.button!==0 || start) return;
    const r=handle.getBoundingClientRect();
    handle.setPointerCapture(e.pointerId);start={id:e.pointerId,x:e.clientX,y:e.clientY,r,where:{...center},moved:false};
    $('map-pick').hidden=true;
  };
  handle.onpointermove=e=>{
    if(!start || e.pointerId!==start.id) return;
    const dx=e.clientX-start.x,dy=e.clientY-start.y;
    if(!start.moved && Math.hypot(dx,dy)<5) return;
    start.moved=true;
    center={lat:clamp(start.where.lat+dy*150/start.r.height,-89,89),lon:wrap(start.where.lon-dx*165/start.r.width)};
    view=basis(center);queue(true);
  };
  handle.onpointercancel=()=>{start=null;queue(false);};
  handle.onpointerup=e=>{
    if(!start || start.id!==e.pointerId) return;
    const {moved,r}=start;start=null;
    if(moved) {queue(false);return;}
    const point=pick(2*(e.clientX-r.left)/r.width-1,2*(e.clientY-r.top)/r.height-1,view);
    if(!point) return;
    const close=atlas.world.nearby(point,{limit:1}).places[0],container=$('map-pick');
    const valid=close && close.km<=250;
    container.innerHTML=(valid?'<button data-use="id">'+esc(close.name)+' · '+km(close.km)+' away</button>':'')+
      '<button data-use="point">'+(valid?'Exact point':degree(point.lat,point.lon))+' · UTC</button>'+
      '<button class="circle" aria-label="Cancel point selection">'+icon('close')+'</button>';
    container.hidden=false;
    container.onclick=event=>{
      const button=event.target.closest('button');
      if(!button) return;
      container.hidden=true;
      if(button.dataset.use==='id') changePlace(close.id);
      if(button.dataset.use==='point') changePlace({lat:round(point.lat,5),lon:round(point.lon,5),zone:'UTC',name:'Selected point'});
    };
  };
  handle.onkeydown=e=>{
    const pair={ArrowUp:[9,0],ArrowDown:[-9,0],ArrowLeft:[0,-10],ArrowRight:[0,10]}[e.key];
    if(e.key==='Home') {aim();queue(false);return;}
    if(!pair) return;
    e.preventDefault();
    center={lat:clamp(center.lat+pair[0],-89,89),lon:wrap(center.lon+pair[1])};
    view=basis(center);queue(false);
  };
  $('stage-action').onclick=()=>{
    if(state.view==='sky') {
      if($('scene').parentElement.classList.contains('full')) $('expand').click();
      $('target-input').focus();$('target-input').select();return;
    }
    if(state.view==='route') flat=!flat;
    draw(true);
  };
  $('expand').onclick=()=>{
    const full=$('scene').parentElement.classList.toggle('full');
    $('expand').innerHTML=icon(full?'close':'expand');
    $('expand').setAttribute('aria-label',full?'Close enlarged map':'Enlarge map');
    document.body.style.overflow=full?'hidden':'';
    draw();
  };
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape' && !document.querySelector('dialog[open]') && $('scene').parentElement.classList.contains('full')) $('expand').click();
  });
  window.addEventListener('resize',()=>queue(false));
  return {draw,settle:()=>queue(false)};
}
