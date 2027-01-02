// L09-C: independent portable JavaScript mathematical projection.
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

export function capacityAudit(req){
  exact(req,['window','intervals','capacity']);
  const cap=int(req.capacity,0);
  const w=req.window;if(!Array.isArray(w)||w.length!==2)fail();
  const lo=int(w[0]),hi=int(w[1]);if(hi<lo)fail();
  if(!Array.isArray(req.intervals)||req.intervals.length>MAX_ROWS)fail();
  const seen=new Set(),events=new Map(),accounting=[];
  const delta=t=>{if(!events.has(t))events.set(t,[0,0,0]);return events.get(t)};
  delta(lo);delta(hi);
  let raw=0n,inside=0n,outside=0n;
  for(const r of req.intervals){
    exact(r,['id','start','end','weight']);
    const label=id(r.id);if(seen.has(label))fail();seen.add(label);
    const start=int(r.start),end=int(r.end),weight=int(r.weight,0);if(end<start)fail();
    const a=Math.max(start,lo),b=Math.min(end,hi),dur=end-start,clip=Math.max(0,b-a);
    const status=dur===0?'zero_length':clip===0?'outside':clip===dur?'fully_inside':'clipped';
    const rawTime=prod(weight,dur),insideTime=prod(weight,clip),outsideTime=prod(weight,dur-clip);
    raw+=rawTime;inside+=insideTime;outside+=outsideTime;
    accounting.push({id:label,status,input_duration:dur,inside_duration:clip,outside_duration:dur-clip,
      inside:clip?[a,b]:null,weight,raw_demand_unit_time:String(rawTime),inside_demand_unit_time:String(insideTime),outside_demand_unit_time:String(outsideTime)});
    if(clip)for(const [t,sign] of [[a,1],[b,-1]]){
      const d=delta(t);d[0]+=sign*weight;d[1]+=sign;d[2]+=sign*Number(weight===0);
    }
  }
  accounting.sort((a,b)=>pyOrder(a.id,b.id));
  const points=[...events.keys()].sort((a,b)=>a-b),segments=[];
  const durations={window:hi-lo,over:0,at:0,under:0,idle:0,empty:0,zero_weight_only:0};
  let load=0,active=0,zeros=0,peak=0,swept=0n,overload=0n,unused=0n;
  for(let i=0;i<points.length;i++){
    const start=points[i];let [a,b,c]=events.get(start);load+=a;active+=b;zeros+=c;
    if(Math.min(load,active,zeros)<0||zeros>active)throw new Error('INVARIANT');
    if(i+1===points.length)break;
    const end=points[i+1],dt=end-start,status=load>cap?'over':load===cap?'at':'under';
    const deficit=Math.max(0,load-cap),spare=Math.max(0,cap-load);
    durations[status]+=dt;if(load===0)durations.idle+=dt;
    if(active===0)durations.empty+=dt;else if(load===0)durations.zero_weight_only+=dt;
    const demandTime=prod(load,dt),overTime=prod(deficit,dt),unusedTime=prod(spare,dt);
    swept+=demandTime;overload+=overTime;unused+=unusedTime;peak=Math.max(peak,load);
    segments.push({start,end,load,active_count:active,zero_weight_count:zeros,status,idle:load===0,
      overload_units:deficit,unused_capacity_units:spare,demand_unit_time:String(demandTime),
      overload_unit_time:String(overTime),unused_capacity_unit_time:String(unusedTime)});
  }
  const budget=prod(cap,hi-lo);
  const conservation={window_partition:durations.over+durations.at+durations.under===hi-lo,
    idle_partition:durations.empty+durations.zero_weight_only===durations.idle,
    raw_partition:raw===inside+outside,weighted_sweep:swept===inside&&load===0&&active===0&&zeros===0,
    capacity_balance:inside+unused===budget+overload};
  if(Object.values(conservation).some(v=>!v))throw new Error('INVARIANT');
  return {capacity:cap,window:[lo,hi],peak_load:peak,durations,
    unit_time:{demand_raw:String(raw),demand_inside:String(inside),demand_outside:String(outside),
      capacity:String(budget),overload:String(overload),unused_capacity:String(unused)},
    segments,interval_accounting:accounting,conservation};
}
