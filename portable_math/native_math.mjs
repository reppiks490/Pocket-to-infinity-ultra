// Static local numerical tools only. No runtime/host/workflow imports.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const root=new URL('../',import.meta.url);
const pins=JSON.parse(readFileSync(new URL('./source_pins.json',import.meta.url),'utf8'));
const expected=['offline/engine.mjs','offline/forge/calculus.mjs','offline/forge/expression.mjs','offline/forge/office.mjs','offline/forge/packs/calculus.mjs','offline/forge/packs/validation.mjs','offline/forge/schema.mjs','offline/forge/vector.mjs','offline/manifest.json'];
if(Object.keys(pins).sort().join()!==expected.sort().join())throw Error('Wrong source inventory');
for(const p of expected)if(createHash('sha256').update(readFileSync(new URL(p,root))).digest('hex')!==pins[p])throw Error('Source pin mismatch');
const {create,hash}=await import('../offline/engine.mjs');
const {register:calculus}=await import('../offline/forge/packs/calculus.mjs');
const {register:validation}=await import('../offline/forge/packs/validation.mjs');
const groups={calculus,validation};
const allowed=new Set([
 'ultra.calculus.jet','ultra.calculus.direction','ultra.calculus.root','ultra.calculus.stationary','ultra.calculus.system',
 'ultra.calculus.quadrature','ultra.calculus.area','ultra.calculus.centroid','ultra.calculus.solid','ultra.calculus.arc',
 'ultra.calculus.motion','ultra.calculus.work','ultra.calculus.trajectory','ultra.calculus.field','ultra.calculus.descent',
 'ultra.validation.rolling','ultra.validation.point','ultra.validation.paired','ultra.validation.conformal','ultra.validation.interval',
 'ultra.validation.reliability','ultra.validation.purge','ultra.validation.segments','ultra.validation.intermittent','ultra.validation.quantiles'
]);
const components=new Map(),tools=[];
for(const [p,register] of Object.entries(groups)){
 const c=create(add=>register(t=>{const id='ultra.'+t.id;if(!allowed.has(id))throw Error('Unexpected route');add({...t,id});}),p);
 for(const t of await c.call({mode:'list'})){
  if(components.has(t.id)||t.permission!=='local_compute')throw Error('Invalid tool');
  components.set(t.id,c);tools.push({name:t.id,description:t.description,inputSchema:t.input});
 }
}
if(components.size!==allowed.size)throw Error('Missing tool');
const limit=400000,outlimit=4000000;
async function invoke(name,args){
 if(!allowed.has(name)||!args||typeof args!=='object'||Array.isArray(args))throw Error('Unknown or invalid input');
 const receipt=await components.get(name).call({id:name,mode:'execute',args});
 if(receipt.status!=='EXECUTED'||receipt.validated_output!==true||receipt.route!==name||receipt.result_sha256!==await hash(receipt.result))throw Error('Local operation refused');
 // Preserve result and independently validated metadata without runtime timing or transient UUID.
 return {route:name,output:receipt.result,input_sha256:receipt.input_sha256,result_sha256:receipt.result_sha256,validated_output:true,...(receipt.file_sha256?{file_sha256:receipt.file_sha256,bytes:receipt.bytes}:{})};
}
if(process.argv.length===3&&process.argv[2]==='list')console.log(JSON.stringify(tools));
else if(process.argv.length===4&&process.argv[2]==='call'){
 try{
  let chunks=[],n=0;
  for await(const b of process.stdin){n+=b.length;if(n>limit)throw Error('Input limit');chunks.push(b)}
  const args=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(chunks)));
  const value=JSON.stringify(await invoke(process.argv[3],args));
  if(Buffer.byteLength(value)>outlimit)throw Error('Output limit');
  console.log(value);
 }catch{console.error('Invalid or unsupported local numerical operation');process.exitCode=2;}
}else{console.error('Use list or call EXACT_NAME');process.exitCode=2;}
