import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {TextEncoder} from 'node:util';
import worker from '../dist/server/index.js';
const raw=fs.readFileSync('build-galaxy/Pocket-Galaxy.html','utf8');
// Use the actual document opening tag. The inline application itself contains
// the literal string "<script>" while assembling downloaded HTML.
const scriptStart=raw.indexOf('<script>'),scriptEnd=raw.lastIndexOf('</script>');
assert.ok(scriptStart>=0&&scriptEnd>scriptStart,'Generated Atlas script tags are missing');
const shipped=raw.slice(scriptStart+8,scriptEnd);
const computation=shipped.slice(0,shipped.indexOf('function createGalaxy'));
const extract=(a,b)=>{let x=shipped.indexOf(a),y=shipped.indexOf(b,x+1);assert.ok(x>=0&&y>x,a);return shipped.slice(x,y)};
const atlas=shipped.slice(shipped.indexOf('/* Independent Mission Atlas workspace'));
assert.ok(atlas.includes('function atlasBuildPlan'));
class E{
 constructor(tag,txt='',cls=''){this.tag=tag;this.textContent=txt??'';this.className=cls??'';this.children=[];this.attrs={};this.hidden=false;this.disabled=false;this.value='';this.isConnected=true}
 append(...v){this.children.push(...v)}
 replaceChildren(...v){this.children=v}
 setAttribute(k,v){this.attrs[k]=String(v)}
 focus(){this.focused=true}
}
const node=(...a)=>new E(...a),button=(text,fn,cls)=>{const b=node('button',text,cls);b.onclick=fn;return b};
const catalog=JSON.parse(fs.readFileSync('build-galaxy/catalog.json','utf8'));
const rows=catalog.rows.map((row,i)=>({row,i,id:'PTI-'+String(i+1).padStart(5,'0'),kind:row[0],run:row[0]==='local'||row[0]==='remote',description:row[2],text:row.join(' ').toLowerCase()}));
let calls=0,copyText='';const storage=new Map();
let closed=false;const sandbox={TextEncoder,console,node,button,dialog:{close(){closed=true}},window:{addEventListener(){}},$:()=>node('button'),items:rows,counts:catalog.counts,desktop:false,token:'fixture',navigator:{onLine:true,clipboard:{writeText:async x=>{copyText=x}}},localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},fetch:async()=>{calls++;throw Error('Unexpected public dispatch')}};
const ctx=vm.createContext(sandbox);
vm.runInContext(computation+'\n'+extract('function reference(x){','function heading(')+'\n'+extract('function parseRunnerInput(','function runner(')+'\n'+extract('async function localCompute(','const snapshot=')+'\n'+atlas+'\nthis.api={ATLAS_RECIPES,ATLAS_MISSIONS,atlasBuildPlan,atlasHostPlan,atlasLocalRun,atlasKnownRecipe,atlasStatus,atlasDraw,atlasRenderRunner,atlasRemember,atlasDrafts,atlasFavorites,atlasSave,localCompute,view:x=>atlasView=x,tour:x=>atlasTour=x};',ctx);
const api=ctx.api,recipes=api.ATLAS_RECIPES.filter(x=>!x.missionOnly);assert.equal(recipes.length,12);assert.equal(api.ATLAS_MISSIONS.length,6);
const resultMap={};
for(const r of api.ATLAS_RECIPES){
 const known=api.atlasKnownRecipe(r.id);
 if(['solar','lunar','airport'].includes(r.id)){assert.equal(known,true);await assert.rejects(()=>api.atlasLocalRun(r.id,r.sample,api.localCompute));continue}
 assert.equal(known,true,r.id);
 if(r.kind==='local'){const x=await api.atlasLocalRun(r.id,r.sample,api.localCompute);assert.equal(x.status,'EXECUTED',r.id+': '+JSON.stringify(x));resultMap[r.id]=x}
 else await assert.rejects(()=>api.atlasLocalRun(r.id,r.sample,api.localCompute));
}
assert.equal(resultMap.holdout.steps[1].result.mae,0);
assert.equal(resultMap.csv.steps[2].result.groups.find(x=>x.value==='A').count,2);
assert.ok(resultMap.signal.steps[0].result.hz.includes(2));
assert.equal(resultMap.geometry.steps[1].result.area,12);
assert.ok(resultMap.finance.steps[1].result.maximum_drawdown>0);
assert.ok(resultMap.monitor.steps[1].result.split>=2);
assert.ok(resultMap.distance.steps[0].result.km>5000);
assert.equal(resultMap.discovery.steps[0].result.length>0,true);
let partial=await api.atlasLocalRun('geometry',{points:[[0,0],[1,1],[2,2]]},api.localCompute);assert.equal(partial.status,'PARTIAL');
assert.throws(()=>api.atlasBuildPlan('holdout',{train:[],holdout:[],alpha:.5,beta:.4}));
assert.equal(calls,0);
const root=node('div'),flatten=e=>[e,...e.children.flatMap(flatten)],find=(e,p)=>{const x=flatten(e).find(p);assert.ok(x,'Control missing');return x},btn=(e,t)=>find(e,x=>x.tag==='button'&&x.textContent===t);
api.view('missions');api.atlasDraw(root);
assert.equal(flatten(root).filter(x=>x.className.startsWith('atlas-mission atlas-')).length,6);
btn(root,'Galaxy').onclick();assert.equal(closed,true);
assert.equal(flatten(root).filter(x=>x.tag==='button'&&x.textContent==='Source unavailable'&&x.disabled).length,0);
api.view('studio');api.atlasDraw(root);
assert.equal(flatten(root).filter(x=>x.className==='atlas-recipe-card').length,12);
const h=node('div');api.atlasRenderRunner(recipes.find(x=>x.id==='holdout'),h);
await btn(h,'Run locally').onclick();const out=find(h,x=>x.attrs['aria-label']==='Recipe result JSON');assert.equal(JSON.parse(out.textContent).steps[1].result.mae,0);
const field=find(h,x=>x.attrs['aria-label']==='Recipe input JSON');field.value=JSON.stringify({train:[3,5,7,9],holdout:[10,12],alpha:.5,beta:.4});field.oninput();assert.equal(out.hidden,true);assert.equal(btn(h,'Copy result').disabled,true);
const reopen=node('div');api.atlasRenderRunner(recipes.find(x=>x.id==='holdout'),reopen);assert.equal(find(reopen,x=>x.attrs['aria-label']==='Recipe input JSON').value,field.value);btn(reopen,'Reset sample').onclick();assert.equal(api.atlasDrafts.has('holdout'),false);
btn(reopen,'☆ Save').onclick();assert.equal(api.atlasFavorites.has('holdout'),true);assert.ok(storage.get('pocketAtlasFavoritesV1').includes('holdout'));
api.view('saved');api.atlasDraw(root);assert.equal(flatten(root).filter(x=>x.className==='atlas-recipe-card').length,1);
api.view('tours');api.tour(0);api.atlasDraw(root);assert.ok(btn(root,'Previous').disabled);btn(root,'Next').onclick();assert.match(find(root,x=>x.className==='atlas-badge ').textContent,/STEP 2/);
const remote=node('div');api.atlasRenderRunner(recipes.find(x=>x.id==='earthquake'),remote);assert.ok(btn(remote,'Run public query').disabled);await btn(remote,'Copy plan for AI').onclick();assert.equal(JSON.parse(copyText).operation,'plan');assert.equal(JSON.parse(copyText).route,'usgs.earthquake_query');assert.equal(calls,0);
sandbox.navigator.onLine=false;assert.match(api.atlasStatus(recipes.find(x=>x.id==='earthquake')),/Offline/);
// Future-connected mission metadata must only become enabled if exact route is installed.
for(const [id,route,args]of [['solar','noaa_swpc.solar_xray_6h',{limit:20}],['lunar','usno.moon_phases',{date:'2026-12-28',limit:4}],['airport','aviationweather.airport_metadata',{icao:'KORD'}]]){
 const i=rows.findIndex(x=>x.row[1]===route);assert.ok(i>=0);const entry=rows.splice(i,1)[0];assert.equal(api.atlasKnownRecipe(id),false);rows.splice(i,0,entry);assert.equal(api.atlasKnownRecipe(id),true);
 assert.deepEqual(JSON.parse(JSON.stringify(api.atlasHostPlan(id,args))),{operation:'plan',route,arguments:args});
 await assert.rejects(()=>api.atlasLocalRun(id,args,api.localCompute));assert.equal(api.atlasKnownRecipe(id),true);
}
console.log('Atlas actual generated browser local workflows',Object.keys(resultMap).length,'mission/Studio/guide/favorite/draft controls; public non-dispatch and future route detection PASS');
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let seq=0;
async function call(args){const body=JSON.stringify({jsonrpc:'2.0',id:++seq,method:'tools/call',params:{name:'pocket_execution',arguments:args}});const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'local'},body});return JSON.parse((await(await worker.fetch(req,env,{})).json()).result.content[0].text)}
const net=globalThis.fetch;globalThis.fetch=async()=>{throw Error('Unexpected public dispatch')};
let planned=0,executed=0;
try{
 for(const r of api.ATLAS_RECIPES){
  
  const p=api.atlasHostPlan(r.id,r.sample);
  const result=await call(p);assert.equal(result.status,r.kind==='local'?'WORKFLOW_PLANNED':'READY_TO_TEST',r.id+JSON.stringify(result));assert.equal(result.attempted,false);planned++;
  if(r.kind==='local'){
   const run=await call({operation:'workflow_execute',steps:p.steps});assert.equal(run.status,'WORKFLOW_EXECUTED',r.id+JSON.stringify(run));executed++;
   if(r.id==='holdout')assert.equal(run.steps[1].receipt.result.mae,0);
   if(r.id==='geometry')assert.equal(run.steps[1].receipt.result.area,12);
  }
 }
}finally{globalThis.fetch=net}
console.log('Actual Worker canonical recipe plans',planned,'local workflows executed',executed,'no provider dispatch');
fs.mkdirSync('build-galaxy/evidence',{recursive:true});
fs.writeFileSync('build-galaxy/evidence/atlas-recipe-receipts.json',JSON.stringify({browser_local:resultMap,worker_plans:planned,worker_executes:executed},null,2));
