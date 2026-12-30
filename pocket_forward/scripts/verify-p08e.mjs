import assert from 'node:assert/strict';import{execFileSync}from'node:child_process';import{writeFile}from'node:fs/promises';import worker from '../dist/server/index.js';
const env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'};let id=0,calls=0;const oldFetch=globalThis.fetch;globalThis.fetch=async()=>{calls++;throw Error('network refused')};
async function call(route,args,op='execute'){const q=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p08e-local'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:op,route,arguments:args}}})}),env,{});return JSON.parse((await q.json()).result.content[0].text)}
const cases=JSON.parse(execFileSync('python3',['-c',`
import copy,json
from test_p08e import BIND,CROSS,CITE,CUT
from pocket_executor import Executor,digest
e=Executor();cases=[('research.receipt_binding',BIND),('research.identity_crosswalk',CROSS),('research.citation_witness',CITE)]
a=copy.deepcopy(BIND);a['observations'][0]['result_sha256']='0'*64;a['observations'][0]['observed_at']=CUT;a['observations'][1]['input_sha256']='f'*64;a['observations'][1]['observed_at']='2026-12-28T17:00:01Z';cases.append(('research.receipt_binding',a))
for key in ('source_url','source_provider','returned_count','observed_at'):
 a=copy.deepcopy(BIND);o=a['observations'][0]
 if key=='observed_at':o[key]='2026-12-28'
 else:o['result'][key]={'source_url':'https://api.crossref.org/works/10.1000%2Fother','source_provider':'example.org','returned_count':2}[key]
 cases.append(('research.receipt_binding',a))
a=copy.deepcopy(CROSS);v=a['results'][1];o=copy.deepcopy(v['records'][0]);o['id']='23903749';v['records'].append(o);q=copy.deepcopy(o);q['doi']='10.1000/other';v['records'].append(q);v['returned_count']=3;cases.append(('research.identity_crosswalk',a))
a=copy.deepcopy(CITE);a['results'].append(a['results'][0]);cases.append(('research.citation_witness',a))
a={'results':[{'source_provider':'www.ebi.ac.uk','source_url':'https://www.ebi.ac.uk/europepmc/webservices/rest/MED/1/references','records':[{'source':'MED','id':'2'}],'returned_count':1},{'source_provider':'www.ebi.ac.uk','source_url':'https://www.ebi.ac.uk/europepmc/webservices/rest/MED/2/citations','records':[{'source':'MED','id':'1'}],'returned_count':1}]};cases.append(('research.citation_witness',a))
print(json.dumps([{'route':r,'args':a,'receipt':e.run(r,a,'execute')} for r,a in cases]))
`],{cwd:new URL('../execution-bridge',import.meta.url),encoding:'utf8'}));
const proof=[];for(const c of cases){const w=await call(c.route,c.args);assert.equal(w.status,c.receipt.status,JSON.stringify(w));if(w.status==='EXECUTED')assert.deepEqual(w.result,c.receipt.result);else assert.equal(w.attempted,false);proof.push({route:c.route,status:w.status,worker:w,portable:c.receipt})}
assert.equal(calls,0);globalThis.fetch=oldFetch;await writeFile('p08e-parity.json',JSON.stringify({proof,provider_dispatches:calls,historical_metadata_receipts:4},null,2));console.log(JSON.stringify({cases:proof.length,positive:proof.filter(x=>x.status==='EXECUTED').length,negative:proof.filter(x=>x.status==='REFUSED').length,network_dispatch:calls,real_saved_metadata_receipts:4}));
