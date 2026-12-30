import assert from 'node:assert/strict';import worker from '../dist/server/index.js';
const project={id:42,name:'GitLab',path_with_namespace:'gitlab-org/gitlab',visibility:'public'},branch={name:'master',commit:{id:'a'.repeat(40),title:'Example change'}};
const cases=[['gitlab.project',{id:'gitlab-org/gitlab'},project,true],['gitlab.project',{id:'42'},project,true],['gitlab.project',{id:'43'},project,false],...[
 {name:'GitLab',path_with_namespace:'gitlab-org/gitlab'},{...project,path_with_namespace:'other/project'},{...project,name:' '},{...project,id:'42'}
].map(x=>['gitlab.project',{id:'gitlab-org/gitlab'},x,false]),['gitlab.branch',{id:'gitlab-org/gitlab',branch:'master'},branch,true],...[
 {name:'master'},{name:'other',commit:branch.commit},{name:'master',commit:{id:'abc'}}
].map(x=>['gitlab.branch',{id:'gitlab-org/gitlab',branch:'master'},x,false])];
let fixture,calls=0,id=0;const old=globalThis.fetch;globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,'https://gitlab.com');assert.equal(opts.method,'GET');return new Response(JSON.stringify(fixture),{headers:{'content-type':'application/json'}})};
try{for(const[route,args,raw,valid]of cases){fixture=raw;const res=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p13-test'},body:JSON.stringify({jsonrpc:'2.0',id:++id,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:args}}})}),{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'},{});const out=JSON.parse((await res.json()).result.content[0].text);assert.equal(out.status,valid?'EXECUTED':'PROVIDER_FAILED');if(!valid)assert.equal(out.result,undefined)}
assert.equal(calls,cases.length);console.log('11 GitLab project/branch identity fixtures PASS, zero physical calls, no retries')}finally{globalThis.fetch=old}
