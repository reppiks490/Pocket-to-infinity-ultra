import assert from 'node:assert/strict';
import worker from '../dist/server/index.js';
const base={title:'VAT rates',base_path:'/vat-rates',public_updated_at:null,document_type:'guide',locale:'en',publishing_app:'publisher'};
const cases=[base,...['base_path','title','document_type'].map(k=>Object.fromEntries(Object.entries(base).filter(([f])=>k!==f))),{...base,base_path:'/income-tax'},{...base,title:''},{...base,document_type:null}];
let clock=Date.now(),calls=0,fixture;const now=Date.now,old=globalThis.fetch;Date.now=()=>clock;globalThis.fetch=async(url,opts)=>{calls++;assert.equal(url,'https://www.gov.uk/api/content/vat-rates');assert.equal(opts.method,'GET');return new Response(JSON.stringify(fixture),{headers:{'content-type':'application/json'}})};
try{
 for(let i=0;i<cases.length;i++){fixture=cases[i];clock+=6000;
 const r=await worker.fetch(new Request('https://pocket.test/mcp',{method:'POST',headers:{'content-type':'application/json','oai-authenticated-user-email':'owner@example.test','oai-authenticated-user-id':'p13-test'},body:JSON.stringify({jsonrpc:'2.0',id:i,method:'tools/call',params:{name:'pocket_execution',arguments:{operation:'execute',route:'govuk.content_metadata',arguments:{slug:'vat-rates'}}}})}),{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'owner@example.test'},{});
 const out=JSON.parse((await r.json()).result.content[0].text);assert.equal(out.status,i?'PROVIDER_FAILED':'EXECUTED');if(!i)assert.deepEqual(out.result.records,base);else assert.equal(out.result,undefined);
 }
 assert.equal(calls,cases.length);console.log('7 GOV.UK page metadata Worker fixture controls PASS, 0 network, no retries');
}finally{Date.now=now;globalThis.fetch=old}
