import assert from 'node:assert/strict';import{createHash}from'node:crypto';import{execFileSync}from'node:child_process';import{writeFileSync}from'node:fs';import worker from '../dist/server/index.js';
const S='dev.sri_verify',C='dev.sri_compare',matrix=[],neg=[];const algos=['sha256','sha384','sha512'];const integrity=(alg,b)=>alg+'-'+createHash(alg).update(b).digest('base64');
for(let n of [0,1,2,3,7,16,63,64,65,127,128,129,256,1024,4096,11999,12000]){
 const bytes=Buffer.from(Array.from({length:n},(_,i)=>(i*73+n)%256)),other=Buffer.concat([bytes,Buffer.from([1])]),enc=bytes.toString('base64');
 for(const alg of algos){const wanted=integrity(alg,bytes),wrong=integrity(alg,other);
  matrix.push([S,{bytes_base64:enc,integrity:wanted},{algorithm:alg,computed_integrity:wanted,matched:true,strongest_candidates:1,bytes:n,authenticity_proven:false}],
   [S,{bytes_base64:enc,integrity:wrong},{algorithm:alg,computed_integrity:wanted,matched:false,strongest_candidates:1,bytes:n,authenticity_proven:false}],
   [S,{bytes_base64:enc,integrity:wrong+' '+wanted},{algorithm:alg,computed_integrity:wanted,matched:true,strongest_candidates:2,bytes:n,authenticity_proven:false}]);
 }
 const hi=integrity('sha512',bytes),wrongHi=integrity('sha512',other),low=integrity('sha256',bytes);
 matrix.push([S,{bytes_base64:enc,integrity:low+' '+wrongHi},{algorithm:'sha512',computed_integrity:hi,matched:false,strongest_candidates:1,bytes:n,authenticity_proven:false}],
  [C,{before:hi+' '+low,after:low},{comparison:'STRENGTH_CHANGED',before_strongest:'sha512',after_strongest:'sha256',strength_downgrade:true,shared_digest_counts:{sha256:1},metadata_only:true,authenticity_proven:false}],
  [C,{before:hi+' '+low,after:wrongHi+' '+low},{comparison:'STRONGEST_DIGEST_DISJOINT',before_strongest:'sha512',after_strongest:'sha512',strength_downgrade:false,shared_digest_counts:{sha256:1,sha512:0},metadata_only:true,authenticity_proven:false}],
  [C,{before:hi+' '+low,after:wrongHi+' '+hi},{comparison:'STRONGEST_DIGEST_INTERSECTION',before_strongest:'sha512',after_strongest:'sha512',strength_downgrade:false,shared_digest_counts:{sha512:1},metadata_only:true,authenticity_proven:false}]);
}
const valid=integrity('sha256',Buffer.from('hi'));
for(const b of ['aGk','aGm=','aGk=\n','aGk===','aGk-','a'.repeat(16001),null])neg.push([S,{bytes_base64:b,integrity:valid}]);
for(const i of ['',valid+'  '+valid,valid+' '+valid,'sha1-'+valid.split('-')[1],'SHA256-'+valid.split('-')[1],valid+'?x','sha256-YQ==',valid+'\n','sha512-'+valid.split('-')[1],Array(17).fill(valid).join(' ')])neg.push([S,{bytes_base64:'aGk=',integrity:i}]);
neg.push([C,{before:valid,after:'sha1-YQ=='}],[S,{bytes_base64:'aGk=',integrity:valid,extra:1}]);
const py=JSON.parse(execFileSync('python3',['-c',`import json,sys;from pocket_executor import Executor;e=Executor();print(json.dumps([e.run(r,a,'execute') for r,a in json.load(sys.stdin)]))`],{cwd:new URL('../execution-bridge',import.meta.url),input:JSON.stringify([...matrix.map(x=>x.slice(0,2)),...neg]),encoding:'utf8',maxBuffer:32*1024*1024}));
const email='p09@example.test',env={POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:email};let id=0;
async function call(operation,route,args,auth=true){let req=new Request('https://pocket.test/mcp',{method:'POST',headers:auth?{'oai-authenticated-user-id':'p09','oai-authenticated-user-email':email}:{},body:JSON.stringify({id:++id,jsonrpc:'2.0',method:'tools/call',params:{name:'pocket_execution',arguments:{operation,route,arguments:args}}})});let r=await(await worker.fetch(req,env,{})).json();return JSON.parse(r.result.content[0].text)}
let native=globalThis.fetch,calls=0;globalThis.fetch=async()=>{calls++;throw Error('network forbidden')};
try{for(let i=0;i<matrix.length;i++){const[r,a,want]=matrix[i],w=await call('execute',r,a);assert.equal(w.status,'EXECUTED',JSON.stringify(w));assert.deepEqual(w.result,want);assert.deepEqual(py[i].result,want);assert.equal((await call('plan',r,a)).status,'READY_TO_TEST');assert.equal((await call('execute',r,a,false)).status,'REFUSED')}
for(let i=0;i<neg.length;i++){const[r,a]=neg[i];assert.equal((await call('execute',r,a)).status,'REFUSED',JSON.stringify(a));assert.equal(py[matrix.length+i].status,'REFUSED')}assert.equal(calls,0)}finally{globalThis.fetch=native}
const result={oracle:'Node createHash OpenSSL',cases:matrix.length,negative:neg.length,network_dispatch:calls,owner_refusals:matrix.length};console.log(JSON.stringify(result));writeFileSync(new URL('../p09w6-reference.json',import.meta.url),JSON.stringify({result,matrix,neg})+'\n');
