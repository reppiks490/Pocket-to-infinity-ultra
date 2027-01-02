/** Pure ES module reference-compatible L11-B stability; Web Crypto only. */
export const MAX_INPUT_BYTES=4*1024*1024;
const MAX_ROWS=10000, MAX_ID=256, MAX_PARTITIONS=32, MAX_WEIGHT=1000000;
const encoder=new TextEncoder();
const PIN='3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59';
const PARENT_ZIP_SHA256='96596a1cd28550393b39484bbd87ab5000ec941b5735e339c2e4f14ad543952f';
const LIMIT=1n<<256n;
const fail=()=>{throw new TypeError('Invalid bounded stability input');};
const invariant=()=>{throw new Error('Stability invariant failed');};

export function compareCodePoints(a,b){
 const ai=a[Symbol.iterator](),bi=b[Symbol.iterator]();
 for(;;){
  const x=ai.next(),y=bi.next();
  if(x.done||y.done)return x.done===y.done?0:x.done?-1:1;
  const d=x.value.codePointAt(0)-y.value.codePointAt(0);
  if(d)return d;
 }
}
const sorted=xs=>[...xs].sort(compareCodePoints);
const plain=o=>o!==null&&typeof o==='object'&&!Array.isArray(o)&&[Object.prototype,null].includes(Object.getPrototypeOf(o));
function shape(o,keys){
 if(!plain(o))fail();
 const own=Reflect.ownKeys(o);
 if(own.length!==keys.length||!keys.every(k=>Object.hasOwn(o,k)))fail();
 for(const k of keys){const d=Object.getOwnPropertyDescriptor(o,k);if(!d||!('value' in d)||!d.enumerable)fail();}
}
function arr(a,max,min=0){
 if(!Array.isArray(a)||a.length<min||a.length>max)fail();
 for(let i=0;i<a.length;i++){const d=Object.getOwnPropertyDescriptor(a,String(i));if(!d||!('value' in d))fail();}
 if(Reflect.ownKeys(a).length!==a.length+1)fail();
}
const pythonWhitespace=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
function text(s){
 if(typeof s!=='string'||s.length>MAX_ID*2||pythonWhitespace.test(s))fail();
 let count=0;
 for(const ch of s){const cp=ch.codePointAt(0);if(cp>=0xd800&&cp<=0xdfff||++count>MAX_ID)fail();}
 return s;
}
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

/** Strict JSON byte transport. Keep exact integer lexical policy before JS numbers. */
export function decode(raw){
 if(!(raw instanceof Uint8Array)||raw.byteLength>MAX_INPUT_BYTES)fail();
 const source=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
 let i=0,tokens=0;
 const ws=()=>{while(i<source.length&&' \t\r\n'.includes(source[i]))i++;};
 function string(){
  if(source[i++]!=='"')fail();
  const start=i-1;
  for(;i<source.length;i++){
   const c=source[i];
   if(c==='"'){i++;return JSON.parse(source.slice(start,i));}
   if(c==='\\'){i++;if(i>=source.length)fail();continue;}
   if(c.charCodeAt(0)<32)fail();
  }
  fail();
 }
 function value(depth){
  if(depth>16||++tokens>250000)fail();
  ws();const c=source[i];
  if(c==='"')return string();
  if(c==='{'){
   i++;ws();const o=Object.create(null);
   if(source[i]==='}'){i++;return o;}
   for(;;){
    ws();if(source[i]!=='"')fail();const k=string();if(Object.hasOwn(o,k))fail();
    ws();if(source[i++]!==':')fail();o[k]=value(depth+1);ws();
    const d=source[i++];if(d==='}')return o;if(d!==',')fail();
   }
  }
  if(c==='['){
   i++;ws();const a=[];
   if(source[i]===']'){i++;return a;}
   for(;;){a.push(value(depth+1));ws();const d=source[i++];if(d===']')return a;if(d!==',')fail();}
  }
  for(const [word,v] of [['true',true],['false',false],['null',null]]){
   if(source.startsWith(word,i)){i+=word.length;return v;}
  }
  if(c==='-'||c>='0'&&c<='9'){
   const start=i;
   if(source[i]==='-')i++;
   if(source[i]==='0'){i++;if(source[i]>='0'&&source[i]<='9')fail();}
   else{
    if(!(source[i]>='1'&&source[i]<='9'))fail();
    while(source[i]>='0'&&source[i]<='9'){i++;if(i-start>8)fail();}
   }
   if(i-start>8||'.eE'.includes(source[i]??' '))fail();
   return Number(source.slice(start,i));
  }
  fail();
 }
 const out=value(0);ws();if(i!==source.length)fail();return out;
}
async function hashBytes(bytes){
 const raw=await globalThis.crypto.subtle.digest('SHA-256',bytes);
 return [...new Uint8Array(raw)].map(x=>x.toString(16).padStart(2,'0')).join('');
}
const plainHash=v=>hashBytes(encoder.encode(canonical(v,true)));
const domainHash=(domain,v)=>hashBytes(encoder.encode('pocket-lattice-l11-'+domain+'-v1\0'+canonical(v,false)));

