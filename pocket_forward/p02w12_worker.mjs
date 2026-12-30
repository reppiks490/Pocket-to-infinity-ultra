import {readFile,writeFile,open} from 'node:fs/promises';
import worker from './dist/server/index.js';
const specs=JSON.parse(await readFile(new URL('./p02w12-candidates.json',import.meta.url)));
const groups=new Map();
for(const [n,s] of Object.entries(specs)){if(!groups.has(s.origin))groups.set(s.origin,[]);groups.get(s.origin).push([n,s]);}
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
let seq=0;
async function call(args){
  const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'verified-fixture'},body:JSON.stringify({jsonrpc:'2.0',id:++seq,method:'tools/call',params:{name:'pocket_execution',arguments:args}})}),env,{});
  const payload=await r.json();return JSON.parse(payload.result.content[0].text);
}
const receipts=[];
async function verify(group){for(const [route,s] of group){let r=await call({operation:'execute',route,arguments:s.sample});let v={route,status:r.status,attempted:r.attempted,detail:r.detail,result_sha256:r.result_sha256,result:r.result,verified_at:new Date().toISOString()};receipts.push(v);const f=await open("p02w12-worker-receipts.ndjson","a");try{await f.write(JSON.stringify(v)+"\n");await f.sync()}finally{await f.close()}console.log(route,r.status,r.detail??'',r.result?.returned_count??'');if(r.status!=='EXECUTED'&&/rate limit|HTTP 403|HTTP 401/i.test(r.detail??''))break;await new Promise(x=>setTimeout(x,Math.max(5500,(s.minimum_interval_ms??0)+200)));}}
const gs=[...groups.values()];for(let i=0;i<gs.length;i+=2)await Promise.all(gs.slice(i,i+2).map(verify));
await writeFile('p02w12-worker-receipts.json',JSON.stringify(receipts,null,2)+'\n');
