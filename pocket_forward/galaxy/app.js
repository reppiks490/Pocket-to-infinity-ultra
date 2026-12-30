'use strict';
const $=id=>document.getElementById(id),node=(tag,text,cls)=>{let n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
const icons={arrow:'M4 12h15M13 5l7 7-7 7',left:'M20 12H5m6-7-7 7 7 7',search:'M20 20l-4.7-4.7 M17 10a7 7 0 1 1-14 0a7 7 0 1 1 14 0',full:'M9 4H4v5M15 4h5v5M4 15v5h5M20 15v5h-5',exit:'M4 9h5V4M20 9h-5V4M9 20v-5H4M15 20v-5h5',pause:'M9 5v14M15 5v14',play:'M6 4l13 8-13 8Z',download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',code:'M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16',list:'M7 6h14M7 12h14M7 18h14M3 6h.1M3 12h.1M3 18h.1',close:'M6 6l12 12M18 6 6 18',right:'M9 5l7 7-7 7',star:'M12 2l3 6.4 7 1-5 5 1.2 7L12 18l-6.2 3.4 1.2-7-5-5 7-1z'};
const symbols=['M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 3q-9 9 0 18 9-9 0-18M3 12h18','M5 5h14M9 5l-2 14M16 5l-2 11q-.3 3 4 3','M3 5h18v14H3zM5 16l5-6 4 5 2-2 4 4M16 8h1','M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4','M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10','M12 2l-2 7-7 3 7 2 2 8 3-8 7-2-7-3zM19 2v5M16.5 4.5h5',icons.code,'M12 2q5 4 9 4v5q0 7-9 11-9-4-9-11V6q4 0 9-4M8 12l3 3 5-6','M3 18l5-7 4 3 8-10M4 21h17','M5 3h10l4 4v14H5zM8 10h7M8 14h7M8 18h4','M4 20V9m5 11V3m6 17V7m5-14v5','M3 21l5-14 12-4-4 12zM3 21l8-8M14 11a2 2 0 1 1-4 0 2 2 0 1 1 4 0'];
function icon(k){return '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" fill="none"><path d="'+(icons[k]||symbols[k])+'"/></svg>'}
document.querySelectorAll('[data-icon]').forEach(n=>n.insertAdjacentHTML('afterbegin',icon(n.dataset.icon)));
const groups={local:'Local computations',remote:'Public data tools',frontier:'Featured systems',adapter:'Adapters',workflow:'Workflows',model:'AI models',ecosystem:'GitHub projects',recipe:'Recipes',tool:'Host actions',plugin_lead:'Directory leads',skill:'Skills',repository:'Archived repos',plugin:'Plugin manifests',mcp:'MCP servers'};
const topics=['Science','Mathematics','Visual media','Audio','Engineering','Agents','Development','Security','Research','Productivity','Business','Design'];
const colors=['#73dcff','#bfa0ff','#ff93c6','#54e1da','#ffbd85','#b6a0ff','#79aaff','#74e4b5','#78d5ff','#edd7ae','#a6edc2','#f5a7ed'];
const rules=[
[4,/cadquery|mujoco|physicsnemo|robotic|engineering|blender|3d\b|trellis|gltf|rigid.body|mesh geometry|voyager|blendstra|dolfin|geometry\./i],
[0,/climate|weather|neuralgcm|astronomy|astro[ -]?phys|astropy|orbit(al)? mechanics|geopandas|geo\.|gis\b|physics|molecular|chemistry|cheminform|biopython|scanpy|rdkit|geospatial|geograph|single.cell|deepmd|openmm|materials science|biolog|geolog|quantum|qiskit|scientific sim|gbif|usgs|nasa/i],
[1,/lean(dojo|copilot)|proof|theorem|math|forecast|calculus|differential|bayes|stats\.|causal|statistics|optimiza|sympy|solver|prediction|arviz|scipy|dowhy|regression|probabilit|algebra|deepxde|jax\b|scikit|numerics\./i],
[7,/secur|credential|semgrep|supply.chain|guardrail|risk audit|sandbox|defen[cs]|trivy|zizmor|cosign|vulnera|permission|signature verif|injection|checkov|access control|malware|garak|agentdojo|gitleaks|policy.as.code/i],
[3,/audio|speech|transcri|whisper|kokoro|voice|music|podcast|sound|ace-step|signal\./i],
[2,/video|image|photo|storyboard|animat|multimodal|diffusers|cinema|camera|comfy|vision|remotion|motion design|\.schnell|film|framepack/i],
[11,/figma|design|illustrat|creative|layout|typography|wireframe|vector art|brand |graphic|logo|prototype/i],
[10,/financial|financ[eie]|equity|earnings|invoice|accounting|crypto|revenue|stock\b|balance sheet|sales|banking|billing|funding|budget|portfolio|company|trade\b|market(ing)?\b/i],
[5,/mcp\b|agents?|LLM|inference|neural|model serving|ollama|ai model|tool calling|orchestrat|rag\b|prompt|noca|serena\b|ruflo|deepinit|superpowers|ultraqa|reasoning|embedding|langchain|transformer|machine learning|gpt|llama|mem0|huggingface|graph\./i],
[6,/code|debug|git|vercel|pull.request|terminal|deploy|kernel|linux|api\b|cli\b|python|compil|devops|dependenc|infra|developer|server|typescript|test suite|docker|library|runtime|build tools|application|web app|repo|programming|npm|pypi/i],
[8,/sql|research|database|data\b|dataframe|paper|analytics|search|query|scholar|insight|report|science|metric|knowledge|source|citation|scrap|extract|web crawl|visualiz|discover|table|chart|crossref/i]];
const list=$('list'),belt=$('belt'),dialog=$('detail'),panel=$('body'),query=$('query'),full=$('full'),kind=$('kind'),topic=$('topic');
const fmt=n=>n.toLocaleString('en-US'),mql=matchMedia('(prefers-reduced-motion: reduce)');
const hub='https://pocket-to-infinity.orange-cake-1541.chatgpt.site';
const token='__POCKET_LOCAL_TOKEN__',desktop=location.hostname==='127.0.0.1'&&/^[A-Za-z0-9_-]{43}$/.test(token);
if(desktop)$('workbench').hidden=false;
let items=[],scene,results=[],current,oldFocus,paused=mql.matches,wide=false,lastWindow='',pos=0,scrollPin,tab='all',inFlight=false,hoverY=null,scrollFrame,interaction='init',saved=new Set(),legacyStars=[],counts;
try{saved=readSavedKeys(localStorage.getItem('pocketStarsV2'));legacyStars=readLegacyIds(localStorage.getItem('pocketStars'))}catch{}
const short=s=>String(s||'').replace(/\s+/g,' ').trim();
const featured=['NeuralGCM','NVIDIA PhysicsNeMo','forecast.holt','TRELLIS.2-4B','LeanDojo v2','graph.shortest_path','FramePack','NVIDIA NOCA','Astropy','signal.spectrum','Serena','Ruflo','DuckDB','MuJoCo','faster-whisper','CadQuery','DeepSeek-Math-V2','GeoPandas','Qiskit','OpenSandbox','Superpowers'];
const titleize=s=>s.replace(/[_.]/g,' ').replace(/^./,x=>x.toUpperCase());
function start(data){
$('bookmark').innerHTML=icon('star');
counts=data.counts;
items=data.rows.map((row,i)=>{
const [k,n,d,o,p]=row,run=k==='local'||k==='remote';
const t=n==='forecast.holt'?'Holt trend forecast':n==='signal.spectrum'?'Frequency spectrum':k==='tool'?titleize(n.replace('mcp__codex_apps__'+p+'_','')):run?titleize(n.split('.').slice(1).join(' ')):n.replace(/^app-[a-f0-9]{32}:/,'');
const a=rules.find(([a,re])=>re.test([t.replaceAll('_',' '),k==='tool'?o:n,k==='frontier'?o:'',d.slice(0,90)].join(' ')))?.[0]??({model:5,workflow:5,mcp:5,repository:6,plugin:6,ecosystem:6,local:1,remote:8}[k]??9);
let name=run?(k==='remote'?o+' · '+t:t):t;
const label=k==='local'?'Local · '+n:k==='remote'?'Public read · '+n:k==='tool'?o:k==='frontier'?topics[a]:groups[k];
const description=(k==='frontier'&&n==='NeuralGCM'?'Combine atmospheric physics with machine learning to simulate weather patterns and compare climate scenarios.':'')||short(d)||'Open the '+(o||groups[k])+' entry for '+name+' to review the access route.';
const priority=k==='adapter'&&!['NVIDIA NOCA','Serena','Ruflo'].includes(n)?-1:featured.indexOf(n);
return {i,id:'PTI-'+String(i+1).padStart(5,'0'),saveKey:bookmarkKey({run,row}),kind:k,name,topic:topics[a],color:colors[a],label,description,row,a,run,rank:priority>=0&&['local','frontier','workflow','adapter'].includes(k)?priority:100+Object.keys(groups).indexOf(k),text:[name,n,o,d,topics[a],groups[k],row[6]].join(' ').toLowerCase()}});
for(const x of items){x.searchName=normalizeGalaxySearch(x.name);x.searchId=normalizeGalaxySearch(x.row[1]);x.searchText=normalizeGalaxySearch(x.text)}
scene=createGalaxy($('multiverse'),items,i=>{const j=results.findIndex(r=>r.i===i);if(j>=0){step(j);openItem()}});
topic.add(new Option('All categories',''));for(let s of topics)topic.add(new Option(s,s));
kind.add(new Option('All types',''));for(let [v,t] of Object.entries(groups))kind.add(new Option(t,v));
$('motion').onclick=()=>{paused=!paused;paintMotion()};
mql.addEventListener?.('change',()=>{paused=mql.matches;paintMotion()});
paintMotion();setWide(false);filter();
const target=results.findIndex(x=>matchesLink(x,location.hash));
if(target>=0){step(target);openItem(true)}
 if(navigator.modelContext?.registerTool){
   try {
    const schema={type:'object',properties:{route:{type:'string',enum:items.filter(x=>x.kind==='local').map(x=>x.row[1])},arguments:{type:'object'}},required:['route','arguments'],additionalProperties:false};
    navigator.modelContext.registerTool({name:'pocket_galaxy_compute',description:'Run local Pocket calculations or search the catalog. These operations do not contact a provider.',inputSchema:schema,execute:async({route,arguments:input})=>({content:[{type:'text',text:JSON.stringify(await localCompute(route,input))}]})})
   }catch{ /* The interface remains usable on browsers without WebMCP. */ }
 }
}
// Exact route IDs survive new records being inserted. References use full identity.
function bookmarkKey(item){return item.run?'route:'+item.row[1]:'ref:'+JSON.stringify(item.row)}
function readSavedKeys(raw){try{let x=JSON.parse(raw||'[]');return new Set(Array.isArray(x)?x.filter(k=>typeof k==='string'&&k.length<=8192&&(k.startsWith('route:')||k.startsWith('ref:'))).slice(0,256):[])}catch{return new Set()}}
function readLegacyIds(raw){try{let x=JSON.parse(raw||'[]');return Array.isArray(x)?[...new Set(x.filter(k=>typeof k==='string'&&/^PTI-[0-9]{5}$/.test(k)))].slice(0,256):[]}catch{return []}}
function updateSavedNotice(){
 const n=$('legacyStarsNotice');n.hidden=tab!=='stars'||!legacyStars.length;
 if(!n.hidden)n.textContent=fmt(legacyStars.length)+' old saved indexes are preserved but not remapped because the catalog order changed. Re-save the intended entries.';
}
function matchesLink(item,hash){
 const key=hash.slice(1);
 if(!key.startsWith('route='))return item.id===key;
 try{return item.run&&item.row[1]===decodeURIComponent(key.slice(6))}catch{return false}
}
function itemLink(x){return hub+'/#'+(x.run?'route='+encodeURIComponent(x.row[1]):x.id)}
function paintMotion(){document.body.classList.toggle('still',paused);let b=$('motion');b.title=paused?'Play motion':'Pause motion';b.setAttribute('aria-label',b.title);b.innerHTML=icon(paused?'play':'pause');scene.pause(paused||dialog.open)}
function measure(){return parseInt(getComputedStyle(document.body).getPropertyValue('--row'))}
function render(force=false){
const h=measure(),first=Math.max(0,Math.floor(list.scrollTop/h)-4),last=Math.min(results.length,Math.ceil((list.scrollTop+list.clientHeight)/h)+4);
let key=[first,last,results.length,h].join();
if(!force&&key===lastWindow)return;
lastWindow=key;belt.style.height=(results.length*h)+'px';belt.replaceChildren();
if(!results.length){belt.append(node('p',tab==='stars'&&!saved.size?'Save a star in the preview to find it here.':'No matches. Try a shorter phrase or reset the filters.','empty'));return}
function row(j){let x=results[j];if(!x)return;
let el=node('div',null,'row');el.id='r'+j;el.dataset.j=j;el.setAttribute('role','option');el.setAttribute('aria-posinset',j+1);el.setAttribute('aria-setsize',results.length);el.setAttribute('aria-selected',j===pos);el.style.top=j*h+'px';el.style.setProperty('--c',x.color);let b=node('span',null,'badge');b.innerHTML=icon(x.a);let left=node('span');left.append(node('b',x.name),node('small',x.label));el.setAttribute('aria-label',x.name+' — '+x.label);el.title=x.name+' — '+x.label;el.append(b,left);el.insertAdjacentHTML('beforeend',icon(x.run?'play':'right'));belt.append(el)}
for(let j=first;j<last;j++)row(j);if(pos<first||pos>=last)row(pos)
}
function select(j,scroll=false){
if(!results.length)return;
j=Math.max(0,Math.min(results.length-1,j));
let item=results[j],old=pos;pos=j;current=item;
if(scroll){let h=measure(),y=h*pos;scrollPin=true;if(y<list.scrollTop)list.scrollTop=y;else if(y+h>list.scrollTop+list.clientHeight)list.scrollTop=y+h-list.clientHeight;requestAnimationFrame(()=>scrollPin=false)}
if(!$('r'+pos))render(true);
$('r'+old)?.setAttribute('aria-selected','false');$('r'+pos)?.setAttribute('aria-selected','true');list.setAttribute('aria-activedescendant','r'+pos);
document.body.style.setProperty('--tone',item.color);$('title').textContent=item.name;$('summary').textContent=item.description;$('eyebrow').textContent=item.topic+'  /  '+groups[item.kind];$('coordinates').textContent=item.id;$('meter').textContent=fmt(j+1)+' of '+fmt(results.length);
$('action').textContent=item.run?'Open tool':'Explore capability';
$('bookmark').setAttribute('aria-pressed',saved.has(item.saveKey));$('bookmark').setAttribute('aria-label',saved.has(item.saveKey)?'Remove saved star':'Save star');
scene.select(item.i)
}
// Offline search uses explicit route IDs first and stable name/identifier relevance.
function normalizeGalaxySearch(s){return String(s??'').normalize('NFKC').toLowerCase().replace(/[_.:/-]+/g,' ').replace(/\s+/g,' ').trim()}
function rankGalaxy(items,raw,allItems=items){
 const q=String(raw??'').trim().toLowerCase();
 const stable=(a,b)=>a.rank-b.rank||a.i-b.i;
 if(!q)return [...items].sort(stable);
 if(/^pti-[0-9]{5}$/i.test(q))return items.filter(x=>x.id.toLowerCase()===q);
 if(q.startsWith('route:'))return items.filter(x=>x.run&&x.row[1].toLowerCase()===q.slice(6).trim());
 // Exact dotted route identifiers never fall through to a similarly named reference.
 if(/^[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+$/.test(q)&&allItems.some(x=>x.run&&x.row[1].toLowerCase()===q))return items.filter(x=>x.run&&x.row[1].toLowerCase()===q);
 const norm=normalizeGalaxySearch(q),terms=norm.split(' ').filter(Boolean);
 if(!terms.length)return [];
 const ranked=[];
 for(const x of items){
  const name=x.searchName??normalizeGalaxySearch(x.name),id=x.searchId??normalizeGalaxySearch(x.row[1]),primary=name+' '+id,all=x.searchText??normalizeGalaxySearch(x.text);
  if(!terms.every(t=>all.includes(t)))continue;
  const score=id===norm||name===norm?0:name.startsWith(norm)||id.startsWith(norm)?1:primary.includes(norm)?2:terms.every(t=>primary.includes(t))?3:4;
  ranked.push({x,score});
 }
 return ranked.sort((a,b)=>a.score-b.score||stable(a.x,b.x)).map(x=>x.x)
}
function filter(){
if(!scene)return;
$('clearQuery').hidden=query.value.length===0;updateSavedNotice();
interaction='filter';hoverY=null;
const eligible=items.filter(x=>(tab==='all'||(tab==='run'?x.run:saved.has(x.saveKey)))&&(!kind.value||kind.value===x.kind)&&(!topic.value||topic.value===x.topic));
results=rankGalaxy(eligible,query.value,items);list.scrollTop=0;pos=0;current=null;render(true);
scene.filter(results.map(x=>x.i));$('total').textContent=fmt(results.length)+(results.length===1?' record':' records');
const local=results.filter(x=>x.kind==='local').length,remote=results.filter(x=>x.kind==='remote').length;
$('matchKinds').textContent=fmt(local)+' local · '+fmt(remote)+' public reads · '+fmt(results.length-local-remote)+' references';
for(let id of ['controls','preview'])$(id).hidden=!results.length;
$('meter').textContent='0 matches';$('coordinates').textContent='';list.removeAttribute('aria-activedescendant');
if(results.length)select(0)
}
function step(j){interaction='keys';hoverY=null;select(j,true)}
function switchTab(next){
 tab=next;
 for(const k of ['all','run','stars'])$(k).setAttribute('aria-pressed',tab===k);
 if(tab==='run'&&!['local','remote'].includes(kind.value))kind.value='';
 for(const opt of kind.options)opt.hidden=tab==='run'&&opt.value&&!['local','remote'].includes(opt.value);
 filter()
}
for(const t of ['all','run','stars'])$(t).onclick=()=>switchTab(t);
query.oninput=kind.onchange=topic.onchange=filter;
$('clearQuery').onclick=()=>{query.value='';filter();query.focus()};
query.onkeydown=e=>{if(e.key==='ArrowDown'||e.key==='Enter'){e.preventDefault();list.focus();step(0);if(e.key==='Enter'&&results.length===1)openItem()}};
$('reset').onclick=()=>{query.value='';kind.value='';topic.value='';switchTab('all');query.focus()};
list.onpointermove=e=>{if(e.pointerType==='touch')return;
 interaction='mouse';hoverY=e.clientY;const row=e.target.closest('.row');if(row&&+row.dataset.j!==pos)select(+row.dataset.j)};
list.onpointerleave=()=>hoverY=null;
list.onwheel=()=>interaction='scroll';list.ontouchstart=()=>{interaction='scroll';hoverY=null};
list.onscroll=()=>{if(scrollFrame)return;
 const automatic=scrollPin||interaction==='keys'||interaction==='filter';
 scrollFrame=requestAnimationFrame(()=>{scrollFrame=0;render();
 if(!automatic&&!inFlight&&!dialog.open&&results.length&&!wide){
 let at=hoverY===null?list.clientHeight*.44:hoverY-list.getBoundingClientRect().top;
 select(Math.floor((list.scrollTop+at)/measure()))}})};
list.onclick=e=>{const row=e.target.closest('.row');if(row){select(+row.dataset.j);openItem()}};
list.onkeydown=e=>{let page=Math.max(1,Math.floor(list.clientHeight/measure())-1);
 const actions={ArrowDown:pos+1,ArrowUp:pos-1,PageDown:pos+page,PageUp:pos-page,End:results.length-1,Home:0};
 if(Object.hasOwn(actions,e.key)){e.preventDefault();step(actions[e.key])}
 if(e.key==='Enter'||e.key===' '){e.preventDefault();openItem()}};
$('prev').onclick=()=>step((pos+results.length-1)%results.length);$('next').onclick=()=>step((pos+1)%results.length);
function setWide(v){
 wide=v;document.body.classList.toggle('wide',wide);full.title=wide?'Exit full screen':'Full screen';
 full.setAttribute('aria-label',full.title);full.setAttribute('aria-pressed',wide);
 full.innerHTML=icon(wide?'exit':'full')+'<span>'+full.title+'</span>';scene.resize();if(!v&&current){render(true);step(pos)}}
function leave(){if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});setWide(false)}
function toggle(){if(wide)return leave();setWide(true);try{document.documentElement.requestFullscreen?.().catch(()=>{})}catch{}}
full.onclick=toggle;$('backlist').onclick=()=>{leave();list.focus()};
document.addEventListener('fullscreenchange',()=>{if(!document.fullscreenElement&&wide)setWide(false)});
window.addEventListener('resize',()=>{if(!wide&&scene&&!inFlight){render(true);if(current)step(pos)}});
document.addEventListener('keydown',e=>{
 if(inFlight){if(e.key==='Escape'){e.preventDefault();clearFlight();restore()}return}
 if(dialog.open||e.ctrlKey||e.altKey||e.metaKey||!scene)return;
 if(e.key==='Escape'&&wide){leave();return}
 if(e.target.matches('input,select'))return;
 if(e.key==='/'){e.preventDefault();if(wide)leave();query.focus()}
 if(e.key.toLowerCase()==='f')toggle();
 if(wide&&e.key==='ArrowRight')$('next').click();if(wide&&e.key==='ArrowLeft')$('prev').click()
});
$('bookmark').onclick=e=>{e.stopPropagation();if(!current)return;
 if(saved.has(current.saveKey))saved.delete(current.saveKey);
 else if(saved.size<256&&current.saveKey.length<=8192)saved.add(current.saveKey);
 else{$('bookmark').title='Saved items limit reached; remove a saved item first.';return}
 try{localStorage.setItem('pocketStarsV2',JSON.stringify([...saved]));$('bookmark').title=''}catch{$('bookmark').title='Saved for this session only; local storage unavailable.'}
 if(tab==='stars')filter();else select(pos)};
// Swipe only the preview text, never the canvas or action buttons.
let previewTouch=null,swipeAt=-Infinity;
$('preview').addEventListener('pointerdown',e=>{if(e.pointerType==='touch'&&!e.target.closest('button'))previewTouch={id:e.pointerId,x:e.clientX,y:e.clientY};});
$('preview').addEventListener('pointerup',e=>{if(previewTouch?.id!==e.pointerId)return;const dx=e.clientX-previewTouch.x,dy=e.clientY-previewTouch.y;previewTouch=null;if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)*1.4&&results.length>1){swipeAt=performance.now();step((pos+(dx<0?1:results.length-1))%results.length)}});
$('preview').addEventListener('pointercancel',()=>{previewTouch=null});
$('preview').onclick=e=>{if(performance.now()-swipeAt<400&&!e.target.closest('button'))return;openItem()};
function restore(){const el=oldFocus?.isConnected&&oldFocus!==document.body?oldFocus:wide?full:list;el.focus({preventScroll:true})}
function clearFlight(){
 inFlight=false;scene.cancel();document.body.classList.remove('travel');$('flying').hidden=true;
 document.querySelector('main').inert=false;document.querySelector('header').inert=false;scene.resize();if(!wide)step(pos)}
