/** Pure ES module: declared metadata integrity and read-only reachability only. */
export const MAX_INPUT_BYTES=2*1024*1024, MAX_OUTPUT_BYTES=8*1024*1024;
const MAX_NODES=512, MAX_REFS=256, MAX_EDGES=4096, MAX_CHANGES=32, MAX_WITNESS_NODES=50000;
const enc=new TextEncoder();
export class InvalidGraph extends Error {}
const fail=()=>{throw new TypeError('Invalid bounded lineage input');};
const graphFail=()=>{throw new InvalidGraph('Declared graph failed integrity validation');};
const invariant=()=>{throw new Error('Typed path invariant failed');};

function cmp(a,b){
 const ai=a[Symbol.iterator](),bi=b[Symbol.iterator]();
 for(;;){
  const x=ai.next(),y=bi.next();
  if(x.done||y.done)return x.done===y.done?0:x.done?-1:1;
  const d=x.value.codePointAt(0)-y.value.codePointAt(0);if(d)return d;
 }
}
const sorted=xs=>[...xs].sort(cmp);
const plain=o=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&[Object.prototype,null].includes(Object.getPrototypeOf(o));
function shape(o,keys){
 if(!plain(o)||Reflect.ownKeys(o).length!==keys.length||!keys.every(k=>Object.hasOwn(o,k)))fail();
 for(const k of keys){const d=Object.getOwnPropertyDescriptor(o,k);if(!d||!('value' in d)||!d.enumerable)fail();}
}
function arr(a,max,min=0){
 if(!Array.isArray(a)||a.length<min||a.length>max||Reflect.ownKeys(a).length!==a.length+1)fail();
 for(let i=0;i<a.length;i++){const d=Object.getOwnPropertyDescriptor(a,String(i));if(!d||!('value' in d))fail();}
}
const pyWhitespace=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
function id(s){
 if(typeof s!=='string'||s.length>512||pyWhitespace.test(s))fail();
 let count=0;
 for(const ch of s){const cp=ch.codePointAt(0);if(cp>=0xd800&&cp<=0xdfff||++count>256)fail();}
 return s;
}
function digest(s){if(typeof s!=='string'||s.length!==64||!(/^[0-9a-f]{64}$/).test(s))fail();return s;}
function quote(s,ascii){
 const q=JSON.stringify(s);
 return ascii?q.replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0')):q;
}
export function canonical(v,ascii=false){
 if(v===null||typeof v==='boolean')return String(v);
 if(typeof v==='string')return quote(v,ascii);
 if(typeof v==='number'){if(!Number.isSafeInteger(v))fail();return String(v);}
 if(Array.isArray(v))return '['+v.map(x=>canonical(x,ascii)).join(',')+']';
 if(plain(v))return '{'+sorted(Object.keys(v)).map(k=>quote(k,ascii)+':'+canonical(v[k],ascii)).join(',')+'}';
 return fail();
}
/** Strict bounded JSON transport: duplicate decoded keys and all numbers refused. */
export function decode(raw){
 if(!(raw instanceof Uint8Array)||raw.byteLength>MAX_INPUT_BYTES)fail();
 const source=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
 let i=0,tokens=0;
 const ws=()=>{while(i<source.length&&' \t\r\n'.includes(source[i]))i++;};
 function string(){
  if(source[i++]!=='"')fail();const start=i-1;
  for(;i<source.length;i++){
   const c=source[i];
   if(c==='"'){i++;return JSON.parse(source.slice(start,i));}
   if(c==='\\'){i++;if(i>=source.length)fail();continue;}
   if(c.charCodeAt(0)<32)fail();
  }
  fail();
 }
 function value(depth){
  if(depth>16||++tokens>100000)fail();ws();const c=source[i];
  if(c==='"')return string();
  if(c==='{'){
   i++;ws();const o=Object.create(null);
   if(source[i]==='}'){i++;return o;}
   for(;;){ws();if(source[i]!=='"')fail();const k=string();if(Object.hasOwn(o,k))fail();ws();if(source[i++]!==':')fail();
    o[k]=value(depth+1);ws();const d=source[i++];if(d==='}')return o;if(d!==',')fail();}
  }
  if(c==='['){
   i++;ws();const a=[];
   if(source[i]===']'){i++;return a;}
   for(;;){a.push(value(depth+1));ws();const d=source[i++];if(d===']')return a;if(d!==',')fail();}
  }
  for(const [word,v] of [['true',true],['false',false],['null',null]])if(source.startsWith(word,i)){i+=word.length;return v;}
  fail();
 }
 const out=value(0);ws();if(i!==source.length)fail();return out;
}
async function hashClaims(datasets,steps){
 const bytes=enc.encode('pocket-lattice-l17-claims-v1\0'+canonical({datasets,steps},false));
 const h=await globalThis.crypto.subtle.digest('SHA-256',bytes);
 return [...new Uint8Array(h)].map(x=>x.toString(16).padStart(2,'0')).join('');
}
// Prefix with type and fixed separator: ID itself may contain NUL, no collision.
const dn=x=>'dataset\0'+x,sn=x=>'step\0'+x;
const node=k=>{const i=k.indexOf('\0');return {type:k.slice(0,i),id:k.slice(i+1)};};
function refs(values){
 arr(values,MAX_REFS);const out=values.map(id);
 if(new Set(out).size!==out.length)fail();
 return sorted(out);
}
function validate(request){
 shape(request,['datasets','steps','changes']);arr(request.datasets,MAX_NODES);arr(request.steps,MAX_NODES);
 const inventory=new Map(),declarations=new Map();
 for(const d of request.datasets){
  shape(d,['dataset_id','sha256','kind']);id(d.dataset_id);digest(d.sha256);
  if(inventory.has(d.dataset_id)||!['external','generated'].includes(d.kind))fail();
  inventory.set(d.dataset_id,{dataset_id:d.dataset_id,sha256:d.sha256,kind:d.kind});
 }
 let edges=0;
 for(const s of request.steps){
  shape(s,['step_id','inputs','outputs']);id(s.step_id);if(declarations.has(s.step_id))fail();
  const inputs=refs(s.inputs),outputs=refs(s.outputs);edges+=inputs.length+outputs.length;if(edges>MAX_EDGES)fail();
  declarations.set(s.step_id,{step_id:s.step_id,inputs,outputs});
 }
 const datasets=sorted(inventory.keys()).map(k=>inventory.get(k));
 const steps=sorted(declarations.keys()).map(k=>declarations.get(k));
 const keys=[...datasets.map(d=>dn(d.dataset_id)),...steps.map(s=>sn(s.step_id))];
 const adj=new Map(keys.map(k=>[k,[]])),weak=new Map(keys.map(k=>[k,[]])),indegree=new Map(keys.map(k=>[k,0]));
 const producers=new Map(datasets.map(d=>[d.dataset_id,0]));
 function edge(a,b){
  adj.get(a).push(b);weak.get(a).push(b);weak.get(b).push(a);indegree.set(b,indegree.get(b)+1);
 }
 for(const step of steps){
  const k=sn(step.step_id);
  for(const input of step.inputs){if(!inventory.has(input))graphFail();edge(dn(input),k);}
  for(const output of step.outputs){if(!inventory.has(output))graphFail();edge(k,dn(output));producers.set(output,producers.get(output)+1);}
 }
 for(const d of datasets){
  const n=producers.get(d.dataset_id);if(n!==(d.kind==='external'?0:1))graphFail();
 }
 // Kahn's degree elimination validates acyclicity, not a returned execution order.
 const ready=keys.filter(k=>indegree.get(k)===0);let visited=0;
 for(let i=0;i<ready.length;i++){
  const a=ready[i];visited++;
  for(const b of adj.get(a)){const n=indegree.get(b)-1;indegree.set(b,n);if(n===0)ready.push(b);}
 }
 if(visited!==keys.length)graphFail();
 // All graph integrity validations complete. Changes must be exact and unique.
 arr(request.changes,MAX_CHANGES,1);
 const desired=new Map();
 for(const c of request.changes){
  shape(c,['dataset_id','before_sha256','after_sha256']);id(c.dataset_id);digest(c.before_sha256);digest(c.after_sha256);
  if(!inventory.has(c.dataset_id)||desired.has(c.dataset_id)||inventory.get(c.dataset_id).sha256!==c.before_sha256||c.before_sha256===c.after_sha256)fail();
  desired.set(c.dataset_id,{before_sha256:c.before_sha256,after_sha256:c.after_sha256});
 }
 for(const values of adj.values())values.sort(cmp);
 for(const values of weak.values())values.sort(cmp);
 const external=datasets.filter(d=>d.kind==='external').length;
 const graph_counts={datasets:datasets.length,steps:steps.length,external_datasets:external,generated_datasets:datasets.length-external,
   declared_edges:edges,known_edges:edges,missing_edges:0,multiple_producer_datasets:0,external_producer_datasets:0,
   undeclared_producer_datasets:0,cyclic_components:0,cycle_witness_edges:0};
 return {inventory,datasets,steps,adj,weak,desired,graph_counts};
}
function bfs(adj,start){
 const previous=new Map([[start,null]]),queue=[start];
 for(let i=0;i<queue.length;i++){
  const u=queue[i];for(const v of adj.get(u))if(!previous.has(v)){previous.set(v,u);queue.push(v);}
 }
 return previous;
}
function path(previous,target){
 const nodes=[];for(let k=target;k!==null;k=previous.get(k))nodes.push(node(k));return nodes.reverse();
}
export async function impact(request){
 const {inventory,datasets,steps,adj,weak,desired,graph_counts}=validate(request);
 const graph_claims_sha256=await hashClaims(datasets,steps);
 const seed_dataset_ids=sorted(desired.keys()), per_change=[],ancestors=new Map(),related=new Set();
 let witness_nodes_total=0,witnessBytes=0;
 for(const seed of seed_dataset_ids){
  const start=dn(seed),previous=bfs(adj,start),downstream=[];
  for(const k of bfs(weak,start).keys())related.add(k);
  for(const k of sorted(previous.keys())){
   const t=node(k);if(t.type!=='dataset'||t.id===seed)continue;
   const witness_nodes=path(previous,k);witness_nodes_total+=witness_nodes.length;
   if(witness_nodes_total>MAX_WITNESS_NODES)fail();
   if(witness_nodes.length%2!==1||witness_nodes.some((v,i)=>i>0&&v.type===witness_nodes[i-1].type))invariant();
   const edge_roles=witness_nodes.slice(0,-1).map(v=>v.type==='dataset'?'input':'output');
   const w={dataset_id:t.id,distance_edges:witness_nodes.length-1,witness_nodes,edge_roles};
   witnessBytes+=canonical(w,true).length+1;if(witnessBytes>MAX_OUTPUT_BYTES)fail();
   downstream.push(w);if(!ancestors.has(t.id))ancestors.set(t.id,new Set());ancestors.get(t.id).add(seed);
  }
  per_change.push({seed_dataset_id:seed,...desired.get(seed),downstream});
 }
 const affected_dataset_ids=sorted(ancestors.keys()), affected_nonseed_dataset_ids=affected_dataset_ids.filter(k=>!desired.has(k));
 const not_reached_nonseed_dataset_ids=sorted([...inventory.keys()].filter(k=>!ancestors.has(k)&&!desired.has(k)));
 const disconnected_dataset_ids=sorted([...inventory.keys()].filter(k=>!related.has(dn(k))));
 const disconnected=new Set(disconnected_dataset_ids);
 const weakly_related_not_reached_dataset_ids=not_reached_nonseed_dataset_ids.filter(k=>!disconnected.has(k));
 const combined_affected=affected_dataset_ids.map(dataset_id=>({dataset_id,changed_ancestor_dataset_ids:sorted(ancestors.get(dataset_id)),multiple_changed_ancestors:ancestors.get(dataset_id).size>1}));
 const result={schema:'pocket.lattice.l17-b.declared_lineage_impact.v1',scope:'supplied_valid_declared_metadata_only',graph_claims_sha256,graph_counts,
   graph_integrity_valid:true,actual_invalidation_verified:false,execution_performed:false,actual_file_or_dataset_changed:false,source_completeness_verified:false,
   seed_dataset_ids,per_change,affected_dataset_ids,affected_nonseed_dataset_ids,combined_affected,not_reached_nonseed_dataset_ids,disconnected_dataset_ids,
   weakly_related_not_reached_dataset_ids,witness_nodes_total};
 if(canonical(result,true).length>MAX_OUTPUT_BYTES)fail();
 return result;
}
