/* Independent Mission Atlas workspace. Canonical Pocket routes only. No new grants. */
const ATLAS_RECIPES=[
 {id:'holdout',name:'Holdout forecast',kind:'local',tag:'FORECAST · 2 STEPS',desc:'Train on earlier observations, forecast untouched holdout values, then measure actual errors.',sample:{train:[3,5,7,9],holdout:[11,13,15],alpha:0.5,beta:0.4}},
 {id:'csv',name:'CSV report',kind:'local',tag:'DATA · 3 STEPS',desc:'Parse a table, infer the observed schema, and count records by a selected column.',sample:{csv:'item,group\nOak,A\nPine,B\nMaple,A\n',group:'group'}},
 {id:'signal',name:'Signal frequency',kind:'local',tag:'SIGNAL · 2 STEPS',desc:'Measure spectral amplitudes and locate peaks in a supplied signal.',sample:{values:[1,0,-1,0,1,0,-1,0],sample_hz:8,threshold:0.5}},
 {id:'climate',name:'Climate sample',kind:'local',tag:'SCIENCE · 2 STEPS',desc:'Summarize supplied temperature anomalies and smooth fluctuations. Sample data is not current climate evidence.',sample:{values:[0.15,0.25,0.18,0.34,0.39,0.42],window:3}},
 {id:'writing',name:'Writing analysis',kind:'local',tag:'TEXT · 2 STEPS',desc:'Measure a draft and compare it with a second version; no external text service.',sample:{draft:'A clear report states the evidence.',revision:'A concise report states the evidence.'}},
 {id:'geometry',name:'Geometry lab',kind:'local',tag:'GEOMETRY · 2 STEPS',desc:'Find a convex hull, then calculate its perimeter and area.',sample:{points:[[0,0],[4,0],[4,3],[0,3],[2,1]]}},
 {id:'finance',name:'Historical sample',kind:'local',tag:'ANALYSIS · 2 STEPS',desc:'Calculate historical returns and drawdown from supplied values. No trading, prediction or investment recommendation.',sample:{values:[100,103,98,107,110]}},
 {id:'monitor',name:'Monitoring sample',kind:'local',tag:'MONITOR · 2 STEPS',desc:'Summarize measurements and identify a candidate mean shift. Static sample, not ongoing monitoring.',sample:{values:[2,2,3,8,8,9],min_segment:2}},
 {id:'discovery',name:'Capability discovery',kind:'local',tag:'CATALOG · 1 STEP',desc:'Search the existing offline Pocket catalog for relevant reference records; discovery is not authority to execute.',sample:{query:'Serena',kind:'adapter',limit:5}},
 {id:'worldbank',name:'World Bank series',kind:'public',tag:'PUBLIC READ · 1 STEP',desc:'Retrieve a bounded economic indicator series. Desktop connection required; historical observations are not a live forecast.',sample:{country:'US',indicator:'NY.GDP.MKTP.CD',limit:5}},
 {id:'earthquake',name:'Earthquake history',kind:'public',tag:'PUBLIC READ · 1 STEP',desc:'Retrieve up to 20 USGS earthquake records of M≥5 for an exact UTC date range (returned sample, not total). Not an emergency alert.',sample:{start:'2024-01-01',end:'2024-01-02'}},
 {id:'npm',name:'npm package lookup',kind:'public',tag:'PUBLIC READ · 1 STEP',desc:'Look up public npm package metadata without installing anything.',sample:{package:'zod'}},
 {id:'solar',name:'Solar X-ray observations',kind:'public',tag:'PUBLIC READ · 1 STEP',desc:'NOAA SWPC six-hour X-ray observation window. Inspect source timestamps; the sample may be several hours old.',sample:{limit:20},missionOnly:true},
 {id:'lunar',name:'Lunar phase dates',kind:'public',tag:'PUBLIC READ · 1 STEP',desc:'USNO calculated lunar phase times (UT) for the supplied date. This is not a live image or current observed phase.',sample:{date:'2026-12-28',limit:4},missionOnly:true},
 {id:'airport',name:'Airport metadata',kind:'public',tag:'PUBLIC READ · 1 STEP',desc:'Public airport metadata by ICAO code. Not live flight positions, schedules, routes or navigation.',sample:{icao:'KORD'},missionOnly:true},
 {id:'distance',name:'Great-circle distance',kind:'local',tag:'GEOGRAPHY · 1 STEP',desc:'Calculate a geographic great-circle distance, not a tracked flight or a navigation plan.',sample:{from:[40.7128,-74.006],to:[51.5074,-0.1278]},missionOnly:true}
];
const ATLAS_MISSIONS=[
 {id:'earth',name:'Earth Pulse',symbol:'◉',tone:'earth',badge:'PUBLIC READ',desc:'Explore historical USGS earthquakes M≥5. Up to 20 returned records; not total events or live safety alerts.',recipe:'earthquake'},
 {id:'solar',name:'Solar Watch',symbol:'☉',tone:'solar',badge:'PUBLIC READ',desc:'NOAA SWPC X-ray observations; source timestamps may be hours old.',recipe:'solar',missing:'Solar X-ray data route is not connected. No live values or simulations are fabricated.'},
 {id:'lunar',name:'Lunar Cycle',symbol:'☾',tone:'lunar',badge:'PUBLIC READ',desc:'USNO calculated lunar phase times in UT for a supplied date.',recipe:'lunar',missing:'Lunar phase data route is not connected. No current phase is inferred.'},
 {id:'flight',name:'Flight Paths',symbol:'↗',tone:'flight',badge:'OFFLINE CALC',desc:'Calculate distance between supplied geographic coordinates. Not live flight traffic.',recipe:'distance'},
 {id:'climate',name:'Climate Lens',symbol:'≋',tone:'climate',badge:'OFFLINE SAMPLE',desc:'Analyze supplied anomaly measurements; no live weather or climate feed.',recipe:'climate'},
 {id:'signal',name:'Signal Lab',symbol:'∿',tone:'signal',badge:'LOCAL CALC',desc:'Explore frequency amplitudes and peaks in provided samples.',recipe:'signal'}
];
const ATLAS_TOURS=[
 {title:'Choose a mission',text:'Explore six mission cards. Every card states whether it is an offline calculation, a public read or unavailable. No missing source appears live.',view:'missions'},
 {title:'Open a Studio recipe',text:'Studio contains twelve curated recipes using existing Pocket routes. Edit the clearly marked sample input, then inspect the exact plan.',view:'studio'},
 {title:'Check and run',text:'Local recipes run only after you press Run. Public reads require the desktop launcher or an authorized connected Pocket host. Edit input to invalidate stale results.',view:'studio'},
 {title:'Save a favorite',text:'Save a recipe ID to this device. Drafts are temporary and never transmitted automatically; refresh clears them.',view:'saved'}
];
const atlasById=id=>ATLAS_RECIPES.find(r=>r.id===id);
const atlasRef=(id,path)=>({$ref:id,path});
const atlasStep=(id,route,arguments_)=>({id,route,arguments:arguments_});
function atlasInputFields(a,keys){
 if(!a||typeof a!=='object'||Array.isArray(a)||Object.keys(a).length!==keys.length||keys.some(k=>!Object.hasOwn(a,k)))throw Error('Use exactly the sample input fields.');
 return a;
}
function atlasBuildPlan(id,input){
 const recipe=atlasById(id);if(!recipe)throw Error('Unknown recipe.');
 const a=atlasInputFields(input,Object.keys(recipe.sample));let steps;
 if(id==='holdout'){
  if(!Array.isArray(a.train)||!Array.isArray(a.holdout)||a.holdout.length<1||a.holdout.length>128)throw Error('Provide a training array and a separate holdout array (1–128 values).');
  steps=[atlasStep('predict','forecast.holt',{values:a.train,alpha:a.alpha,beta:a.beta,horizon:a.holdout.length}),atlasStep('evaluate','forecast.errors',{actual:a.holdout,predicted:atlasRef('predict','/forecast')})];
 }else if(id==='csv')steps=[atlasStep('parse','data.csv_parse',{text:a.csv}),atlasStep('schema','data.schema_infer',{rows:atlasRef('parse','/rows')}),atlasStep('count','data.group_count',{rows:atlasRef('parse','/rows'),key:a.group})];
 else if(id==='signal')steps=[atlasStep('spectrum','signal.spectrum',{values:a.values,sample_hz:a.sample_hz}),atlasStep('peaks','signal.peaks',{values:a.values,threshold:a.threshold})];
 else if(id==='climate')steps=[atlasStep('summary','math.summary',{values:a.values}),atlasStep('smooth','math.moving_average',{values:a.values,window:a.window})];
 else if(id==='writing')steps=[atlasStep('metrics','text.metrics',{text:a.draft}),atlasStep('changes','text.edit_distance',{left:a.draft,right:a.revision})];
 else if(id==='geometry')steps=[atlasStep('hull','geometry.convex_hull',{points:a.points}),atlasStep('area','geometry.polygon',{points:atlasRef('hull','/hull')})];
 else if(id==='finance')steps=[atlasStep('returns','math.returns',{values:a.values,kind:'simple'}),atlasStep('drawdown','math.drawdown',{values:a.values})];
 else if(id==='monitor')steps=[atlasStep('summary','math.summary',{values:a.values}),atlasStep('shift','forecast.split_mean',{values:a.values,min_segment:a.min_segment})];
 else if(id==='discovery')steps=[atlasStep('lookup','pocket.search',{query:a.query,kind:a.kind,limit:a.limit})];
 else if(id==='distance')steps=[atlasStep('distance','geo.great_circle',{from:a.from,to:a.to})];
 else if(id==='worldbank')steps=[atlasStep('series','worldbank.series',{country:a.country,indicator:a.indicator,limit:a.limit})];
 else if(id==='earthquake')steps=[atlasStep('events','usgs.earthquake_query',{start:a.start,end:a.end})];
 else if(id==='npm')steps=[atlasStep('package','npm.latest',{package:a.package})];
 else if(id==='solar')steps=[atlasStep('observations','noaa_swpc.solar_xray_6h',{limit:a.limit})];
 else if(id==='lunar')steps=[atlasStep('phases','usno.moon_phases',{date:a.date,limit:a.limit})];
 else if(id==='airport')steps=[atlasStep('metadata','aviationweather.airport_metadata',{icao:a.icao})];
 else throw Error('Unsupported recipe.');
 return {recipe:id,kind:recipe.kind,steps};
}
function atlasResolve(v,results,depth=0){
 if(depth>20)throw Error('Recipe input nesting exceeds bound.');
 if(Array.isArray(v))return v.map(x=>atlasResolve(x,results,depth+1));
 if(v&&typeof v==='object'){
  if(Object.hasOwn(v,'$ref')){
   if(Object.keys(v).length!==2||!results.has(v.$ref)||!/^\/[A-Za-z0-9_]+$/.test(v.path))throw Error('Missing exact recipe reference.');
   const result=results.get(v.$ref),key=v.path.slice(1);if(!result||!Object.hasOwn(result,key))throw Error('Missing recipe result field.');return result[key];
  }
  return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,atlasResolve(x,results,depth+1)]))
 }
 return v;
}
function atlasHostPlan(id,input){
 const p=atlasBuildPlan(id,input);
 return p.kind==='public'?{operation:'plan',route:p.steps[0].route,arguments:p.steps[0].arguments}:{operation:'workflow_plan',steps:p.steps};
}
async function atlasLocalRun(id,input,compute){
 const plan=atlasBuildPlan(id,input);if(plan.kind!=='local')throw Error('Public reads cannot run in the local recipe runner.');
 const results=new Map(),steps=[];
 for(const s of plan.steps){
  try{const args=atlasResolve(s.arguments,results);const result=await compute(s.route,args);results.set(s.id,result);steps.push({id:s.id,route:s.route,status:'EXECUTED',result})}
  catch(err){steps.push({id:s.id,route:s.route,status:'REFUSED',detail:String(err?.message||'Unable to calculate')});return {status:'PARTIAL',recipe:id,steps}}
 }
 return {status:'EXECUTED',recipe:id,steps};
}
let atlasFavorites=new Set();
try{const r=JSON.parse(localStorage.getItem('pocketAtlasFavoritesV1')||'[]');if(Array.isArray(r))atlasFavorites=new Set(r.filter(id=>ATLAS_RECIPES.some(x=>x.id===id)).slice(0,16))}catch{}
const atlasDrafts=new Map();
function atlasRemember(id,value,example){
 atlasDrafts.delete(id);if(value!==example&&new TextEncoder().encode(value).byteLength<=32768)atlasDrafts.set(id,value);
 while(atlasDrafts.size>16)atlasDrafts.delete(atlasDrafts.keys().next().value)
}
function atlasSave(id){if(atlasFavorites.has(id))atlasFavorites.delete(id);else atlasFavorites.add(id);try{localStorage.setItem('pocketAtlasFavoritesV1',JSON.stringify([...atlasFavorites]))}catch{}}
function atlasStatus(recipe){
 if(!atlasKnownRecipe(recipe.id))return 'Not connected · canonical route unavailable';
 if(recipe.kind==='local')return 'Local · no network required';
 if(typeof navigator!=='undefined'&&navigator.onLine===false)return 'Offline · public source unavailable';
 return desktop?'Public read · ready when explicitly run':'Public read · connected host required';
}
function atlasKnownRecipe(id){try{const r=atlasById(id);return !!r&&atlasRouteAvailable(atlasBuildPlan(id,r.sample))}catch{return false}}
function atlasRouteAvailable(plan){
 return plan.steps.every(s=>items.some(x=>x.run&&x.row[1]===s.route&&x.kind===(plan.kind==='local'?'local':'remote')))
}
async function atlasPublicRun(id,input){
 const p=atlasBuildPlan(id,input);if(p.kind!=='public'||!desktop||navigator.onLine===false)throw Error('Public read requires an online desktop launcher.');
 if(!atlasRouteAvailable(p))throw Error('Canonical route unavailable.');
 const s=p.steps[0],res=await fetch('/api/local-execute',{method:'POST',headers:{'Content-Type':'application/json','X-Pocket-Token':token},body:JSON.stringify({route:s.route,arguments:s.arguments})});
 const r=await res.json();if(!res.ok||r.status!=='EXECUTED')return {status:'REFUSED',recipe:id,steps:[{id:s.id,route:s.route,status:r.status||'REFUSED',detail:r.detail||'Provider unavailable'}]};
 return {status:'EXECUTED',recipe:id,steps:[{id:s.id,route:s.route,status:'EXECUTED',result:r.result,receipt_sha256:r.result_sha256??null}]};
}
let atlasView='missions',atlasSelected='holdout',atlasTour=0,atlasRoot=null,atlasRefreshConnectivity=null;
function atlasBadge(text,cls=''){return node('span',text,'atlas-badge '+cls)}
function atlasSectionTitle(title,desc){const box=node('div',null,'atlas-section-title');box.append(node('h3',title),node('p',desc));return box}
function atlasRecipeCard(r,open){
 const b=button('',()=>open(r.id),'atlas-recipe-card');b.disabled=!atlasKnownRecipe(r.id);b.setAttribute('aria-label',r.name+', '+r.tag);b.append(atlasBadge(r.tag),node('strong',r.name),node('small',r.desc));return b
}
function atlasRenderRunner(recipe,host){
 const section=node('section',null,'atlas-runner');section.setAttribute('aria-label','Studio recipe');
 const headline=node('div',null,'atlas-runner-head'),title=node('h3',recipe.name);
 const favorite=button(atlasFavorites.has(recipe.id)?'★ Saved':'☆ Save',()=>{atlasSave(recipe.id);favorite.textContent=atlasFavorites.has(recipe.id)?'★ Saved':'☆ Save';favorite.setAttribute('aria-pressed',String(atlasFavorites.has(recipe.id)))},'secondary atlas-favorite');
 favorite.setAttribute('aria-pressed',String(atlasFavorites.has(recipe.id)));headline.append(title,favorite);
 const mode=atlasBadge(atlasStatus(recipe),recipe.kind==='local'?'atlas-live':'atlas-public'),desc=node('p',recipe.desc);
 const example=JSON.stringify(recipe.sample,null,2),input=node('textarea',null,'atlas-input');input.setAttribute('aria-label','Recipe input JSON');input.spellcheck=false;input.maxLength=32768;input.value=atlasDrafts.get(recipe.id)??example;
 const status=node('p','Sample input · edit or inspect the exact plan.','atlas-status');status.setAttribute('role','status');status.setAttribute('aria-live','polite');
 const planBox=node('pre',null,'atlas-output');planBox.hidden=true;planBox.tabIndex=0;planBox.setAttribute('aria-label','Recipe plan JSON');
 const resultBox=node('pre',null,'atlas-output');resultBox.hidden=true;resultBox.tabIndex=0;resultBox.setAttribute('aria-label','Recipe result JSON');
 const resultTitle=node('h4','Results');resultTitle.hidden=true;let revision=0,busy=false,latest=null;
 function say(t){status.textContent=t}
 function invalidate(){revision++;latest=null;planBox.hidden=true;resultBox.hidden=true;resultTitle.hidden=true;copyResult.disabled=true}
 function parse(){return parseRunnerInput(input.value)}
 function plan(){const a=parse(),p=atlasBuildPlan(recipe.id,a);if(!atlasRouteAvailable(p))throw Error('Canonical route unavailable.');return {a,p}}
 const inspect=button('Inspect plan',()=>{try{const {a}=plan();planBox.textContent=JSON.stringify(atlasHostPlan(recipe.id,a),null,2);planBox.hidden=false;say('Plan prepared · no provider called. The host validates exact route inputs before execution.')}catch(e){say('Input refused · '+e.message)}});
 const reset=button('Reset sample',()=>{input.value=example;atlasRemember(recipe.id,input.value,example);invalidate();say('Sample restored.');input.focus()});
 const copyPlan=button('Copy plan for AI',async()=>{try{const {a}=plan();await navigator.clipboard.writeText(JSON.stringify(atlasHostPlan(recipe.id,a),null,2));say('Plan copied · review before executing.')}catch(e){try{const {a}=plan();planBox.textContent=JSON.stringify(atlasHostPlan(recipe.id,a),null,2);planBox.hidden=false;planBox.focus();say('Plan displayed · copy manually.')}catch(err){say('Input refused · '+err.message)}}});
 const copyResult=button('Copy result',async()=>{if(latest===null)return;try{await navigator.clipboard.writeText(latest);say('Result copied.')}catch{say('Select the result text to copy manually.')}});copyResult.disabled=true;
 const run=button(recipe.kind==='local'?'Run locally':'Run public query',async()=>{
  if(busy)return;let a;try{({a}=plan())}catch(e){invalidate();say('Input refused · '+e.message);return}
  invalidate();const current=revision;busy=true;input.disabled=run.disabled=inspect.disabled=reset.disabled=copyPlan.disabled=true;say(recipe.kind==='local'?'Running canonical local steps…':'Contacting the public provider…');
  try{
   const receipt=recipe.kind==='local'?await atlasLocalRun(recipe.id,a,localCompute):await atlasPublicRun(recipe.id,a);
   if(current!==revision||!resultBox.isConnected)return;
   latest=JSON.stringify(receipt,null,2);resultBox.textContent=latest;resultBox.hidden=resultTitle.hidden=false;copyResult.disabled=false;
   say(receipt.status==='EXECUTED'?(recipe.kind==='local'?'Fresh local result · computed now.':'Provider response retrieved now · source data may be historical.'):'Recipe '+receipt.status.toLowerCase()+' · inspect step details.');
  }catch(e){if(resultBox.isConnected)say('Unable to run · '+e.message)}
  finally{busy=false;input.disabled=inspect.disabled=reset.disabled=copyPlan.disabled=false;run.disabled=!atlasKnownRecipe(recipe.id)||recipe.kind==='public'&&(!desktop||navigator.onLine===false)}
 },'primary');
 run.disabled=!atlasKnownRecipe(recipe.id)||recipe.kind==='public'&&(!desktop||navigator.onLine===false);
 input.oninput=()=>{atlasRemember(recipe.id,input.value,example);invalidate();say('Input changed · prior result cleared.')};
 atlasRefreshConnectivity=()=>{
  if(!section.isConnected)return;mode.textContent=atlasStatus(recipe);
  if(recipe.kind==='public'){if(!busy){run.disabled=!atlasKnownRecipe(recipe.id)||!desktop||navigator.onLine===false;invalidate();say('Connection changed · previous public result cleared. Inspect or run explicitly.')}}
 };
 const controls=node('div',null,'atlas-controls');controls.append(inspect,reset,copyPlan,run,copyResult);
 section.append(headline,mode,desc,node('small','Editable sample · temporary drafts stay in this open page.'),input,controls,status,planBox,resultTitle,resultBox);
 host.replaceChildren(section);
}
function atlasDraw(root){
 atlasRoot=root;atlasRefreshConnectivity=null;
 const nav=node('div',null,'atlas-nav');
 for(const [id,label]of [['galaxy','Galaxy'],['missions','Missions'],['studio','Studio'],['tours','Guided tours'],['saved','Saved']]){
  const b=button(label,()=>{if(id==='galaxy'){dialog.close();return}atlasView=id;atlasDraw(root)},'atlas-tab');b.setAttribute('aria-pressed',String(atlasView===id));nav.append(b)
 }
 const hero=node('div',null,'atlas-hero');const head=node('div');const heading=node('h2','Mission Atlas');heading.id='itemTitle';head.append(node('div','POCKET / FIELD DESK','atlas-kicker'),heading,node('p','Explore, plan and run real Pocket recipes. Source limits stay visible.'));
 const stats=node('div',null,'atlas-stats');stats.append(node('strong','06'),node('small','Missions'),node('strong','12'),node('small','Studio recipes'));hero.append(head,stats);
 const body=node('div',null,'atlas-body');
 const select=id=>{atlasSelected=id;atlasView='studio';atlasDraw(root)};
 if(atlasView==='missions'){
  body.append(atlasSectionTitle('Mission explorer','Choose a mission. Unconnected sources remain unavailable rather than showing invented live data.'));
  const grid=node('div',null,'atlas-missions');
  for(const m of ATLAS_MISSIONS){
   const card=node('article',null,'atlas-mission atlas-'+m.tone),glyph=node('div',m.symbol,'atlas-symbol');
   const available=!!m.recipe&&atlasKnownRecipe(m.recipe);
   const content=node('div');content.append(atlasBadge(available?(m.badge==='PUBLIC READ'&&navigator.onLine===false?'OFFLINE · PUBLIC READ':m.badge):'NOT CONNECTED',available?'':'atlas-unavailable'),node('h3',m.name),node('p',available?m.desc:(m.missing||'Canonical source unavailable. No live values displayed.')));
   card.append(glyph,content);
   const b=button(available?'Open mission':'Source unavailable',()=>available&&select(m.recipe),'secondary');b.disabled=!available;card.append(b);if(m.id==='flight'&&atlasKnownRecipe('airport'))card.append(button('Airport metadata',()=>select('airport'),'secondary'));grid.append(card)
  }
  body.append(grid)
 }else if(atlasView==='studio'){
  body.append(atlasSectionTitle('Intelligence studio','Twelve curated recipes; each uses only existing canonical Pocket operations.'));
  const layout=node('div',null,'atlas-studio'),rail=node('div',null,'atlas-recipes'),detail=node('div',null,'atlas-detail');
  for(const r of ATLAS_RECIPES.filter(r=>!r.missionOnly||r.id===atlasSelected)){const b=atlasRecipeCard(r,id=>{atlasSelected=id;atlasDraw(root)});b.setAttribute('aria-pressed',String(atlasSelected===r.id));rail.append(b)}
  atlasRenderRunner(atlasById(atlasSelected)||ATLAS_RECIPES[0],detail);layout.append(rail,detail);body.append(layout)
 }else if(atlasView==='tours'){
  body.append(atlasSectionTitle('Guided tours','A short orientation to the real capabilities and their limits.'));
  const t=ATLAS_TOURS[atlasTour],card=node('section',null,'atlas-tour');card.append(atlasBadge('STEP '+(atlasTour+1)+' / '+ATLAS_TOURS.length),node('h3',t.title),node('p',t.text));
  const buttons=node('div',null,'atlas-controls'),prev=button('Previous',()=>{atlasTour=Math.max(0,atlasTour-1);atlasDraw(root)}),next=button('Next',()=>{atlasTour=Math.min(ATLAS_TOURS.length-1,atlasTour+1);atlasDraw(root)},'primary');prev.disabled=atlasTour===0;next.disabled=atlasTour===ATLAS_TOURS.length-1;
  buttons.append(prev,next,button('Open workspace',()=>{atlasView=t.view;atlasDraw(root)}));card.append(buttons);body.append(card)
 }else{
  body.append(atlasSectionTitle('Saved recipes','Favorites are stored on this device; they are not permission grants.'));
  const grid=node('div',null,'atlas-missions');const list=ATLAS_RECIPES.filter(r=>atlasFavorites.has(r.id));if(!list.length)grid.append(node('p','No saved recipes. Open a Studio recipe and press Save.','atlas-empty'));
  for(const r of list)grid.append(atlasRecipeCard(r,select));body.append(grid)
 }
 root.replaceChildren(hero,nav,body);
}
function openAtlas(){
 if(dialog.open||!scene)return;
 oldFocus=document.activeElement;const root=node('div',null,'atlas-workspace');panel.replaceChildren(root);atlasDraw(root);
 const links=node('div',null,'actions');
 link(links,hub+'/atlas','Star Atlas ↗');link(links,hub+'/atlas#studio','Open Studio ↗');link(links,hub+'/atlas#missions','Missions ↗');root.prepend(links);show(false);
}
$('atlas').onclick=()=>openAtlas();
function atlasConnectivityChanged(){
 if(!atlasRoot||!atlasRoot.isConnected)return;
 if(atlasView==='studio')atlasRefreshConnectivity?.();
 else atlasDraw(atlasRoot)
}
window.addEventListener('online',atlasConnectivityChanged);
window.addEventListener('offline',atlasConnectivityChanged);
