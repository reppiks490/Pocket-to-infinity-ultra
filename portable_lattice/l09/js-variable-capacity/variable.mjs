// L09-E: independent variable-capacity ledger; shared strict scalar transport.
export const MAX_BYTES=1048576;
const MIN=-2147483648,MAX=2147483647,MAX_ROWS=2000;
const encoder=new TextEncoder();
const fail=()=>{throw new Error('INVALID_INPUT')};
function exact(o,keys){
  if(o===null||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();
  const own=Reflect.ownKeys(o);
  if(own.length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail();
}
function int(v,min=MIN,max=MAX){if(!Number.isInteger(v)||v<min||v>max)fail();return v===0?0:v}
function id(v){
  if(typeof v!=='string'||encoder.encode(v).length>128||v.length>128)fail();
  for(let i=0;i<v.length;i++){
    const c=v.charCodeAt(i);
    if(c>=0xd800&&c<=0xdbff){
      if(++i===v.length||v.charCodeAt(i)<0xdc00||v.charCodeAt(i)>0xdfff)fail();
    }else if(c>=0xdc00&&c<=0xdfff)fail();
  }
  // Python str.strip differs from JavaScript trim on a few code points.
  // Match Python's exact Unicode whitespace code-point set for blank IDs.
  if(/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u.test(v))fail();
  return v;
}
function pyOrder(a,b){
  const x=Array.from(a,ch=>ch.codePointAt(0)),y=Array.from(b,ch=>ch.codePointAt(0));
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
  return x.length-y.length;
}
const prod=(a,b)=>BigInt(a)*BigInt(b);

// Bounded strict JSON scanner: duplicate decoded property names rejected,
// numbers must be signed 32-bit integer tokens (not decimal/exponent lexemes).
export function parseRequest(s){
  if(typeof s!=='string'||encoder.encode(s).length>MAX_BYTES)fail();
  let i=0;
  const ws=()=>{while(i<s.length&&' \t\r\n'.includes(s[i]))i++};
  function str(){
    if(s[i]!=='"')fail();
    const start=i++;
    while(i<s.length){
      const c=s[i++];
      if(c==='\\'){if(i>=s.length)fail();i++}
      else if(c==='"'){
        try{return JSON.parse(s.slice(start,i))}catch{fail()}
      }
    }
    fail();
  }
  function read(depth){
    if(depth>32)fail();ws();
    const c=s[i];
    if(c==='"')return str();
    if(c==='{'){
      i++;ws();const o=Object.create(null),seen=new Set();
      if(s[i]==='}'){i++;return o}
      while(true){
        ws();const k=str();if(seen.has(k))fail();seen.add(k);
        ws();if(s[i++]!==':')fail();o[k]=read(depth+1);ws();
        if(s[i]==='}'){i++;return o}if(s[i++]!==',')fail();
      }
    }
    if(c==='['){
      i++;ws();const a=[];
      if(s[i]===']'){i++;return a}
      while(true){a.push(read(depth+1));ws();if(s[i]===']'){i++;return a}if(s[i++]!==',')fail()}
    }
    for(const [token,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(token,i)){i+=token.length;return v}
    const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i,i+12));
    if(!m||m[0].length>11)fail();
    i+=m[0].length;
    if(/[.eE0-9]/.test(s[i]??''))fail();
    return int(Number(m[0]));
  }
  const result=read(0);ws();if(i!==s.length)fail();return result;
}

function array(a,max){
 if(!Array.isArray(a)||a.length>max||Reflect.ownKeys(a).length!==a.length+1)fail();
 for(let i=0;i<a.length;i++)if(!Object.hasOwn(Object.getOwnPropertyDescriptor(a,String(i))||{},'value'))fail();
}
const quote=s=>JSON.stringify(s).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
export function canonical(v){
 if(v===null||typeof v==='boolean'||Number.isSafeInteger(v))return String(v);
 if(typeof v==='string')return quote(v);
 if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';
 return '{'+Object.keys(v).sort(pyOrder).map(k=>quote(k)+':'+canonical(v[k])).join(',')+'}';
}
export async function hashBytes(bytes){
 return [...new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',bytes))].map(b=>b.toString(16).padStart(2,'0')).join('');
}
export async function audit(req){
 exact(req,['window','intervals','schedule']);array(req.window,2);if(req.window.length!==2)fail();
 const [lo,hi]=req.window.map(x=>int(x));if(hi<lo)fail();
 array(req.intervals,MAX_ROWS);array(req.schedule,MAX_ROWS);
 const spans=req.schedule.map(r=>{exact(r,['start','end','capacity']);const start=int(r.start),end=int(r.end),capacity=int(r.capacity,0);
  if(!(lo<=start&&start<end&&end<=hi))fail();return {start,end,capacity};}).sort((a,b)=>a.start-b.start||a.end-b.end||a.capacity-b.capacity);
 for(let j=1;j<spans.length;j++)if(spans[j-1].end>spans[j].start)fail();
 const points=new Map(),delta=t=>{if(!points.has(t))points.set(t,[0,0,0]);return points.get(t)};
 delta(lo);delta(hi);for(const s of spans){delta(s.start);delta(s.end);}
 const seen=new Set(),accounting=[],normalized=[];let raw=0n,inside=0n,outside=0n;
 for(const r of req.intervals){
  exact(r,['id','start','end','weight']);const label=id(r.id);if(seen.has(label))fail();seen.add(label);
  const start=int(r.start),end=int(r.end),weight=int(r.weight,0);if(end<start)fail();
  normalized.push({id:label,start,end,weight});
  const a=Math.max(start,lo),b=Math.min(end,hi),duration=end-start,clip=Math.max(0,b-a);
  const status=duration===0?'zero_length':clip===0?'outside':clip===duration?'fully_inside':'clipped';
  const x=prod(weight,duration),y=prod(weight,clip),z=x-y;raw+=x;inside+=y;outside+=z;
  accounting.push({id:label,status,input_duration:duration,inside_duration:clip,outside_duration:duration-clip,inside:clip?[a,b]:null,weight,
   raw_demand_unit_time:String(x),inside_demand_unit_time:String(y),outside_demand_unit_time:String(z)});
  if(clip)for(const [t,sign] of [[a,1],[b,-1]]){const d=delta(t);d[0]+=sign*weight;d[1]+=sign;d[2]+=sign*Number(weight===0);}
 }
 accounting.sort((a,b)=>pyOrder(a.id,b.id));normalized.sort((a,b)=>pyOrder(a.id,b.id));
 const boundaries=[...points.keys()].sort((a,b)=>a-b),segments=[],dur={window:hi-lo,known:0,unknown:0,over:0,at:0,under:0,idle:0,empty:0,zero_weight_only:0};
 const u={known_demand:0n,unknown_demand:0n,capacity:0n,overload:0n,unused:0n};
 let load=0,active=0,zeros=0,peak=0,j=0;
 for(let i=0;i<boundaries.length;i++){
  const start=boundaries[i],d=points.get(start);load+=d[0];active+=d[1];zeros+=d[2];
  if(Math.min(load,active,zeros)<0||zeros>active)throw Error('INVARIANT');
  if(i+1===boundaries.length)break;
  const end=boundaries[i+1],dt=end-start;
  while(j<spans.length&&spans[j].end<=start)j++;
  const c=j<spans.length&&spans[j].start<=start&&start<spans[j].end?spans[j].capacity:null;
  const status=c===null?'unknown':load>c?'over':load===c?'at':'under';
  const demand=prod(load,dt);let cap=null,over=null,unused=null;
  if(c===null)u.unknown_demand+=demand;
  else{dur.known+=dt;cap=prod(c,dt);over=prod(Math.max(0,load-c),dt);unused=prod(Math.max(0,c-load),dt);u.known_demand+=demand;u.capacity+=cap;u.overload+=over;u.unused+=unused;}
  dur[status]+=dt;if(!load)dur.idle+=dt;if(!active)dur.empty+=dt;else if(!load)dur.zero_weight_only+=dt;
  peak=Math.max(peak,load);
  segments.push({start,end,capacity:c,status,load,active_count:active,zero_weight_count:zeros,idle:load===0,
   demand_unit_time:String(demand),capacity_unit_time:cap===null?null:String(cap),overload_unit_time:over===null?null:String(over),unused_capacity_unit_time:unused===null?null:String(unused)});
 }
 u.demand_raw=raw;u.demand_inside=inside;u.demand_outside=outside;
 const conservation={window_partition:dur.known+dur.unknown===hi-lo,known_status_partition:dur.over+dur.at+dur.under===dur.known,
  known_schedule_duration:dur.known===spans.reduce((n,s)=>n+s.end-s.start,0),known_capacity_budget:u.capacity===spans.reduce((n,s)=>n+prod(s.capacity,s.end-s.start),0n),
  known_capacity_balance:u.known_demand+u.unused===u.capacity+u.overload,raw_partition:raw===inside+outside,demand_partition:u.known_demand+u.unknown_demand===inside,
  idle_partition:dur.idle===dur.empty+dur.zero_weight_only,terminal_zero:load===0&&active===0&&zeros===0};
 if(Object.values(conservation).some(x=>!x))throw Error('INVARIANT');
 return {schema:'pocket.lattice.l09.variable_capacity.v1',scope:'supplied_declared_demands_and_capacity_spans_only',window:[lo,hi],peak_load:peak,durations:dur,
  unit_time:Object.fromEntries(Object.entries(u).map(([k,v])=>[k,String(v)])),segments,interval_accounting:accounting,conservation,
  request_canonical_sha256:await hashBytes(encoder.encode(canonical({window:[lo,hi],intervals:normalized,schedule:spans})))};
}