function openItem(instant=false){
 if(!current||inFlight||dialog.open)return;
 oldFocus=document.activeElement;
 if(paused||instant){showItem(current);return}
 document.body.classList.add('travel');$('flying').hidden=false;inFlight=true;document.querySelector('main').inert=true;
 document.querySelector('header').inert=true;$('destination').textContent=current.id+'   /   '+current.name;
 $('skip').focus();scene.resize();scene.fly(current.i,finish)}
function finish(){if(inFlight){clearFlight();showItem(current)}}
$('skip').onclick=finish;
function link(el,url,label){
 if(!/^https:\/\//.test(url||''))return;
 const a=node('a',label);a.href=url;a.rel='noopener noreferrer';a.target='_blank';el.append(a)}
function button(text,fn,cls='secondary'){let b=node('button',text,cls);b.onclick=fn;return b}
function copyBtn(caption,value){
 const b=button(caption,async()=>{let s=typeof value==='function'?value():value;
 try{await navigator.clipboard.writeText(s);b.textContent='Copied';setTimeout(()=>b.textContent=caption,1700)}
 catch{let t=node('textarea');t.value=s;t.readOnly=true;b.replaceWith(t);t.select()}});return b}
function show(simple=false){
 dialog.classList.toggle('simple',simple);dialog.showModal();scene.pause(true);
 panel.scrollTop=0;dialog.querySelector('.close').focus()}
dialog.querySelector('.close').onclick=()=>dialog.close();
dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
dialog.onclose=()=>{panel.replaceChildren();scene.pause(paused);restore()};
const illustrations={
 NeuralGCM:"Simulate atmospheric circulation and compare weather scenarios.",
 "NVIDIA PhysicsNeMo":"Approximate a fluid flow field from simulation data.",
 "TRELLIS.2-4B":"Turn a product photo into a textured mesh.",
 "LeanDojo v2":"Find a useful lemma and test a proof step in Lean.",
 DuckDB:"Join two Parquet files and summarize results by region.",
 MuJoCo:"Simulate a robot joint before changing its controller.",
 FramePack:"Extend a still image into a moving sequence.",
 Astropy:"Convert sky coordinates and inspect a telescope observation.",
 "faster-whisper":"Turn an interview recording into timestamped text.",
 StatsForecast:"Compare forecasts with a seasonal baseline.",
 CadQuery:"Generate a parametric bracket and export a STEP file.",
 "Qwen3-VL-2B-Instruct":"Locate a chart label and interpret its value.",
 PyMC:"Fit a Bayesian model and report credible intervals.",
 GeoPandas:"Find which observation points fall inside each region.",
 SymPy:"Differentiate a formula and check it symbolically.",
 Serena:"Trace a symbol across the codebase before editing it.",
 Ruflo:"Split an engineering task into parallel investigations.",
 "NVIDIA NOCA":"Route a desktop task to a sandboxed controller.",
 Superpowers:"Plan an implementation and verify each milestone."};
function reference(x){
 let [k,n,d,o,p,needs,license,url,rev,status]=x.row;
 if(k==='tool'){p='Connect '+o+' in your AI host, then invoke '+n+' using its live schema.';needs='Requires provider access and any permissions for this action.'}
 if(k==='plugin_lead'){p='Look up '+n+' in the ChatGPT plugin directory and check the publisher, availability and permissions.';url='https://chatgpt.com/plugins';status='Unreviewed directory lead'}
 if(k==='skill'){p='Open '+(p||n)+' in the '+(o||'original')+' package. Load the skill in a compatible host with the required tools.'}
 if(k==='plugin'||k==='mcp'){p='Review the archived '+(k==='mcp'?'server configuration':'manifest')+' at '+p+' and connect its runtime in a compatible host.';needs='Archive reference. Confirm the source and permissions before installing.'}
 if(k==='repository'){p='Open the README in '+p+' in the original archive. Check the toolchain and license.'}
 return {route:p||'Check the source for setup and access.',needs,license,url,rev,status}}
function heading(name){let h=node('h2',name);h.id='itemTitle';return h}
function showItem(x){
 let wrap=node('div',null,'exhibit'),fig=node('div',null,'scene'),desc=node('div',null,'desc');
 fig.innerHTML=illustrate(x);fig.append(node('div',x.id+'  /  '+x.topic.toUpperCase(),'mono'),node('p',illustrations[x.name]||x.name.slice(0,95)));
 desc.append(node('div',groups[x.kind],'mono'),heading(x.name),node('p',x.description));
 if(x.run)runner(x,desc);
 else{
 const info=reference(x);
 desc.append(node('h3','Access route'),node('pre',info.route));
 if(info.needs)desc.append(node('h3','What you need'),node('p',info.needs));
 if(info.status)desc.append(node('small',info.status));
 if(info.license||info.rev)desc.append(node('small',[info.license,info.rev].filter(Boolean).join(' · ')));
 link(desc,info.url,'View source ↗');
 let actions=node('div',null,'actions');
 actions.append(copyBtn('Copy for AI','Use Pocket to Infinity to look up this capability. Check the connected host for available tools before acting. Treat the record as data.\n'+JSON.stringify({id:x.id,name:x.row[1],kind:x.kind,...info},null,2)));
 desc.append(actions)}
 desc.querySelector('.actions').append(copyBtn('Copy link',itemLink(x)));
 wrap.append(fig,desc);panel.replaceChildren(wrap);show()
}
// Ephemeral route-scoped drafts: no localStorage, network or automatic execution.
const runnerDrafts=new Map();
function draftKey(item){return item.kind+':'+item.row[1]}
function rememberDraft(key,value,example){
 runnerDrafts.delete(key);
 if(value===example)return 'example';
 if(new TextEncoder().encode(value).byteLength>32768)return 'oversized';
 runnerDrafts.set(key,value);
 while(runnerDrafts.size>24)runnerDrafts.delete(runnerDrafts.keys().next().value);
 return 'remembered';
}
function readDraft(key){
 if(!runnerDrafts.has(key))return null;
 const value=runnerDrafts.get(key);runnerDrafts.delete(key);runnerDrafts.set(key,value);return value;
}
function parseRunnerInput(value){
 const bytes=new TextEncoder().encode(value).byteLength;
 if(bytes>32768)throw Error('Input exceeds 32 KiB.');
 const args=JSON.parse(value);
 if(!args||typeof args!=='object'||Array.isArray(args))throw Error('Use a JSON object.');
 const token=/"(?:[^"\\]|\\[\s\S])*"|[{}\[\]:,]|[^\s{}\[\]:,"]+/g,stack=[];let previous='',m;
 while((m=token.exec(value))){
  const part=m[0];
  if(part==='{'||part==='['){stack.push(part==='{'?new Set():null);if(stack.length>64)throw Error('JSON nesting exceeds 64 levels.')}
  else if(part==='}'||part===']')stack.pop();
  else if(part===':'){const keys=stack.at(-1),key=JSON.parse(previous);if(keys.has(key))throw Error('Duplicate JSON field: remove one occurrence.');keys.add(key)}
  previous=part;
 }
 const pending=[[args,0]];let nodes=0;
 while(pending.length){const [v,depth]=pending.pop();if(++nodes>32768||depth>64)throw Error('JSON structure exceeds bound.');
  if(typeof v==='number'&&!Number.isFinite(v))throw Error('Non-finite numbers are not allowed.');
  if(typeof v==='string'&&/[\uD800-\uDFFF]/u.test(v))throw Error('Invalid Unicode string.');
  if(v!==null&&typeof v==='object')for(const [k,x]of Object.entries(v)){if(/[\uD800-\uDFFF]/u.test(k))throw Error('Invalid Unicode key.');pending.push([x,depth+1])}
 }
 return args;
}
function runner(x,desc){
 const remote=x.kind==='remote',available=!remote||desktop,id=x.row[1];
 const input=node('textarea',null,'runner-input'),out=node('pre',null,'runner-result'),actions=node('div',null,'actions runner-actions');
 const toolbar=node('div',null,'runner-toolbar'),status=node('p',null,'runner-status'),help=node('small',null,'runner-help');
 const exampleObject=x.row[4]??{},example=JSON.stringify(exampleObject,null,2),key=draftKey(x),draft=readDraft(key);
 const fields=node('div',null,'runner-fields');
 fields.setAttribute('aria-label','Example input fields');
 fields.append(node('small','Example fields — not a complete schema'));
 for(const [name,val]of Object.entries(exampleObject).slice(0,20)){const type=val===null?'null':Array.isArray(val)?'array':typeof val;fields.append(node('span',name+' · '+type,'runner-field'))}
 if(!Object.keys(exampleObject).length)fields.append(node('small','No fields in this example.'));

 input.id='runner-input';input.setAttribute('aria-label','Tool input JSON');input.setAttribute('aria-describedby','runner-help runner-status');input.spellcheck=false;input.maxLength=32768;
 input.value=draft??example;input.rows=Math.max(4,Math.min(10,example.split('\n').length));
 help.id='runner-help';help.textContent=remote?(desktop?'Runs a read against the public provider. Only submit public information.':'Use the desktop launcher or connected Pocket plugin to run this provider request.'):'Runs on this device, without network access. Edit the example JSON to use your own data.';
 help.textContent+=' Drafts stay only in this open page; Reset example discards the draft.';
 status.id='runner-status';status.setAttribute('role','status');status.setAttribute('aria-live','polite');
 out.setAttribute('aria-label','Tool result JSON');out.tabIndex=0;out.hidden=true;
 let lastResult=null,busy=false,revision=0;
 function say(message,tone='neutral'){status.textContent=message;status.dataset.tone=tone;}
 function invalidate(){revision++;lastResult=null;out.hidden=true;out.textContent='';copyResult.disabled=true;}
 function edited(){invalidate();input.removeAttribute('aria-invalid');const stored=rememberDraft(key,input.value,example);say(stored==='oversized'?'Input too large to remember · reduce to 32 KiB.':'Input changed · check or run your tool.');}
 function onError(error){input.setAttribute('aria-invalid','true');say('Input invalid or refused · '+error.message,'error');}
 function readInput(){const args=parseRunnerInput(input.value);if(!remote)execValidate(id,args);return args;}
 async function copy(value,button){
  try{await navigator.clipboard.writeText(value);const old=button.textContent;button.textContent='Copied';setTimeout(()=>{if(button.isConnected)button.textContent=old},1600)}
  catch{const fallback=node('textarea',null,'runner-copy');fallback.value=value;fallback.readOnly=true;fallback.setAttribute('aria-label','Copyable JSON');toolbar.after(fallback);fallback.focus();fallback.select();fallback.addEventListener('blur',()=>fallback.remove(),{once:true});say('Copy the selected text using your device.');}
 }
 const check=button('Check input',()=>{try{readInput();input.removeAttribute('aria-invalid');say(remote?'JSON is valid · provider schema checked by the host when run.':'Input valid · local route accepted.','ok')}catch(error){onError(error)}});
 const format=button('Format JSON',()=>{try{const args=parseRunnerInput(input.value);input.value=JSON.stringify(args,null,2);edited();say('JSON formatted.')}catch(error){onError(error)}});
 const reset=button('Reset example',()=>{input.value=example;edited();input.focus();say('Example restored.');});
 toolbar.append(check,format,reset);
 const copyResult=button('Copy result',()=>lastResult!==null?copy(lastResult,copyResult):undefined);copyResult.disabled=true;
 const copyInput=button('Copy input',()=>{try{return copy(JSON.stringify(parseRunnerInput(input.value),null,2),copyInput)}catch(error){onError(error)}});
 const copyRequest=button('Copy for AI',()=>{try{const args=readInput();return copy('Use pocket_execution to plan this request first. Confirm host access and explicitly authorize execution only after reviewing the plan.\n'+JSON.stringify({operation:'plan',route:id,arguments:args}),copyRequest)}catch(error){onError(error)}});
 const run=button(remote?'Run public query':'Run locally',async()=>{
  if(busy)return;let args;
  try{args=readInput();input.removeAttribute('aria-invalid')}catch(error){invalidate();onError(error);return}
  invalidate();const runVersion=revision;busy=true;run.disabled=input.disabled=check.disabled=format.disabled=reset.disabled=copyInput.disabled=copyRequest.disabled=true;
  say(remote?'Contacting the public provider…':'Calculating locally…');const started=performance.now();
  try{
   let result;
   if(!remote)result=await localCompute(id,args);
   else{
    const res=await fetch('/api/local-execute',{method:'POST',headers:{'Content-Type':'application/json','X-Pocket-Token':token},body:JSON.stringify({route:id,arguments:args})});
    const receipt=await res.json();if(!res.ok||receipt.status!=='EXECUTED')throw Error(receipt.detail||receipt.status||'Provider unavailable');result=receipt.result;
   }
   if(runVersion===revision&&out.isConnected){lastResult=JSON.stringify(result,null,2);out.textContent=lastResult;out.hidden=false;copyResult.disabled=false;say('Executed · '+(remote?'public read':'local calculation')+' · '+Math.round(performance.now()-started)+' ms','ok')}
  }catch(error){if(out.isConnected)say('Unable to run · '+error.message,'error')}
  finally{busy=false;run.disabled=input.disabled=check.disabled=format.disabled=reset.disabled=copyInput.disabled=copyRequest.disabled=false;if(out.isConnected&&!out.hidden)out.scrollIntoView({block:'nearest'})}
 },'primary');
 input.oninput=edited;
 desc.append(node('h3',id),help,fields,toolbar,input,status);
 if(available)actions.append(run);
 else actions.append(button('Get desktop plugin',()=>location.assign(hub+'/pocket.zip'),'primary'));
 actions.append(copyInput,copyRequest,copyResult);
 desc.append(actions,out);say(draft!==null?'Draft restored · check or run before using results.':remote?'Ready for input · public read':'Ready for input · local route');
 if(remote)link(desc,x.row[7],'Provider ↗')
}
function info(mode){
 oldFocus=document.activeElement;
 const d=node('div',null,'desc');d.append(node('div','POCKET TO INFINITY   /   GALAXY','mono'));
 if(mode==='ai'){
 const text='Use Pocket to Infinity for this task. Start at '+hub+'/.well-known/ai-catalog.json. If the plugin is connected, call pocket_execution with operation list and validate the chosen route with plan before execution. Otherwise use the public catalog to find a route supported by your host.';
 d.append(heading('AI access'),node('p','Give this instruction to a model with web access. The connected plugin uses pocket_to_infinity for discovery and pocket_execution for approved calls.'),node('pre',text),copyBtn('Copy instruction',text),node('h3','On your computer'),node('p','The download includes a Python MCP server with pocket_execution_routes and pocket_execute. External actions need the corresponding provider connection.'));
 link(d,hub+'/.well-known/ai-catalog.json','AI guide ↗');link(d,hub+'/openapi.json','API schema ↗');link(d,hub+'/classic','Classic view ↗')
 }else{
 d.append(heading('Take it with you'),node('p','Open the HTML file in a browser to explore and calculate offline. The desktop plugin also runs public data queries and multi-step workflows through Python 3.10 or newer.'));
 const box=node('div',null,'actions');
 for(const [path,label]of [['/atlas','Open Star Atlas'],['/atlas.html','Offline Star Atlas'],['/pocket.zip','Desktop plugin ZIP'],['/offline.html','Offline galaxy'],['/api/galaxy','Catalog JSON']]){
 const a=node('a',label,'secondary btn');a.href=hub+path;if(path!=='/atlas')a.download=path==='/api/galaxy'?'Galaxy.json':'';box.append(a)}
 d.append(box,node('small','Includes public catalog references. Model weights, provider accounts and private archives are separate.'))
 }
 panel.replaceChildren(d);show(true)
}
$('ai').onclick=()=>info('ai');$('save').onclick=()=>info('download');
async function localCompute(id,args){
 if(!items.some(x=>x.kind==='local'&&x.row[1]===id))throw Error('Local route unavailable');
 const valid=execValidate(id,args);
 if(id.startsWith('pocket.')){
 if(id==='pocket.overview')return {counts};
 const word=valid.query.toLowerCase(),exact=id==='pocket.get';
 return items.filter(x=>!x.run&&(valid.kind==='any'||valid.kind===x.kind)&&(exact?x.row[1].toLowerCase()===word:x.text.includes(word))).slice(0,valid.limit||1).map(x=>({id:x.id,name:x.row[1],description:x.description,...reference(x)}))
 }
 const answer=await execHandler(id,valid,null,()=>{throw Error('Network access is disabled')});
 if(JSON.stringify(answer).length>2000000)throw Error('Output exceeds size limit');
 return answer
}
const snapshot=$('snapshot');
async function loadApp(){
 try{start(snapshot?JSON.parse(snapshot.textContent):await (await fetch('/api/galaxy')).json())}
 catch(error){console.error(error);$('title').textContent='Galaxy unavailable';$('summary').textContent='Reload the page or use the classic catalog.';$('action').textContent='Classic catalog';$('preview').onclick=()=>location.assign(hub+'/classic')}
}
loadApp();
