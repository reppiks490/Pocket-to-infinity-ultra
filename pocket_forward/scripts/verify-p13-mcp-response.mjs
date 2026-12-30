import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from '../dist/server/index.js';
const pins=JSON.parse(await readFile('worker/upstream-pins.json','utf8'));let route='aws.list_regions',pin=pins[route],args={};
const original=globalThis.fetch,env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};
let num=0,id=0,calls=[],kind='ok',sse=false;
globalThis.fetch=async(url,opts)=>{
 assert.equal(url,pin.endpoint);assert.equal(opts.redirect,'error');assert.equal(opts.method,'POST');assert.ok(!opts.headers.Authorization);
 const q=JSON.parse(opts.body);calls.push(q.method);if(q.method==='notifications/initialized')return new Response(null,{status:202});
 let result=q.method==='initialize'?{protocolVersion:'2025-11-25',capabilities:{tools:{}}}:q.method==='tools/list'?{tools:[{name:pin.name,inputSchema:pin.schema,annotations:pin.reviewedMissingHint?{}:{readOnlyHint:true}}]}:{content:[{type:'text',text:'valid café 😀'}]};
 if(q.method==='tools/call'&&route==='earthdata.collections'){result={content:[{type:'text',text:kind==='nested_duplicate'?'{"status":"error","status":"success"}':kind==='nested_overflow'?'{"status":"success","ignored":1e400}':kind==='nested_surrogate'?'{"status":"success","x":"\\ud800"}':'{"status":"success","results":[]}'}]}}
 let raw=JSON.stringify({jsonrpc:'2.0',id:q.id,result});
 if(q.method==='tools/list'&&kind==='duplicate_grant')raw=raw.replace('"readOnlyHint":true','"readOnlyHint":false,"readOnlyHint":true');
 if(q.method==='tools/call'){
  if(kind==='duplicate')raw=raw.replace('"content":','"isError":true,"isError":false,"content":');
  if(kind==='escaped_duplicate')raw=raw.replace('"content":','"isError":true,"\\u0069sError":false,"content":');
  if(kind==='overflow')raw=raw.replace('"content":','"ignored":1e400,"content":');
  if(kind==='surrogate')raw=raw.replace('"content":','"ignored":"\\ud800","content":');
  if(kind==='deep')raw=raw.replace('"content":','"ignored":'+'['.repeat(65)+'0'+']'.repeat(65)+',"content":');
  if(kind==='wide')raw=raw.replace('"content":','"ignored":['+'0,'.repeat(262144)+'0],"content":');
  if(kind==='ambiguous')raw=raw.slice(0,-1)+',"error":null}';
  if(kind==='result_array')raw=JSON.stringify({jsonrpc:'2.0',id:q.id,result:[]});
  if(kind==='invalid_utf8')raw=raw.replace('valid café 😀','INVALIDBYTE');
 }
 if(sse){raw=': fixture\n\ndata: '+raw+'\n\n';if(q.method==='tools/call'&&kind==='event_flood')raw='data: {"jsonrpc":"2.0","method":"notifications/progress"}\n\n'.repeat(1025)+raw}
 if(q.method==='tools/call'&&kind==='invalid_utf8'){const [a,b]=raw.split('INVALIDBYTE');raw=Buffer.concat([Buffer.from(a),Buffer.from([255]),Buffer.from(b)])}
 return new Response(raw,{headers:{'content-type':sse?'text/event-stream':'application/json','mcp-session-id':'fixture'}});
}
async function call(){return JSON.parse((await(await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'fixture'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:args}}})}),env,{})).json()).result.content[0].text)}
try{
 for(const transport of [false,true]){sse=transport;
  for(const scenario of ['ok','duplicate','escaped_duplicate','duplicate_grant','overflow','surrogate','deep','wide','ambiguous','result_array','invalid_utf8',...(sse?['event_flood']:[])]){
   kind=scenario;calls=[];const r=await call();assert.equal(r.status,kind==='ok'?'EXECUTED':'PROVIDER_FAILED',JSON.stringify({kind,sse,status:r.status}));
   if(kind==='ok')assert.equal(r.result.content[0].text,'valid café 😀');else assert.equal('result' in r,false);
   assert.equal(calls.filter(x=>x==='tools/call').length,kind==='duplicate_grant'?0:1);num++;
  }
 }
 route='earthdata.collections';pin=pins[route];args={keyword:'ocean',limit:1};sse=false;
 for(const scenario of ['nested_duplicate','nested_overflow','nested_surrogate','nested_ok']){kind=scenario;calls=[];const r=await call();assert.equal(r.status,kind==='nested_ok'?'EXECUTED':'PROVIDER_FAILED');if(kind!=='nested_ok')assert.equal('result' in r,false);num++}
 console.log(JSON.stringify({controls:num,network:false}));
}finally{globalThis.fetch=original}
