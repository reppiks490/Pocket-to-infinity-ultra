/** Independent ECMAScript UTC-grid mathematical projection. No Node imports. */
export const MAX_BYTES = 1048576;
const MAX_SOURCES=16, MAX_OBS=20000, MAX_EXPECTED=10000, MAX_STEP=366*86400;
function fail(){throw new Error("invalid_grid_request");}
function keys(o,names){
  if(o===null||typeof o!=="object"||Array.isArray(o)||
     ![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();
  const k=Object.keys(o);
  if(k.length!==names.length||names.some(x=>!Object.hasOwn(o,x)))fail();
}
function cmp(a,b){
  const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
  return x.length-y.length;
}
function label(v){
  if(typeof v!=="string"||!v.length||v.length>128||/^[\s\u001c-\u001f\u0085]*$/u.test(v.replace(/\uFEFF/g,"X")))fail();
  for(const c of v){const x=c.codePointAt(0);if(x>=0xd800&&x<=0xdfff)fail();}
  if(new TextEncoder().encode(v).length>128)fail();
  return v;
}
function timestamp(v){
  if(typeof v!=="string"||v.length!==20)fail();
  const m=/^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z$/.exec(v);
  if(!m)fail();
  const [y,mo,d,h,mi,s]=m.slice(1).map(Number);
  if(y<1||mo<1||mo>12||d<1||d>31||h>23||mi>59||s>59)fail();
  const x=new Date(0);x.setUTCFullYear(y,mo-1,d);x.setUTCHours(h,mi,s,0);
  if(x.getUTCFullYear()!==y||x.getUTCMonth()!==mo-1||x.getUTCDate()!==d||
     x.getUTCHours()!==h||x.getUTCMinutes()!==mi||x.getUTCSeconds()!==s)fail();
  return x.getTime()/1000;
}
function format(t){return new Date(t*1000).toISOString().replace(".000Z","Z");}
function increment(m,k){m.set(k,(m.get(k)||0)+1);}
function sum(m){return [...m.values()].reduce((a,b)=>a+b,0);}
function single(start,end,step,obs){
  const a=timestamp(start),b=timestamp(end);
  if(b<a||!Number.isInteger(step)||step<1||step>MAX_STEP||!Array.isArray(obs)||obs.length>MAX_OBS)fail();
  const duration=b-a,expected=Math.ceil(duration/step);
  if(expected>MAX_EXPECTED)fail();
  const grid=new Map(),off=new Map(),outside=new Map();
  for(const raw of obs){
    const t=timestamp(raw);
    if(t<a||t>=b){increment(outside,raw);continue;}
    const delta=t-a;
    if(delta%step!==0){increment(off,raw);continue;}
    increment(grid,delta/step);
  }
  const boundary=i=>format(a+Math.min(duration,i*step));
  const sorted=[...grid.keys()].sort((x,y)=>x-y),gaps=[];let next=0;
  for(const bucket of sorted){
    if(bucket>next)gaps.push({start:boundary(next),end:boundary(bucket),buckets:bucket-next});
    next=bucket+1;
  }
  if(next<expected)gaps.push({start:boundary(next),end:boundary(expected),buckets:expected-next});
  return {schema:"pocket.lattice.l03.utc_grid_coverage.v1",observation_only:true,start,end,step_seconds:step,
    expected_buckets:expected,observed_buckets:grid.size,missing_buckets:expected-grid.size,
    observed_fraction:expected?{numerator:grid.size,denominator:expected}:null,total_observations:obs.length,
    duplicate_on_grid_observations:sum(grid)-grid.size,off_grid_observations:sum(off),out_of_window_observations:sum(outside),
    observed_points:sorted.map(i=>({timestamp:boundary(i),count:grid.get(i)})),
    off_grid_points:[...off.keys()].sort(cmp).map(timestamp=>({timestamp,count:off.get(timestamp)})),
    out_of_window_points:[...outside.keys()].sort(cmp).map(timestamp=>({timestamp,count:outside.get(timestamp),side:timestamp<start?"before_start":"at_or_after_end"})),
    gap_ranges:gaps};
}
export function audit(spec){
  keys(spec,["start","end","step_seconds","sources"]);
  const {start,end,step_seconds:step,sources}=spec;
  if(!Array.isArray(sources)||sources.length<1||sources.length>MAX_SOURCES)fail();
  const byId=new Map();let total=0;
  for(const x of sources){
    keys(x,["source_id","observations"]);const sid=label(x.source_id);
    if(byId.has(sid)||!Array.isArray(x.observations))fail();
    total+=x.observations.length;if(total>MAX_OBS)fail();
    byId.set(sid,x.observations);
  }
  const ids=[...byId.keys()].sort(cmp),sets=new Map(),members=new Map(),receipts=[];
  for(const sid of ids){
    const receipt=single(start,end,step,byId.get(sid));
    receipts.push({source_id:sid,receipt});
    const points=new Set(receipt.observed_points.map(p=>p.timestamp));sets.set(sid,points);
    for(const t of points){if(!members.has(t))members.set(t,[]);members.get(t).push(sid);}
  }
  const timestamps=[...members.keys()].sort(cmp);
  const combined=single(start,end,step,timestamps),expected=combined.expected_buckets,union=members.size;
  const hist=Array(ids.length+1).fill(0),exclusive=new Map();
  hist[0]=expected-union;
  for(const s of members.values()){
    hist[s.length]++;if(s.length===1)increment(exclusive,s[0]);
  }
  const pairwise=[];
  for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++){
    const a=ids[i],b=ids[j];let n=0;for(const t of sets.get(a))if(sets.get(b).has(t))n++;
    pairwise.push({left:a,right:b,intersection:n});
  }
  const fraction=n=>expected?{numerator:n,denominator:expected}:null;
  return {schema:"pocket-lattice-l03-js-math-v1",observation_only:true,grid:{start,end,step_seconds:step},source_count:ids.length,
    counts:{expected,union,common:hist[ids.length],uncovered:expected-union},
    union_fraction:fraction(union),common_fraction:fraction(hist[ids.length]),sources:receipts,
    source_exclusive:ids.map(source_id=>({source_id,count:exclusive.get(source_id)||0})),pairwise,
    all_source_gaps:combined.gap_ranges,multiplicity_histogram:hist.map((buckets,sources)=>({sources,buckets})),
    observed_membership:timestamps.map(timestamp=>({timestamp,source_ids:members.get(timestamp),multiplicity:members.get(timestamp).length}))};
}