function validate(request){
 shape(request,['before','after','salt','partitions']);text(request.salt);
 arr(request.partitions,MAX_PARTITIONS,1);
 const weights=new Map();
 for(const p of request.partitions){
  shape(p,['partition','weight']);text(p.partition);
  if(weights.has(p.partition)||!Number.isInteger(p.weight)||p.weight<1||p.weight>MAX_WEIGHT)fail();
  weights.set(p.partition,p.weight);
 }
 let budget=MAX_INPUT_BYTES;
 function rows(side){
  arr(side,MAX_ROWS);const out=new Map();
  for(const r of side){
   shape(r,['record_id','group_id']);text(r.record_id);text(r.group_id);
   if(out.has(r.record_id))fail();
   const copy={record_id:r.record_id,group_id:r.group_id};out.set(copy.record_id,copy);
   budget-=canonical(copy,true).length+1;if(budget<0)fail();
  }
  return out;
 }
 const b=rows(request.before),a=rows(request.after);
 // All values now validated/bounded and ASCII canonical byte length equals character length.
 if(canonical(request,true).length>MAX_INPUT_BYTES)fail();
 return {b,a,weights};
}
async function manifest(rows,salt,weights){
 const labels=sorted(weights.keys());
 const config=labels.map(partition=>({partition,weight:weights.get(partition)}));
 const total=config.reduce((a,p)=>a+p.weight,0);
 const members=new Map();for(const r of rows.values())members.set(r.group_id,(members.get(r.group_id)??0)+1);
 const chosen=new Map();
 const stats=new Map(config.map(p=>[p.partition,{...p,record_count:0,group_count:0}]));
 const groups=[];
 for(const group_id of sorted(members.keys())){
  const group_sha256=await domainHash('group',[salt,group_id]);
  const bucket=(BigInt('0x'+group_sha256)*BigInt(total))/LIMIT;
  let boundary=0n,partition;
  for(const p of config){boundary+=BigInt(p.weight);if(bucket<boundary){partition=p.partition;break;}}
  if(partition===undefined)invariant();
  chosen.set(group_id,partition);const n=members.get(group_id);
  const counter=stats.get(partition);counter.record_count+=n;counter.group_count++;
  groups.push({group_id,partition,record_count:n,group_sha256});
 }
 const base=sorted(rows.keys()).map(k=>rows.get(k));
 const assignments=base.map(r=>({...r,partition:chosen.get(r.group_id)}));
 return {algorithm:'sha256-weighted-group-v1',salt,total_weight:total,
   record_set_sha256:await domainHash('records',base),config_sha256:await domainHash('config',{salt,partitions:config}),
   assignment_sha256:await domainHash('assignments',assignments),assignments,groups,
   partitions:labels.map(k=>stats.get(k)),counts:{records:base.length,groups:groups.length}};
}
async function side(m){
 const partition_witnesses=[];
 for(const part of m.partitions){
  const ids=sorted(m.assignments.filter(r=>r.partition===part.partition).map(r=>r.record_id));
  const gs=sorted(m.groups.filter(r=>r.partition===part.partition).map(r=>r.group_id));
  if(ids.length!==part.record_count||gs.length!==part.group_count)invariant();
  partition_witnesses.push({...part,record_ids_sha256:await plainHash(ids),group_ids_sha256:await plainHash(gs)});
 }
 if(partition_witnesses.reduce((n,p)=>n+p.record_count,0)!==m.counts.records||partition_witnesses.reduce((n,p)=>n+p.group_count,0)!==m.counts.groups)invariant();
 return {manifest:m,manifest_sha256:await plainHash(m),partition_witnesses};
}
const rem=(a,b)=>sorted([...a.keys()].filter(k=>!b.has(k)));
const shared=(a,b)=>sorted([...a.keys()].filter(k=>b.has(k)));
export async function audit(request){
 const {b,a,weights}=validate(request),salt=request.salt;
 const bm=await manifest(b,salt,weights),am=await manifest(a,salt,weights);
 if(bm.config_sha256!==am.config_sha256)invariant();
 const bg=new Map(bm.groups.map(r=>[r.group_id,r])),ag=new Map(am.groups.map(r=>[r.group_id,r]));
 const br=new Map(bm.assignments.map(r=>[r.record_id,r])),ar=new Map(am.assignments.map(r=>[r.record_id,r]));
 const groupsShared=[],changedAssignment=[];
 for(const g of shared(bg,ag)){
  const old=bg.get(g),n=ag.get(g);
  const stable_assignment=old.partition===n.partition&&old.group_sha256===n.group_sha256;
  groupsShared.push({group_id:g,before_records:old.record_count,after_records:n.record_count,before_partition:old.partition,after_partition:n.partition,stable_assignment});
  if(!stable_assignment)changedAssignment.push(g);
 }
 const records={added:rem(ar,br),removed:rem(br,ar),stable_membership:[],moved_group_same_partition:[],moved_group_changed_partition:[],same_group_partition_changed:[]};
 for(const rid of shared(br,ar)){
  const old=br.get(rid),n=ar.get(rid),gs=old.group_id===n.group_id,ps=old.partition===n.partition;
  const witness={record_id:rid,before_group:old.group_id,after_group:n.group_id,before_partition:old.partition,after_partition:n.partition};
  if(gs&&ps)records.stable_membership.push(rid);
  else if(gs)records.same_group_partition_changed.push(witness);
  else if(ps)records.moved_group_same_partition.push(witness);
  else records.moved_group_changed_partition.push(witness);
 }
 const sharedCount=records.stable_membership.length+records.moved_group_same_partition.length+records.moved_group_changed_partition.length+records.same_group_partition_changed.length;
 if(br.size!==records.removed.length+sharedCount||ar.size!==records.added.length+sharedCount)invariant();
 records.counts={before:br.size,after:ar.size,shared:sharedCount,...Object.fromEntries(Object.entries(records).map(([k,v])=>[k,v.length]))};
 const groups={added:rem(ag,bg),removed:rem(bg,ag),shared:groupsShared,changed_assignment:changedAssignment};
 if(bg.size!==groups.removed.length+groups.shared.length||ag.size!==groups.added.length+groups.shared.length)invariant();
 groups.counts={before:bg.size,after:ag.size,shared:groups.shared.length,added:groups.added.length,removed:groups.removed.length,changed_assignment:changedAssignment.length};
 return {schema:'pocket-lattice-l11-stability-v1',reviewed_parent_sha256:PIN,parent_zip_sha256:PARENT_ZIP_SHA256,
    config_sha256:bm.config_sha256,before:await side(bm),after:await side(am),records,groups,
    shared_group_assignment_stable:changedAssignment.length===0&&records.same_group_partition_changed.length===0};
}
