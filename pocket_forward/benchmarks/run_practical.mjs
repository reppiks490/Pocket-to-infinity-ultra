import assert from 'node:assert/strict';import{readFileSync}from'node:fs';import{pathToFileURL}from'node:url';const worker=(await import(process.env.PRACTICAL_WORKER?pathToFileURL(process.env.PRACTICAL_WORKER).href:'../dist/server/index.js')).default;
const cases=JSON.parse(readFileSync(process.env.PRACTICAL_CASES||new URL('./practical_cases.json',import.meta.url))),py=JSON.parse(readFileSync(process.argv[2]||new URL('./baseline-python.json',import.meta.url)));
let dispatch=0,id=0;const native=globalThis.fetch;globalThis.fetch=async()=>{dispatch++;throw Error('forbidden network')};
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'bench@example.test'};
async function call(a,auth=true){let r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-email':'bench@example.test','oai-authenticated-user-id':'benchmark'}:{},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:a}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
function checks(got,want){if(Array.isArray(want)){assert.equal(got.length,want.length);want.forEach((v,i)=>checks(got[i],v));}else if(want!==null&&typeof want==='object'){for(const[k,v]of Object.entries(want))checks(got[k],v);}else if(typeof want==='number'){assert.ok(Math.abs(got-want)<=1e-10*Math.max(1,Math.abs(want)),got+'!='+want);}else assert.equal(got,want);}
const drift=[];
function recEqual(w,p,label=''){assert.equal(w.attempted,false);const a=[w.status,w.selected??null,w.candidates?.map(x=>x.route),w.steps],b=[p.status,p.selected??null,p.candidates?.map(x=>x.route),p.steps];if(JSON.stringify(a)!==JSON.stringify(b))drift.push({label,worker:a,python:b});}
let rows=[],denied=0;
try{
for(let i=0;i<cases.length;i++){
 const c=cases[i],p=py.cases[i],args=c.steps?{workflow_intents:c.steps}:{route_arguments:c.arguments},w=await call({operation:'recommend',query:c.prompt,arguments:args});
 recEqual(w,p.recommendation,c.id);const ready=c.public?w.status==='PUBLIC_READ_NOT_SELECTED'&&w.candidates[0]?.route===c.route:c.steps?w.status==='INTENT_WORKFLOW_PLANNED':w.status==='MATCH_READY'&&w.selected===c.route;const row={id:c.id,recommendation:w,correct_ready:ready,result:null};const no=await call({operation:'recommend',query:c.prompt,arguments:args},false);recEqual(no,p.recommendation);
 if(c.public){const q=await call({operation:'recommend',query:c.prompt,arguments:{...args,allow_public:true}});recEqual(q,p.authorized_plan);row.public_evidence='PLAN_ONLY_NO_FRESH_READ';row.authorized_plan=q;}
 else if(c.steps&&ready){const r=await call({operation:'workflow_execute',steps:w.steps});assert.equal(r.status,'WORKFLOW_EXECUTED');checks(r.steps.at(-1).receipt.result,c.expect);assert.match(r.result_sha256,/^[a-f0-9]{64}$/);row.result=r;assert.equal((await call({operation:'workflow_execute',steps:w.steps},false)).status,'REFUSED');denied++;}
 else if(!c.steps){const q=await call({operation:'recommend',query:'route:'+c.route,arguments:args});recEqual(q,p.explicit_fallback);const r=await call({operation:'execute',route:c.route,arguments:c.arguments});assert.equal(r.status,'EXECUTED');checks(r.result,c.expect);assert.match(r.result_sha256,/^[a-f0-9]{64}$/);row.result=r;assert.equal((await call({operation:'execute',route:c.route,arguments:c.arguments},false)).status,'REFUSED');denied++;}
 if(c.paraphrase){const q=await call({operation:'recommend',query:c.paraphrase,arguments:args});recEqual(q,p.paraphrase);row.paraphrase=q;}
 rows.push(row);
}
for(const c of py.controls){const w=await call({operation:'recommend',query:c.query,arguments:c.options});recEqual(w,c.result,c.query);assert.equal(w.status,c.expected);}
assert.equal(dispatch,0);
}finally{globalThis.fetch=native;}
console.log(JSON.stringify({cases:rows,summary:{local_direct_ready:rows.filter(x=>x.id.startsWith('D')&&x.correct_ready).length,local_workflow_ready:rows.filter(x=>x.id.startsWith('W')&&x.correct_ready).length,public_gated_plans:rows.filter(x=>x.id.startsWith('P')&&x.correct_ready).length,local_results_verified:rows.filter(x=>x.result!==null).length,paraphrase_correct:rows.filter((x,i)=>x.paraphrase?.selected===cases[i].route&&!!cases[i].paraphrase).length,paraphrase_total:cases.filter(x=>x.paraphrase).length,owner_execute_refusals:denied,network_dispatch:dispatch,diagnostic_drift_count:drift.length},diagnostic_drift:drift},null,2));
