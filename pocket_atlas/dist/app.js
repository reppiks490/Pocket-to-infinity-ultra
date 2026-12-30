'use strict';
const view = {
  items:[],catalog:null,results:[],pos:0,page:'galaxy',tour:null,expanded:false,
  saved:new Set(),scene:null,paused:reduced.matches||getLocal('still',false),
  get current(){return this.results[this.pos]},
  get touring(){return this.page==='tours'&&this.tour!==null},
  get browsingTours(){return this.page==='tours'&&!this.tour}
};
const atlasList=$('catalog'),search=$('query'),category=$('category'),kind=$('kind');
const dialog=$('dialog');
let previousFocus=null, renderKey='', rowFrame=0,rowHeight=76;
function readSaved() {
  const local=getLocal('favorites',[]);
  return new Set(Array.isArray(local)?local.filter(x=>typeof x==='string'):[]);
}
function syncSaved(){
  const count=view.saved.size+Studio.saved().length;
  $('saved-count').hidden=!count;
  $('saved-count').textContent=int(count);
  Studio.shelf();
  for(const node of document.querySelectorAll('#star,.save-tool')){
    const id=node.dataset.id||view.current?.id;
    const on=view.saved.has(id);
    node.setAttribute('aria-pressed',String(on));
    node.title=on?'Remove from saved (S)':'Save capability (S)';
    node.setAttribute('aria-label',on?'Remove from saved':'Save capability');
  }
}
function toggleSaved(item=view.current){
  if(!item)return;
  const on=!view.saved.has(item.id);
  if(on)view.saved.add(item.id);else view.saved.delete(item.id);
  const kept=setLocal('favorites',[...view.saved]);
  syncSaved();renderRows(true);
  if(view.page==='saved')filter(true);
  notify(!kept?'Only saved for this session':on?'Added to Saved':'Removed from Saved');
}
function shareURL(item){
  const url=location.protocol==='file:'?new URL(ATLAS):new URL(location.href);
  url.search='';url.hash=linkTarget(item);
  return url.href;
}
function linkTarget(item){
  if(!item)return '';
  return view.touring&&item===view.current?'tour/'+view.tour.id+'/'+(view.pos+1):item.id;
}
function setFragment(hash,push=false){
  if(location.hash.slice(1)===hash)return;
  const url=new URL(location.href);url.hash=hash;
  try{history[push?'pushState':'replaceState'](null,'',url)}catch{}
}
function updateAddress(item){setFragment(item?linkTarget(item):view.page==='galaxy'?'':view.page)}
function spaceIsMap(){return !['missions','studio'].includes(view.page)}
function preparePage(page) {
  if(dialog.open){previousFocus=null;dialog.close()}
  if(view.page==='missions')Missions.close();
  if(view.page==='studio')Studio.close();
  if(view.expanded)expandMap(false);
  setSheet(false);
  view.page=page;view.tour=null;
  document.body.classList.remove('in-tour');
  document.body.dataset.page=page;
  $('workspace').hidden=!spaceIsMap();
  $('studio-root').hidden=page!=='studio';
  $('missions-root').hidden=page!=='missions';
  for(const id of ['galaxy','tours','saved','missions','studio'])$(id).setAttribute('aria-pressed',String(page===id));
  motion();syncSaved();
}
function goGalaxy(){setPage('galaxy')}
function goMissions(id='earth',detail=false){
  if(!Missions.list.some(m=>m.id===id))id='earth';
  preparePage('missions');
  Missions.open(id,detail);
  setFragment((detail?'mission/':'missions/')+id,true);
}
function goStudio(which='home'){
  preparePage('studio');
  setFragment(which==='home'?'studio':'studio/'+which,true);
  Studio.open(which);
}
function renderRows(force=false){
  rowFrame=0;
  if(atlasList.hidden||!view.results.length){$('rows').replaceChildren();renderKey='';return;}
  const start=Math.max(0,Math.floor(atlasList.scrollTop/rowHeight)-4);
  const end=Math.min(view.results.length,Math.ceil((atlasList.scrollTop+atlasList.clientHeight)/rowHeight)+4);
  const key=[start,end,rowHeight,view.pos,view.results.length].join('|');
  if(!force&&renderKey===key)return;
  renderKey=key;
  const fragment=document.createDocumentFragment();
  for(let i=start;i<end;i++){
    const v=view.results[i];
    const row=text('div',null,'row');
    row.id='cap-'+v.id;row.dataset.pos=i;
    row.setAttribute('role','option');row.setAttribute('aria-selected',String(view.pos===i));
    row.setAttribute('aria-posinset',i+1);row.setAttribute('aria-setsize',view.results.length);
    row.style.transform='translateY('+i*rowHeight+'px)';
    const orb=text('span',null,'orb');orb.append(planetImage(v.body));
    const name=text('strong',v.name);
    const meta=text('small',null,v.isLocal?'local':v.isOnline?'web':'');
    if(v.isOnline)meta.append(icon('globe'));
    if(v.isLocal)meta.append(icon('play'));
    meta.append(text('span',v.caption));
    const detail=text('span',null,'info');detail.append(name,meta);
    const flag=text('span',null,'flag');
    flag.append(icon(view.saved.has(v.id)?'bookmark':'next'));
    row.title=v.name;row.append(orb,detail,flag);fragment.append(row);
  }
  $('rows').replaceChildren(fragment);
  if(view.pos>=start&&view.pos<end)atlasList.setAttribute('aria-activedescendant','cap-'+view.current.id);
  else atlasList.removeAttribute('aria-activedescendant');
}
function scrollRow(){
  const t=view.pos*rowHeight,y=atlasList.scrollTop,h=atlasList.clientHeight;
  if(t<y)atlasList.scrollTop=t;
  else if(t+rowHeight>y+h)atlasList.scrollTop=t+rowHeight-h;
}
function sizeRows(){
  rowHeight=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--row'))||76;
  $('rows').style.height=view.results.length*rowHeight+'px';
  renderRows(true);
}
function paintSelection(resetCamera=true){
  const v=view.current;
  const active=Boolean(v);
  $('selection').hidden=!active;$('pager').hidden=!active;
  $('hint').hidden=view.page==='tours'||!active;
  $('journey-tag').hidden=!view.touring;
  if(view.touring){
    $('journey-tag').replaceChildren(icon('route'),text('span',view.tour.title+' · '+(view.pos+1)+' / '+view.results.length));
  }
  if(!active){
    $('position').textContent='0 results';
    atlasList.removeAttribute('aria-activedescendant');
    view.scene.refresh([],0,false,true);
    return;
  }
  document.documentElement.style.setProperty('--tone',v.tone);
  $('topic').replaceChildren(icon(v.symbol),text('span',v.topic));
  $('type').textContent=view.touring?'Stop '+(view.pos+1)+' of '+view.results.length:v.isOnline?'Live lookup':v.type;
  $('headline').textContent=v.name;$('headline').title=v.name;
  $('headline').className=v.name.length>29?'long':v.name.length>16?'mid':'';
  $('intro').textContent=view.touring?view.tour.steps[view.pos][1]:v.description;
  $('call-to-action').textContent=v.isOnline?'Open lookup':v.isLocal?'Open calculator':v.isPublic?'View query':'Explore capability';
  $('explore').firstElementChild.replaceChildren(icon(v.isOnline?'search':v.isLocal?'play':v.isPublic?'code':'compass'));
  $('position').textContent=(view.touring?'Stop ':'')+int(view.pos+1)+' of '+int(view.results.length);
  $('prev').disabled=view.results.length<2 || (view.touring&&view.pos===0);
  $('next').disabled=view.results.length<2;
  $('surprise').hidden=view.touring||view.results.length<2;
  $('pager').hidden=view.results.length<2;
  const last=view.touring&&view.pos===view.results.length-1;
  $('next').title=last?'Finish tour':'Next capability';$('next').setAttribute('aria-label',$('next').title);
  $('next').replaceChildren(icon(last?'check':'next'));
  $('selection').classList.remove('update');
  if(!view.paused){void $('selection').offsetHeight;$('selection').classList.add('update')}
  syncSaved();
  if(view.touring)drawJourney();
  view.scene.refresh(view.results,view.pos,view.touring,resetCamera);
}
function select(pos,{scroll=true,reset=true}={}){
  if(!view.results.length)return;
  view.pos=(pos+view.results.length)%view.results.length;
  if(scroll&&!view.touring)scrollRow();
  renderRows();paintSelection(reset);
  updateAddress(view.current);
}
function step(change){
  if(!view.current)return;
  if(view.touring&&view.pos+change>=view.results.length){finishTour();return}
  if(view.touring&&view.pos+change<0)return;
  select(view.pos+change);
}
function surprise(){
  if(view.touring||view.results.length<2)return;
  if(view.page==='galaxy'&&view.results.length===view.items.length){
    const features=view.results.filter(x=>x!==view.current&&['frontier','model','local','ecosystem','adapter'].includes(x.kind));
    const next=features[Math.floor(Math.random()*features.length)];
    if(next){select(view.results.indexOf(next));return}
  }
  select(view.pos+1+Math.floor(Math.random()*(view.results.length-1)));
}
function setSheet(open){
  document.body.classList.toggle('sheet-open',open);
  $('sheet').setAttribute('aria-expanded',String(open));
  $('sheet').setAttribute('aria-label',open?'Expand map':'Expand library');
}
function resetInputs(){
  search.value='';category.value='';kind.value='';
  showFilters(false);
}
function showFilters(open) {
  $('tools').classList.toggle('filters-open',open);
  $('filters-toggle').setAttribute('aria-expanded',String(open));
}
function filter(maintain=false){
  if(view.page==='tours')return;
  const old=maintain?view.current:null;
  const saved=view.page==='saved';
  const source=saved?view.items.filter(x=>view.saved.has(x.id)):view.items;
  view.results=filterItems(source,search.value,category.value,kind.value);
  const total=view.results.length;
  const hasFilters=Boolean(search.value.trim()||category.value||kind.value);
  $('result-count').textContent=int(total)+(total===1?' record':' records');
  $('active-filter').hidden=!hasFilters;
  $('matches').textContent=int(total)+(total===1?' match':' matches');
  category.classList.toggle('applied',Boolean(category.value));
  kind.classList.toggle('applied',Boolean(kind.value));
  $('filters-toggle').classList.toggle('applied',Boolean(category.value||kind.value));
  const index=old?view.results.indexOf(old):0;
  view.pos=index>=0?index:Math.max(0,Math.min(total-1,view.pos));
  atlasList.hidden=!total;$('no-results').hidden=!!total;
  $('tools').hidden=false;
  if(!total){
    const empty=saved&&!source.length;
    const notice=$('no-results');
    notice.querySelector('.zero-icon').replaceChildren(icon(empty?'bookmark':'search'));
    notice.querySelector('h2').textContent=empty?'No saved planets yet':'No matching capabilities';
    notice.querySelector('p').textContent=empty?'Use the bookmark on any capability to keep it here on this device.':'Try another name, category or type.';
    notice.querySelector('button').textContent=empty?'Explore the galaxy':'Clear filters';
    $('tools').hidden=empty;
  }
  if(!maintain)atlasList.scrollTop=0;
  sizeRows();if(maintain)scrollRow();
  paintSelection();syncSaved();
}
function setPage(page,preserve=false){
  if(!view.scene)return;
  const old=preserve?view.current:null;
  preparePage(page);
  $('combine').hidden=page==='tours';
  $('share').hidden=false;$('star').hidden=false;
  if(!preserve)resetInputs();
  $('library-name').textContent=({galaxy:'Explore',tours:'Guided tours',saved:'Saved'})[page];
  $('journeys').hidden=page!=='tours';$('tools').hidden=page==='tours';
  $('active-filter').hidden=true;
  $('no-results').hidden=true;
  atlasList.hidden=page==='tours';
  $('library-foot').hidden=page==='tours';
  $('journey-tag').hidden=true;
  document.body.classList.toggle('in-tour',false);
  setSheet(false);
  if(view.expanded)expandMap(false);
  if(page==='tours')listTours();
  else {
    filter();
    const pos=view.results.indexOf(old);if(pos>=0)select(pos);
  }
  updateAddress(null);
}
function listTours(){
  $('result-count').textContent=TOURS.length+' tours';
  $('journeys').replaceChildren();$('journeys').scrollTop=0;
  const landing=[];
  for(const tour of TOURS){
    const stops=tour.steps.map(([key])=>view.items.find(x=>x.raw===key)).filter(Boolean);
    landing.push(stops[0]);tour.items=stops;
    const entry=button('',()=>openTour(tour),null,'journey-card');
    const group=text('span',null,'mini-system');
    for(const item of stops.slice(0,3)){
      const wrap=text('span',null,'orb');wrap.append(planetImage(item.body));group.append(wrap);
    }
    const kicker=text('span',tour.steps.length+' stops','kicker');kicker.prepend(icon(tour.icon));
    entry.append(kicker,text('strong',tour.title),text('span',tour.intro,'route-desc'),group);
    $('journeys').append(entry);
  }
  view.results=landing;view.pos=0;
  $('selection').hidden=false;$('pager').hidden=true;$('hint').hidden=true;
  $('topic').replaceChildren(icon('route'),text('span','Guided tours'));
  $('type').textContent='6 routes';
  $('headline').textContent='Choose a tour';$('headline').className='mid';$('headline').title='Start the first tour';
  $('intro').textContent='Follow a question across the galaxy. Select a tour in the library, or pick a starting planet.';
  $('star').hidden=true;$('share').hidden=true;
  $('explore').firstElementChild.replaceChildren(icon('play'));
  $('call-to-action').textContent='Start first tour';
  view.scene.refresh(landing,0,false,true);
}
function openTour(tour,position=0){
  if(view.page!=='tours')setPage('tours');
  if(view.expanded)expandMap(false);
  $('combine').hidden=false;
  view.tour=tour;view.results=tour.items;view.pos=clamp(position,0,view.results.length-1);
  $('star').hidden=false;$('share').hidden=false;
  document.body.classList.add('in-tour');
  $('library-name').textContent='Guided tour';$('result-count').textContent=tour.steps.length+' stops';
  $('journeys').scrollTop=0;setSheet(false);
  paintSelection();
  updateAddress(view.current);
}
function drawJourney(){
  const tour=view.tour;
  const area=$('journeys');
  const heading=text('div',null,'journey-heading');
  heading.append(button('All tours',()=>setPage('tours'),'route','text-button'),text('h2',tour.title),text('p',tour.intro));
  const stops=text('ol',null,'stops');
  for(const [i,item] of tour.items.entries()){
    const li=text('li');
    const b=button('',()=>{if(view.pos===i)openDetail();else select(i)},null,'stop');
    b.setAttribute('aria-current',view.pos===i?'step':'false');
    const orb=text('span',null,'orb');orb.append(planetImage(item.body));
    const info=text('span');info.append(text('span','Stop '+(i+1),'kicker'),text('strong',item.name));
    b.append(orb,info);li.append(b);
    if(view.pos===i)li.append(text('p',tour.steps[i][1]));
    stops.append(li);
  }
  const nav=text('div',null,'tour-buttons');
  const prev=button('Previous',()=>step(-1));
  prev.disabled=view.pos===0;
  nav.append(prev,button(view.pos===tour.items.length-1?'Finish tour':'Next stop',()=>step(1),null,'primary'));
  area.replaceChildren(heading,stops,nav);
  if(!small.matches){
    const el=stops.children[view.pos],r=el.getBoundingClientRect(),a=area.getBoundingClientRect();
    if(r.top<a.top)area.scrollTop-=a.top-r.top+20;
    if(r.bottom>a.bottom-64)area.scrollTop+=r.bottom-a.bottom+68;
  }
}
function finishTour(){
  const title=view.tour.title;
  setPage('tours');notify('Tour complete · '+title);
}
function openDetail(){
  if(view.browsingTours){openTour(TOURS[0]);return}
  const target=view.current;
  if(!target||view.flying)return;
  const tour=view.touring?view.tour:null;
  updateAddress(target);
  const from=document.querySelector('.world[aria-pressed="true"]:not([hidden]) .planet');
  const show=()=>details(target,tour);
  if(!from||!from.getClientRects().length||view.paused||dialog.open||!document.startViewTransition)return show();
  view.flying=true;
  from.style.viewTransitionName='planet-flight';
  let to;
  const transition=document.startViewTransition(()=>{
    from.style.viewTransitionName='';
    if(target!==view.current)return;
    show();
    to=dialog.querySelector('.dossier-planet .planet');
    if(to)to.style.viewTransitionName='planet-flight';
  });
  transition.ready.catch(()=>{});
  transition.finished.catch(()=>{}).finally(()=>{
    from.style.viewTransitionName='';
    if(to)to.style.viewTransitionName='';
    view.flying=false;
  });
}
function toItem(item,open=true) {
  if(!item)return;
  let index=view.results.indexOf(item);
  if(!spaceIsMap()||view.browsingTours||index<0){
    setPage('galaxy');index=view.results.indexOf(item);
  }
  if(index<0)return;
  select(index);
  if(open)openDetail();
}
function expandMap(on,request=false){
  view.expanded=on;
  document.body.classList.toggle('expanded',on);
  $('show-library').hidden=!on;
  $('expand').replaceChildren(icon(on?'contract':'expand'));
  $('expand').title=on?'Exit full screen (F)':'Full screen (F)';
  $('expand').setAttribute('aria-label',on?'Exit full screen':'Full screen');
  if(request&&on&&document.fullscreenEnabled) {
    try{document.documentElement.requestFullscreen()?.catch(()=>{});}catch{}
  }
  if(!on&&document.fullscreenElement)document.exitFullscreen().catch(()=>{});
  requestAnimationFrame(()=>{sizeRows();scrollRow();view.scene?.resize()});
}
function motion(){
  const suspended=view.paused||document.hidden||dialog.open;
  document.body.classList.toggle('still',view.paused);
  $('motion').replaceChildren(icon(view.paused?'play':'pause'));
  $('motion').title=view.paused?'Play motion':'Pause motion';
  $('motion').setAttribute('aria-label',$('motion').title);
  view.scene?.pause(suspended||!spaceIsMap());
  Missions.pause(suspended||view.page!=='missions');
}
function toggleMotion(){
  view.paused=!view.paused;setLocal('still',view.paused);motion();
}
function activateHash(){
  const id=location.hash.slice(1);
  if(!id){if(view.page!=='galaxy')setPage('galaxy');return false}
  if(['galaxy','tours','saved'].includes(id)){setPage(id);return true}
  const m=id.match(/^(missions?)(?:\/([a-z]+))?$/);
  if(m){goMissions(m[2],m[1]==='mission');return true}
  if(id==='studio'||id.startsWith('studio/')){goStudio(id.slice(7)||'home');return true}
  const parts=id.match(/^tour\/([a-z]+)\/(\d+)$/);
  if(parts){
    const tour=TOURS.find(t=>t.id===parts[1]);
    if(tour){openTour(tour,Number(parts[2])-1);return true}
  }
  const item=view.items.find(x=>x.id===id);
  if(item){toItem(item);return true}
  return false;
}
function setup() {
  $('brand').onclick=goGalaxy;
  $('missions').onclick=()=>goMissions();
  $('studio').onclick=()=>goStudio();
  $('command-open').onclick=()=>Finder.open();
  $('combine').onclick=()=>Studio.fromItem(view.current);
  for(const [name,filename] of [['--deep','deep'],['--covers','covers']]){
    document.documentElement.style.setProperty(name,'url("'+asset('assets/sky/'+filename+'.webp')+'")');
  }
  if(!/Mac|iPhone|iPad/.test(navigator.platform||''))$('command-open').querySelector('kbd').textContent='Ctrl K';
  for(const key of ['galaxy','tours','saved']){
    $(key).onclick=()=>{
      $('star').hidden=false;$('share').hidden=false;
      setPage(key);
    };
  }
  search.oninput=()=>{filter();updateAddress(null)};
  category.onchange=kind.onchange=()=>{filter();updateAddress(null)};
  document.querySelectorAll('.clear').forEach(b=>b.onclick=()=>{
    if(view.page==='saved'&&!view.saved.size)setPage('galaxy');
    else {resetInputs();filter();updateAddress(null)}
  });
  $('filters-toggle').onclick=()=>showFilters(!$('tools').classList.contains('filters-open'));
  $('sheet').onclick=()=>setSheet(!document.body.classList.contains('sheet-open'));
  $('journey-tag').onclick=()=>setPage('tours');
  $('star').onclick=()=>toggleSaved();
  $('share').onclick=()=>view.current&&copy(shareURL(view.current),'Link copied');
  $('headline').onclick=$('explore').onclick=openDetail;
  $('prev').onclick=()=>step(-1);
  $('next').onclick=()=>step(1);
  $('surprise').onclick=surprise;
  $('access').onclick=()=>infoPage('access');
  $('download').onclick=()=>infoPage('download');
  $('shortcuts').onclick=()=>infoPage('shortcuts');
  $('menu').onclick=()=>infoPage('menu');
  $('expand').onclick=()=>expandMap(!view.expanded,true);
  $('mobile-expand').onclick=()=>expandMap(true);
  $('show-library').onclick=()=>expandMap(false);
  $('motion').onclick=toggleMotion;
  document.addEventListener('fullscreenchange',()=>{if(!document.fullscreenElement&&view.expanded)expandMap(false)});
  document.addEventListener('visibilitychange',motion);
  reduced.addEventListener?.('change',()=>{view.paused=reduced.matches;motion()});
  atlasList.addEventListener('scroll',()=>{if(!rowFrame)rowFrame=requestAnimationFrame(()=>renderRows())},{passive:true});
  $('rows').onclick=e=>{
    const row=e.target.closest('.row');
    if(!row)return;
    const i=Number(row.dataset.pos);
    if(document.activeElement===search)search.blur();
    if(i===view.pos)openDetail();
    else {
      select(i,{scroll:false});
      if(small.matches){
        setSheet(false);
        if(window.visualViewport?.height<380)openDetail();
      }
    }
  };
  new ResizeObserver(()=>sizeRows()).observe(atlasList);
  window.addEventListener('storage',event=>{
    if(event.key==='pocket-atlas-projects')syncSaved();
    if(event.key==='pocket-atlas-favorites'){
      view.saved=readSaved();syncSaved();renderRows(true);if(view.page==='saved')filter(true);
    }
  });
  $('close').onclick=()=>dialog.close();
  dialog.addEventListener('close',()=>{
    if(dialog.open)return;
    $('dialog-body').replaceChildren();document.body.append($('toast'));motion();
    if(previousFocus?.isConnected)previousFocus.focus({preventScroll:true});
  });
  dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
  window.addEventListener('hashchange',()=>{if(!activateHash()&&dialog.open)dialog.close()});
  document.addEventListener('keydown',e=>{
    if(e.isComposing||e.defaultPrevented)return;
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();Finder.open();return}
    if(!dialog.open&&view.page==='studio')Studio.shortcut(e);
    if(e.ctrlKey||e.metaKey||e.altKey)return;
    const key=e.key,k=key.toLowerCase(),el=e.target;
    if(dialog.open)return;
    if(!spaceIsMap()){
      if(!el.matches('input,textarea,select')&&!el.isContentEditable){
        if(k==='/'){e.preventDefault();Finder.open()}
        if(k==='?'){e.preventDefault();infoPage('shortcuts')}
        if(key==='Escape'&&location.hash.startsWith('#mission/'))goMissions(location.hash.split('/')[1]);
      }
      return;
    }
    if(key==='Escape'){
      if(document.activeElement===search){search.value='';filter();search.blur();return}
      if(view.expanded){expandMap(false);return}
      if(document.body.classList.contains('sheet-open')){setSheet(false);return}
      if(view.touring)setPage('tours');
      return;
    }
    if(el.matches('select,textarea')||el.isContentEditable)return;
    const typing=el.matches('input');
    if(typing&& !['ArrowDown','ArrowUp','Enter'].includes(key))return;
    if(!typing&&key==='/'){
      e.preventDefault();if(view.page==='tours'||$('tools').hidden)setPage('galaxy');
      if(view.expanded)expandMap(false);
      search.focus();search.select();return;
    }
    if(k==='f'){e.preventDefault();expandMap(!view.expanded,true);return}
    if(k==='?'){e.preventDefault();infoPage('shortcuts');return}
    if(view.browsingTours)return;
    if(k==='c'&&!e.repeat){e.preventDefault();Studio.fromItem(view.current);return}
    if(k==='s'&&!e.repeat){e.preventDefault();toggleSaved();return}
    if(k==='r'){e.preventDefault();surprise();return}
    if(key==='Enter'&&!el.closest('button,a')){
      e.preventDefault();openDetail();return;
    }
    if(key==='-'||key==='+'||key==='='||key==='0'){
      e.preventDefault();$(key==='-'?'zoom-out':key==='0'?'center':'zoom-in').click();return;
    }
    if(!view.results.length)return;
    if(key==='ArrowDown'||key==='ArrowRight'){e.preventDefault();step(1)}
    if(key==='ArrowUp'||key==='ArrowLeft'){e.preventDefault();step(-1)}
    if(key==='Home'||key==='End'){e.preventDefault();select(key==='Home'?0:view.results.length-1)}
  });
}
async function init(){
  let data;
  try{
    const embedded=$('pocket-data');
    if(embedded)data=JSON.parse(embedded.textContent);
    else {
      const resp=await fetch('catalog.json');
      if(!resp.ok)throw Error('Catalog unavailable');
      data=await resp.json();
    }
    view.catalog=data;view.items=parseCatalog(data);
    Studio.init();
    view.saved=readSaved();
    const ids=new Set(view.items.map(i=>i.id));
    view.saved=new Set([...view.saved].filter(id=>ids.has(id)));
    view.scene=createSky((pos,repeat,star)=>{
      if(view.browsingTours){openTour(TOURS[pos]);return}
      if(repeat)openDetail();
      else select(pos,{reset:Boolean(star)});
    });
    for(const name of Object.keys(CATEGORIES))category.add(new Option(name,name));
    for(const [value,[label]] of Object.entries(KINDS))kind.add(new Option(label,value));
    setup();document.body.dataset.page='galaxy';motion();
    $('loading').hidden=true;
    const hash=location.hash;
    filter();
    if(hash)activateHash();
    syncSaved();
    if(typeof exposeCalculations==='function')exposeCalculations();
  } catch (err) {
    console.error(err);
    $('loading').hidden=false;
    $('loading').replaceChildren(text('span','The catalog could not load.'),button('Try again',()=>location.reload(),'reset'));
    $('loading').append(link('Original catalog',HUB));
  }
}
init();
