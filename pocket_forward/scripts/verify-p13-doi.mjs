import assert from 'node:assert/strict';import worker from '../dist/server/index.js';
const DOI='10.1038/nature12373',DATA='10.14454/qdd3-ps68',agency={id:'crossref',label:'Crossref'},cases=[];
for(const[route,doi,key,fields]of [['crossref.work',DOI,'DOI',{title:['Article']}],['crossref.agency',DOI,'DOI',{agency}],['datacite.doi',DATA,'doi',{titles:[{title:'Dataset'}]}]])for(const[id,valid]of [[doi,true],[doi.toUpperCase(),true],['10.1000/other',false],[null,false],[42,false]])cases.push([route,doi,{...fields,...(id===null?{}:{[key]:id})},valid]);
for(const a of [null,{}, {id:''},{id:'crossref',label:' '},'Crossref'])cases.push(['crossref.agency',DOI,{DOI,agency:a},false]);
let fixture,origin,calls=0,failed=0;const real=globalThis.fetch,now=Date.now;let clk=now();Date.now=()=>clk;
globalThis.fetch=async(url,opts)=>{calls++;assert.equal(new URL(url).origin,origin);assert.equal(opts.method,'GET');return new Response(JSON.stringify(fixture),{headers:{'content-type':'application/json'}})};
try{for(const[route,doi,row,valid]of cases){clk+=100000;origin=route.startsWith('crossref.')?'https://api.crossref.org':'https://api.datacite.org';fixture=route==='datacite.doi'?{data:{attributes:row}}:{message:row};
 const req=new Request('https://pocket.test/mcp',{method:'POST',headers:{'oai-authenticated-user-email':'test@example.test','oai-authenticated-user-id':'test'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:{doi}}}})});
 const r=JSON.parse((await (await worker.fetch(req,{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'test@example.test'},{})).json()).result.content[0].text);
 if(r.status!==(valid?'EXECUTED':'PROVIDER_FAILED')){console.error(route,row,r.status);failed++}else if(!valid)assert.equal(r.result,undefined);
}assert.equal(calls,cases.length);assert.equal(failed,0);console.log(cases.length,'DOI identity fixture calls PASS, no physical requests')}finally{globalThis.fetch=real;Date.now=now}
