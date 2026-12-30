import {VERSION,iso,esc,round,demand,clamp,DAY} from '../lib/core.mjs';
import {createAtlas,safeError} from '../lib/engine.mjs';
import {pickLocal,local,localChoices,checkZone} from '../lib/time.mjs';
import {horizontal,sun,moon,phase,compass,planets} from '../lib/sky.mjs';
import {observing,compareNights} from '../lib/events.mjs';
import {bestOrder} from '../lib/geometry.mjs';
import {journey} from '../lib/survey.mjs';
import {phaseGlyph} from '../lib/visual.mjs';
import {viewer} from './viewer.mjs';
import {dayline} from './dayline.mjs';
import {toolLibrary} from './library.mjs';
import {observatory} from './observing.mjs';
import {fieldPack} from '../lib/pack.mjs';
import {$,icon,initIcons,duration,when,km,bearing,region,entry,metric,degree,windowText,notify,showDialog,download,message} from './widgets.mjs';

export function boot() {
  const data=JSON.parse($('facts').textContent);
  const api=createAtlas(data);
  const {world,sky}=api;
  const initial=world.resolve(1850147);
  const today=local(Date.now(),initial.zone).slice(0,10);
  const date=today>'2049-12-31'||today<'2000-01-01'?'2026-06-21':today;
  const state={p:initial,date,time:'16:30',ms:pickLocal(date,'16:30',initial.zone),view:'earth',target:'Sirius',
    speed:870,stops:[initial,world.resolve(5809844)],fold:'',minAltitude:20};
  const loc=p=>p.id??{name:p.name,lat:p.lat,lon:p.lon,zone:p.zone};
  const args=()=>({place:loc(state.p),date:state.date});
  const current=()=>({place:loc(state.p),at:iso(state.ms)});
  const routeArgs=()=>({places:state.stops.map(loc)});
  let picking=0,choices=[],valid=true,scrubFrame=0;
  initIcons();
  $('date').value=state.date;$('time').value=state.time;
  $('zones').innerHTML=[...new Set(['UTC',...data.places.zones])].map(z=>'<option value="'+esc(z)+'"></option>').join('');
  $('targets').innerHTML=sky.items.filter(t=>t.kind!=='sun').map(t=>'<option value="'+esc(t.name)+'"></option>').join('');
  const lib=toolLibrary(api,state,loc),timeline=dayline(state);
  const globe=viewer(api,data,state,id=>{picking=0;select(id);});
  // A local embedding may use this in-process interface. It has no disk or
  // network privileges, and the public metadata is returned as a detached copy.
  const copy=v=>JSON.parse(JSON.stringify(v));
  Object.defineProperty(window,'PocketField',{value:Object.freeze({
    version:VERSION,list:()=>copy(api.list()),get:n=>copy(api.get(n)),search:q=>copy(api.search(q)),
    plan:(q,c={})=>copy(api.plan(q,copy(c))),call:async(n,a)=>copy(await api.call(n,copy(a))),
    ask:async(q,c={})=>copy(await api.ask(q,copy(c))),flow:async v=>copy(await api.flow(copy(v))),
    pack:async v=>fieldPack(api,copy(v))
  })});
  function formTime(ms) {
    const stamp=local(ms,state.p.zone);
    $('date').value=stamp.slice(0,10);$('time').value=stamp.slice(11,16);
    const list=localChoices($('date').value,$('time').value,state.p.zone);
    $('fold').value=list.kind==='fold'?(Math.abs(Date.parse(list.choices[0].utc)-ms)<60000?'earlier':'later'):'';
  }
  function reflect(reset=false,fast=false) {
    const p=state.p,day=$('date').value,time=$('time').value;
    $('city').textContent=p.name;
    $('region').textContent=[region(p),p.zone.replaceAll('_',' ')].filter(Boolean).join(' · ');
    $('main').dataset.mode=state.view;
    document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===state.view)));
    $('fold-wrap').hidden=true;
    $('light-graph').hidden=state.view==='route';
    try {
      const options=localChoices(day,time,p.zone);
      $('fold-wrap').hidden=options.kind!=='fold';
      const fold=options.kind==='fold'?$('fold').value:'';
      if(options.kind!=='fold') $('fold').value='';
      const ms=pickLocal(day,time,p.zone,fold);
      Object.assign(state,{date:day,time,ms,fold});
      const stamp=local(ms,p.zone);
      $('region').textContent=[region(p),p.zone.replaceAll('_',' '),'UTC'+stamp.slice(-6)].filter(Boolean).join(' · ');
      if(state.view==='earth') earthPanel(timeline.draw());
      if(state.view==='sky') {timeline.draw();skyPanel();}
      if(state.view==='route') routePanel();
      globe.draw(reset,fast);
      message('invalid','');valid=true;
    } catch(e) {
      valid=false;message('invalid',safeError(e).message);
    }
    $('main').classList.toggle('invalid',!valid);
    for(const id of ['primary','more','open-exports','tools','footer-tools']) $(id).disabled=!valid;
    for(const area of document.querySelectorAll('main .panel,main .stage')) area.inert=!valid;
  }
  function stat(ico,label,value) {
    return '<div class="stat">'+icon(ico)+'<small>'+esc(label)+'</small><b>'+esc(value)+'</b></div>';
  }
  function primary(iconName,title,action) {
    $('primary').innerHTML=icon(iconName)+esc(title);$('primary').onclick=action;
  }
  function globeMoon(m) {
    return '<svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">'+phaseGlyph(16,16,12,m.litPercent,m.waxing)+'</svg>';
  }
  function earthPanel(info) {
    const {solar,darkness,light,moon:lunar}=info,m=phase(state.ms),at=horizontal(state.ms,state.p,sun(state.ms));
    const a=solar.standard.events.find(v=>v.type==='rise'),b=solar.standard.events.find(v=>v.type==='set');
    const sunState=solar.standard.state==='always_above'?'Above all day':solar.standard.state==='always_below'?'Below all day':'No crossing';
    const dark=darkness?.windows.slice().sort((u,v)=>v.minutes-u.minutes)[0];
    const moonText=lunar.standard.events.map(v=>(v.type==='rise'?'Rise ':'Set ')+when(v.local)).join(' · ');
    $('readings').innerHTML='<div class="stats">'+stat('rise','Sunrise',a?when(a.local):'—')+stat('set','Sunset',b?when(b.local):'—')+'</div>'+
      metric(globeMoon(m),m.name,moonText||'No lunar crossing today',round(m.litPercent,1)+'%','illuminated')+
      metric(icon('star'),'Moonless dark sky',dark?duration(dark.minutes)+' · longest window':darkness?'No qualifying interval':'Night calculation unavailable',windowText(dark))+
      metric(icon('sun'),'Sun at '+state.time,a||b?'True bearing '+bearing(at.az)+' '+(compass(at.az)??''):sunState,round(at.alt,1)+'°','altitude');
    primary('guide','Save field guide',()=>generate('guide'));
    const golden=light.golden.map(windowText).join('  ·  ')||'No crossings in this band';
    $('extras').innerHTML='<div class="split"><span class="eyebrow">Golden light</span><button class="text-button" type="button" id="photo">View times '+icon('arrow')+'</button></div>'+
      '<p>'+esc(golden)+'</p>';
    $('photo').onclick=()=>lib.open('field.light_windows',args());
  }
  const optics=observatory(api,state,current,name=>{
    state.target=name;reflect();
  },()=>valid);
  function skyPanel() {
    const {p,date,ms,target,minAltitude}=state;
    const body=sky.target(target),at=horizontal(ms,p,body.equ(ms));
    const sunAlt=horizontal(ms,p,sun(ms)).alt;
    const candidates=sky.above(ms,p,{minAltitude:8,maxMagnitude:1.1})
      .filter(v=>v.kind!=='sun' && !['Neptune','Uranus'].includes(v.name));
    let best=null,explanation='';
    try {
      const report=observing(p,date,body,{minAltitude});
      best=report.windows.slice().sort((a,b)=>b.minutes-a.minutes)[0];
      if(!best) explanation=({target_too_low:'Too low',no_darkness:'No darkness',no_overlap:'No overlap'})[report.reason]||'No window';
    } catch(e) {explanation='Outside night range';}
    const options=[...new Set([target,...candidates.map(v=>v.name),'Moon','Jupiter','Sirius'])].slice(0,5);
    $('readings').innerHTML='<div class="select-target"><label>Observing target<input id="target-input" list="targets" value="'+esc(target)+
      '" autocomplete="off" maxlength="64"></label><button id="choose-target" class="border-button" type="button">Locate</button></div>'+
      '<div class="tags">'+options.map(n=>'<button type="button" data-star="'+esc(n)+'" class="'+(n===target?'on':'')+'">'+esc(n)+'</button>').join('')+'</div>'+
      '<div class="optics"><button id="open-objects" class="border-button" type="button">'+icon('search')+'Find objects</button>'+
      '<button id="open-finder" class="border-button" type="button">'+icon('locate')+'Finder chart</button></div>'+
      metric(icon('compass'),(body.catalogSource && body.name!==body.label?body.label+' · ':'')+body.name+' now',at.alt<0?'Below the horizon':sunAlt>-.833?'Above horizon in daylight':'Geometric position',
        round(at.alt,1)+'° high',bearing(at.az)+' '+(compass(at.az)??''))+
      metric(icon('star'),'Observing window','Above '+minAltitude+'° · Sun below −12°',best?windowText(best):explanation,best?'Peak '+when(best.best.local):'');
    const choose=text=>{
      try {
        const t=sky.target(text);
        demand(t.kind!=='sun','TARGET','Choose a night target. Do not look directly at the Sun.');
        state.target=t.name;reflect();
      } catch(e) {notify(safeError(e).message);}
    };
    $('choose-target').onclick=()=>choose($('target-input').value);
    $('open-objects').onclick=()=>optics.browse();
    $('open-finder').onclick=()=>optics.finder();
    $('target-input').onkeydown=e=>{if(e.key==='Enter') choose(e.target.value);};
    $('readings').querySelectorAll('[data-star]').forEach(b=>b.onclick=()=>choose(b.dataset.star));
    primary('star','Save sky chart',()=>generate('sky'));
    $('extras').innerHTML='<div class="split"><span class="eyebrow">Next seven nights</span><button type="button" id="compare" class="text-button">Compare '+icon('arrow')+'</button></div>'+
      '<div id="compare-list"><p>Find the longest window for '+esc(body.name)+' this week.</p></div>';
    $('compare').onclick=()=>{
      try {
        const result=compareNights(p,date,7,body,{minAltitude});
        const times=result.dates.slice().sort((a,b)=>a.date.localeCompare(b.date));
        $('compare-list').innerHTML='<div class="nights">'+times.map(item=>'<button type="button" data-night="'+item.date+'" title="'+
          item.date+'"><span>'+item.date.slice(5)+'</span><b>'+Math.round(item.longest?.minutes||0)+'m</b></button>').join('')+'</div><p>'+
          (result.bestDate?'Longest window on '+result.bestDate:'No qualifying window this week')+'</p>';
        $('compare-list').querySelectorAll('button').forEach(b=>b.onclick=()=>{$('date').value=b.dataset.night;reflect();});
      } catch(e) {notify(safeError(e).message);}
    };
  }
  function routePanel() {
    const {stops,ms,speed}=state;
    const trip=journey(stops,ms,speed);
    const legs=stops.map((p,i)=>'<li class="row"><span class="stop-id">'+(i+1)+'</span>'+
      '<button class="stop-name" data-stop="'+i+'"><b>'+esc(p.name)+'</b><small>'+
      (i?'Arrive ':'Depart ')+trip.stops[i].arrive.local.slice(5,16).replace('T',' ')+' local</small></button>'+
      (i?'<button type="button" class="circle" data-up="'+i+'" aria-label="Move stop '+(i+1)+' earlier">'+icon('up')+'</button>':'')+
      (stops.length>2?'<button type="button" class="circle" data-remove="'+i+'" aria-label="Remove stop '+(i+1)+'">'+icon('close')+'</button>':'')+'</li>').join('');
    $('readings').innerHTML='<h3 class="split"><span>Direct itinerary</span><button type="button" id="add-stop" class="text-button" '+(stops.length>=12?'disabled':'')+'>'+icon('plus')+' Add stop</button></h3>'+
      '<ol class="stops">'+legs+'</ol><div class="pair"><label>Speed (km/h)<input id="speed" type="number" min="40" max="2000" step="any" value="'+speed+'"></label>'+
      '<button type="button" class="border-button" id="optimize">'+(stops.length===2?'Swap ends':'Optimize order')+'</button></div>'+
      '<div class="divided"><div class="split"><strong class="leg-total">'+km(trip.totalKm)+'</strong><span>'+duration(trip.elapsedMinutes)+'</span></div>'+
      '<p class="caption">'+duration(trip.travelDaylightMinutes)+' in daylight · '+duration(trip.travelNightMinutes)+' at night</p></div>';
    $('speed').onchange=e=>{
      const n=Number(e.target.value);
      if(n<40 || n>2000 || !Number.isFinite(n)) {e.target.value=state.speed;notify('Choose a speed from 40 to 2,000 km/h.');return;}
      state.speed=n;reflect();
    };
    $('add-stop').onclick=()=>openPlace(stops.length);
    $('readings').querySelectorAll('[data-stop]').forEach(b=>b.onclick=()=>openPlace(+b.dataset.stop));
    $('readings').querySelectorAll('[data-up]').forEach(b=>b.onclick=()=>{
      const i=+b.dataset.up,arr=[...stops];
      [arr[i-1],arr[i]]=[arr[i],arr[i-1]];setRoute(arr);
    });
    $('readings').querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>setRoute(stops.filter((_,i)=>i!==+b.dataset.remove)));
    $('optimize').onclick=()=>{
      if(stops.length===2) return setRoute([...stops].reverse());
      const result=bestOrder(stops);
      setRoute(result.ordered);notify(result.savedKm>0?km(result.savedKm)+' shorter, with the same start.':'This order is already shortest.');
    };
    primary('map','Save map',()=>generate('route'));
    $('extras').innerHTML='<p>Great-circle paths at constant speed. Arrival clocks use each stop’s local time zone. No roads, weather or stopovers.</p>';
  }
  function setRoute(list) {
    try {
      demand(list.length>=2 && list.length<=12,'STOPS','Choose two to twelve stops.');
      journey(list,state.ms,state.speed);
      const changed=state.p!==list[0];
      state.stops=list;state.p=list[0];
      if(changed) formTime(state.ms);
      reflect(true);
    } catch(e) {notify(safeError(e).message);}
  }
  function select(value) {
    try {
      const p=world.resolve(value);checkZone(p.zone);
      const list=state.stops.slice();
      if(state.view==='route') {
        list[picking]=p;
        demand(list.length<=12,'STOPS','Use at most 12 stops.');
        journey(list,state.ms,state.speed);
        setRoute(list);
      } else {
        state.p=p;list[0]=p;
        if(p.id && list[1]?.id===p.id) list[1]=world.resolve(p.id===1850147?5809844:1850147);
        state.stops=list;$('fold').value='';reflect(true);
      }
      $('place-dialog').close();
    } catch(e) {if($('place-dialog').open) message('place-error',safeError(e).message);else notify(safeError(e).message);}
  }
  function searchPlace() {
    message('place-error','');
    const q=$('place-query').value.trim();
    try {
      choices=q?world.find(q,{limit:10}).hits:[1850147,5809844,3413829,2988507,2147714,5128581].map(world.resolve);
      $('matches').innerHTML=choices.map((p,i)=>entry(p.name,region(p)+' · '+p.zone,'data-place="'+i+'"',
        '<span class="code">'+esc(p.country)+'</span>')).join('')||'<p class="caption">No indexed match. Try a shorter name or exact coordinates.</p>';
    } catch(e) {choices=[];$('matches').replaceChildren();message('place-error',safeError(e).message);}
  }
  function openPlace(index=0) {
    picking=index;
    $('place-query').value='';$('manual').open=false;
    $('place-title').textContent=index===state.stops.length?'Add a stop':state.view==='route'?'Change stop '+(index+1):'Find a place';
    $('lat').value='';$('lon').value='';$('zone').value='UTC';
    searchPlace();showDialog('place-dialog');$('place-query').focus();
  }
  $('place-query').oninput=searchPlace;
  $('place-query').onkeydown=e=>{
    if(e.key!=='Enter' || !choices.length) return;
    const exact=choices.filter(p=>p.match==='exact');
    if(exact.length===1) select(exact[0].id);
    else if(choices.length===1) select(choices[0].id);
    else message('place-error','Select a place from the matching locations.');
  };
  $('matches').onclick=e=>{const b=e.target.closest('[data-place]');if(b) select(choices[+b.dataset.place].id);};
  $('use-point').onclick=()=>{
    if(!$('lat').value || !$('lon').value) return message('place-error','Supply both latitude and longitude.');
    const p={lat:+$('lat').value,lon:+$('lon').value,zone:$('zone').value.trim()||'UTC',name:'Custom point'};
    if(!Number.isFinite(p.lat) || !Number.isFinite(p.lon) || Math.abs(p.lat)>90 || Math.abs(p.lon)>180)
      return message('place-error','Latitude must be within ±90° and longitude within ±180°.');
    select(p);
  };
  $('location').onclick=()=>openPlace(0);
  $('date').onchange=$('time').onchange=()=>{$('fold').value='';reflect();};
  $('fold').onchange=()=>reflect();
  $('now').onclick=()=>{formTime(Date.now());reflect();};
  $('scrub').oninput=()=>{
    cancelAnimationFrame(scrubFrame);
    const t=timeline.read().day.start+Number($('scrub').value)*60000;
    scrubFrame=requestAnimationFrame(()=>{formTime(t);reflect(false,true);});
  };
  $('scrub').onchange=()=>requestAnimationFrame(globe.settle);
  $('about').onclick=$('sources').onclick=()=>showDialog('about-dialog');
  document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{
    state.view=b.dataset.view;
    reflect(true);
    if(window.innerWidth<=770) window.scrollTo(0,0);
  });
  const exports=[
    ['guide','Field guide','Printable local day, night, Moon and sky','HTML',()=>['field.field_guide',
      {...args(),time:state.time,target:state.target,...(state.fold?{fold:state.fold}:{})}]],
    ['sky','Overhead sky chart','Named stars and planets at this time','SVG',()=>['field.star_chart',{...current(),target:state.target}]],
    ['finder','Finder chart','12° detail centered on the current target','SVG',()=>['field.finder_chart',{...current(),target:state.target}]],
    ['target','Observing calendar','Selected target above 20° with Sun below −12°','ICS',()=>['field.calendar',{...args(),target:state.target,mode:'target'}]],
    ['dark','Moonless night','Dark intervals with the Moon below the horizon','ICS',()=>['field.calendar',{...args(),mode:'dark'}]],
    ['golden','Golden light','Photography windows when the Sun is −4° to 6°','ICS',()=>['field.calendar',{...args(),mode:'golden'}]],
    ['blue','Blue light','Photography windows when the Sun is −6° to −4°','ICS',()=>['field.calendar',{...args(),mode:'blue'}]],
    ['days','Light almanac','30 days of local daylight and lunar data','CSV',()=>['field.light_almanac',{...args(),days:30}]],
    ['route','World route map','Numbered stops and solar shading','SVG',()=>['field.route_map',{...routeArgs(),at:iso(state.ms)}]],
    ['gis','Direct route geometry','Great-circle path and named waypoints','GeoJSON',()=>['field.route_geojson',routeArgs()]]
  ];
  async function generate(id) {
    if(!valid) return;
    message('export-error','');
    try {
      const [tool,input]=exports.find(r=>r[0]===id)[4]();
      const {result}=await api.call(tool,input);
      download(result.file);
      if($('export-dialog').open) $('export-dialog').close();
      notify('Prepared '+result.file.filename+' · SHA-256 '+result.file.sha256.slice(0,10)+'…');
    } catch(e) {
      if($('export-dialog').open) message('export-error',safeError(e).message);
      else notify(safeError(e).message);
    }
  }
  let packURL='',downloadSession=0;
  function clearPack() {
    downloadSession++;
    if(packURL) {URL.revokeObjectURL(packURL);packURL='';}
    message('pack-status','');$('save-pack').disabled=false;
  }
  $('export-dialog').onclose=clearPack;
  $('save-pack').onclick=async()=>{
    if(!valid) return;
    clearPack();message('export-error','');
    const id=downloadSession;
    $('save-pack').disabled=true;
    message('pack-status','Building and checking files on this device…');
    try {
      const pack=await fieldPack(api,{...args(),...routeArgs(),target:state.target,
        time:state.time,...(state.fold?{fold:state.fold}:{}),speedKph:state.speed});
      if(id!==downloadSession || !$('export-dialog').open) return;
      packURL=URL.createObjectURL(new Blob([pack.content],{type:pack.mediaType}));
      const skipped=pack.omitted.map(x=>x.arguments.mode).join(', ');
      $('pack-status').innerHTML=pack.files.length+' files · '+pack.bytes.toLocaleString()+' bytes'+
        (skipped?'<br>No window for '+esc(skipped)+'.':'')+
        '<br><a id="pack-link" rel="noopener">Download '+esc(pack.filename)+' again</a><code>SHA-256 '+pack.sha256+'</code>';
      const link=$('pack-link');link.href=packURL;link.download=pack.filename;link.click();
    } catch(e) {
      if(id===downloadSession) {message('pack-status','');message('export-error',safeError(e).message);}
    } finally {if(id===downloadSession) $('save-pack').disabled=false;}
  };
  $('more').onclick=$('open-exports').onclick=()=>{
    clearPack();
    message('export-error','');
    $('export-context').textContent=state.p.name+' · '+state.date+' · '+state.time+' local · '+state.target;
    const list=state.view==='route'?[...exports.slice(-2),...exports.slice(0,-2)]:exports;
    $('exports').innerHTML=list.map(([key,title,detail,type])=>entry(title,detail,'data-file="'+key+'"',
      '<span class="code">'+esc(type)+'</span>'+icon('download'))).join('');
    showDialog('export-dialog');
  };
  $('exports').onclick=e=>{const b=e.target.closest('[data-file]');if(b) generate(b.dataset.file);};
  reflect(true);
}
