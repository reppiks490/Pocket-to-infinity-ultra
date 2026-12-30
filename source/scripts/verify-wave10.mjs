import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import worker from '../dist/server/index.js';
const specs=JSON.parse(await readFile(new URL('../worker/universe-rest-pins.json',import.meta.url)));
const rows=Object.entries(specs).filter(([k])=>/^(gbif|europepmc|usgs)\./.test(k));assert.equal(rows.length,13);
const env={POCKET_EXECUTION_ENABLED:"true",POCKET_EXECUTION_OWNER_EMAIL:"owner@example.test"};
let id=0;
async function call(args){let r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'verified-fixture'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:args}})}),env,{});return JSON.parse((await r.json()).result.content[0].text)}
const groups=new Map();for(const [route,s] of rows){if(!groups.has(s.origin))groups.set(s.origin,[]);groups.get(s.origin).push([route,s])}
const receipts=[];
async function verify(group){for(const [route,s] of group){let r=await call({operation:'execute',route,arguments:s.sample});let v={route,status:r.status,detail:r.detail,hash:r.result_sha256,count:r.result?.returned_count,provider:r.result?.source_provider};receipts.push(v);console.log(JSON.stringify(v));if(r.status!=='EXECUTED'&&/rate limit/i.test(r.detail??''))break;await new Promise(x=>setTimeout(x,1200));}}
await Promise.all([...groups.values()].map(verify));
await writeFile('wave10-live-verification.json',JSON.stringify({receipts,verified:receipts.filter(x=>x.status==='EXECUTED'&&x.count>0).length},null,2)+'\n');
assert.equal(receipts.filter(x=>x.status==='EXECUTED'&&x.count>0).length,rows.length);
