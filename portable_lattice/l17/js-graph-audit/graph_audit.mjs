// Pure declared typed lineage graph mathematical audit; never executes or reads a step.
export const MAX_BYTES=4194304;
const encoder=new TextEncoder(),fail=()=>{throw Error('INVALID_INPUT')};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
const sorted=v=>[...v].sort(cp);
function shape(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail()}
function array(v,max){if(!Array.isArray(v)||v.length>max)fail();return v}
function id(s){if(typeof s!=='string'||Array.from(s).length>256||blank.test(s)||/[\ud800-\udfff]/u.test(s))fail();return s}
function refs(v){const r=array(v,256).map(id);if(new Set(r).size!==r.length)fail();return sorted(r)}
const sha=async bytes=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('');
function cycles(adj,rev){
 const n=adj.length,seen=new Uint8Array(n),finish=[];
 for(let root=0;root<n;root++){
  if(seen[root])continue;seen[root]=1;const stack=[[root,0]];
  while(stack.length){const frame=stack.at(-1),u=frame[0];if(frame[1]===adj[u].length){stack.pop();finish.push(u);continue}const v=adj[u][frame[1]++];if(!seen[v]){seen[v]=1;stack.push([v,0])}}
 }
 seen.fill(0);const out=[];
 for(let i=finish.length-1;i>=0;i--){
  const root=finish[i];if(seen[root])continue;seen[root]=1;
  const component=[root],stack=[root];
  while(stack.length){const u=stack.pop();for(const v of rev[u])if(!seen[v]){seen[v]=1;component.push(v);stack.push(v)}}
  if(component.length===1&&!adj[root].includes(root))continue;
  component.sort((a,b)=>a-b);const members=new Set(component),start=component[0],first=adj[start].find(v=>members.has(v));
  const previous=new Map([[first,null]]),queue=[first];let head=0;
  while(!previous.has(start)){const u=queue[head++];if(u===undefined)fail();for(const v of adj[u])if(members.has(v)&&!previous.has(v)){previous.set(v,u);queue.push(v)}}
  const path=[];for(let u=start;u!==null;u=previous.get(u))path.push(u);
  out.push({nodes:component,witness:[start,...path.reverse()]});
 }
 return out.sort((a,b)=>a.nodes[0]-b.nodes[0]);
}
class Heap{
 constructor(){this.a=[]}
 push(v){let i=this.a.length;this.a.push(v);while(i>0){const p=(i-1)>>1;if(this.a[p]<=v)break;this.a[i]=this.a[p];i=p}this.a[i]=v}
 pop(){const a=this.a,min=a[0],last=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let j=i*2+1;if(j+1<a.length&&a[j+1]<a[j])j++;if(a[j]>=last)break;a[i]=a[j];i=j}a[i]=last}return min}
}
function topo(adj,rev){const degree=rev.map(v=>v.length),h=new Heap(),out=[];degree.forEach((v,i)=>{if(!v)h.push(i)});while(h.a.length){const u=h.pop();out.push(u);for(const v of adj[u])if(--degree[v]===0)h.push(v)}if(out.length!==adj.length)fail();return out}
export async function audit(q){
 shape(q,['datasets','steps']);const inventory=new Map(),declarations=new Map();let declared_edges=0;
 for(const d of array(q.datasets,10000)){shape(d,['dataset_id','sha256','kind']);const did=id(d.dataset_id);if(inventory.has(did)||typeof d.sha256!=='string'||d.sha256.length!==64||!(/^[a-f0-9]{64}$/).test(d.sha256)||!['external','generated'].includes(d.kind))fail();inventory.set(did,{dataset_id:did,kind:d.kind,sha256:d.sha256})}
 for(const s of array(q.steps,10000)){shape(s,['step_id','inputs','outputs']);const sid=id(s.step_id);if(declarations.has(sid))fail();const inputs=refs(s.inputs),outputs=refs(s.outputs);declared_edges+=inputs.length+outputs.length;if(declared_edges>50000)fail();declarations.set(sid,{inputs,outputs,step_id:sid})}
 const ds=sorted(inventory.keys()),ss=sorted(declarations.keys()),dn=new Map(ds.map((x,i)=>[x,i])),sn=new Map(ss.map((x,i)=>[x,i+ds.length]));
 // Numeric rank represents exactly Python sorted (type, id) order; typed identity stays distinct.
 const names=[...ds.map(id=>({type:'dataset',id})),...ss.map(id=>({type:'step',id}))],adj=names.map(()=>[]),rev=names.map(()=>[]),producers=new Map(),missing_references=[];
 let known_edges=0;
 for(const sid of ss){
  const s=declarations.get(sid),si=sn.get(sid);
  for(const [role,ids] of [['input',s.inputs],['output',s.outputs]])for(const did of ids){
   if(!dn.has(did)){missing_references.push({step_id:sid,role,dataset_id:did});continue}
   const di=dn.get(did),a=role==='input'?di:si,b=role==='input'?si:di;
   if(role==='output'){if(!producers.has(did))producers.set(did,[]);producers.get(did).push(sid)}
   adj[a].push(b);rev[b].push(a);known_edges++;
  }
 }
 for(const rows of [adj,rev])for(const a of rows)a.sort((a,b)=>a-b);
 const multiple_producers=[],external_producer_violations=[],undeclared_producer_dataset_ids=[];
 for(const did of ds){const step_ids=producers.get(did)||[],kind=inventory.get(did).kind;if(step_ids.length>1)multiple_producers.push({dataset_id:did,step_ids});if(kind==='external'&&step_ids.length)external_producer_violations.push({dataset_id:did,step_ids});if(kind==='generated'&&!step_ids.length)undeclared_producer_dataset_ids.push(did)}
 const cycle_components=cycles(adj,rev).map(c=>({nodes:c.nodes.map(i=>names[i]),witness:c.witness.map(i=>names[i])}));
 const valid=![missing_references,multiple_producers,external_producer_violations,undeclared_producer_dataset_ids,cycle_components].some(x=>x.length),order=valid?topo(adj,rev):null;
 const dataset_claims=ds.map(d=>inventory.get(d)),step_claims=ss.map(s=>declarations.get(s));
 // Key insertion orders match sorted-key compact UTF-8 JSON for this fixed claims schema.
 const claims_sha256=await sha(encoder.encode('pocket-lattice-l17-claims-v1\u0000'+JSON.stringify({datasets:dataset_claims,steps:step_claims})));
 const external_datasets=dataset_claims.filter(d=>d.kind==='external').length;
 return {valid,dataset_claims,step_claims,claims_sha256,missing_references,multiple_producers,external_producer_violations,undeclared_producer_dataset_ids,cycle_components,topological_order:order===null?null:order.map(i=>names[i]),step_order:order===null?null:order.filter(i=>i>=ds.length).map(i=>names[i].id),counts:{datasets:ds.length,steps:ss.length,external_datasets,generated_datasets:ds.length-external_datasets,declared_edges,known_edges,missing_edges:missing_references.length,multiple_producer_datasets:multiple_producers.length,external_producer_datasets:external_producer_violations.length,undeclared_producer_datasets:undeclared_producer_dataset_ids.length,cyclic_components:cycle_components.length,cycle_witness_edges:cycle_components.reduce((s,c)=>s+c.witness.length-1,0)}};
}
export function parseRequest(s){
 if(typeof s!=='string')fail('invalid_json');if(encoder.encode(s).length>MAX_BYTES)fail('input_too_large');
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){if(s[i]!=='"')fail('invalid_json');const a=i++;while(i<s.length){const c=s[i++];if(c==='"'){try{return JSON.parse(s.slice(a,i))}catch{fail('invalid_json')}}if(c==='\\')i++}fail('invalid_json')}
 function value(depth){
  if(depth>512)fail('invalid_json');ws();const c=s[i];
  if(c==='"')return str();
  if(c==='{'){
   i++;ws();const pairs=[];if(s[i]==='}'){i++;return Object.create(null)}
   for(;;){ws();const k=str();ws();if(s[i++]!==':')fail('invalid_json');pairs.push([k,value(depth+1)]);ws();const d=s[i++];if(d==='}')break;if(d!==',')fail('invalid_json')}
   const o=Object.create(null);for(const [k,v] of pairs){if(Object.hasOwn(o,k))fail('duplicate_json_key');o[k]=v}return o;
  }
  if(c==='['){i++;ws();const a=[];if(s[i]===']'){i++;return a}for(;;){a.push(value(depth+1));ws();const d=s[i++];if(d===']')return a;if(d!==',')fail('invalid_json')}}
  for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
  if(/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/.test(s.slice(i))||['NaN','Infinity','-Infinity'].some(k=>s.startsWith(k,i)))fail('unexpected_number');
  fail('invalid_json');
 }
 const out=value(0);ws();if(i!==s.length)fail('invalid_json');return out;
}
