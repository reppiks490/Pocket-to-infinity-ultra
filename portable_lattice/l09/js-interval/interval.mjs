// Pure unweighted half-open interval conservation ledger.
export const MAX_BYTES=1048576;
const MAX_INTERVALS=2000,MIN=-2147483648,MAX=2147483647,encoder=new TextEncoder(),fail=()=>{throw Error('INVALID_INPUT')};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
function shape(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail()}
function endpoint(x){if(!Number.isInteger(x)||x<MIN||x>MAX)fail();return x===0?0:x}
function id(s){if(typeof s!=='string'||s.length>128||blank.test(s)||/[\ud800-\udfff]/u.test(s)||encoder.encode(s).length>128)fail();return s}
export function analyze(q){
 shape(q,['window','intervals']);
 if(!Array.isArray(q.window)||q.window.length!==2)fail();const [lo,hi]=q.window.map(endpoint);
 if(hi<lo||!Array.isArray(q.intervals)||q.intervals.length>MAX_INTERVALS)fail();
 const counts={input:q.intervals.length,fully_inside:0,clipped:0,outside:0,zero_length:0},events=new Map([[lo,{starts:[],ends:[]}],[hi,{starts:[],ends:[]}]]),seen=new Set(),intervals=[];
 let raw=0,inside=0,outside=0;
 const at=x=>{if(!events.has(x))events.set(x,{starts:[],ends:[]});return events.get(x)};
 for(const r of q.intervals){
  shape(r,['id','start','end']);const label=id(r.id);if(seen.has(label))fail();seen.add(label);
  const start=endpoint(r.start),end=endpoint(r.end);if(end<start)fail();
  const a=Math.max(start,lo),b=Math.min(end,hi),input_duration=end-start,inside_duration=Math.max(0,b-a),outside_duration=input_duration-inside_duration;
  const status=input_duration===0?'zero_length':inside_duration===0?'outside':inside_duration===input_duration?'fully_inside':'clipped';
  counts[status]++;if(inside_duration){at(a).starts.push(label);at(b).ends.push(label)}
  raw+=input_duration;inside+=inside_duration;outside+=outside_duration;
  intervals.push({id:label,status,input_duration,inside_duration,outside_duration,inside:inside_duration?[a,b]:null});
 }
 intervals.sort((a,b)=>cp(a.id,b.id));const active=new Set(),positions=[...events.keys()].sort((a,b)=>a-b),segments=[],hist=new Map();let peak_concurrency=0;
 for(let i=0;i<positions.length;i++){
  const start=positions[i],ev=events.get(start);for(const x of ev.ends)active.delete(x);for(const x of ev.starts)active.add(x);
  if(i+1===positions.length)break;
  const end=positions[i+1],count=active.size,duration=end-start;peak_concurrency=Math.max(peak_concurrency,count);
  const active_ids=[...active].sort(cp).slice(0,8);
  segments.push({start,end,count,kind:count===0?'gap':count===1?'covered':'overlap',active_ids,omitted_active_ids:count-active_ids.length});
  hist.set(count,(hist.get(count)||0)+duration);
 }
 let gap=0,union=0,double_covered=0,multiplicity=0,total=0;
 for(const [n,d] of hist){if(n===0)gap+=d;else union+=d;if(n>=2)double_covered+=d;multiplicity+=n*d;total+=d}
 // 2000 * (2^32 - 1) < 2^53; all Number arithmetic here is exact integer arithmetic.
 const conservation={window_partition:gap+union===hi-lo,interval_partition:inside+outside===raw&&counts.fully_inside+counts.clipped+counts.outside+counts.zero_length===counts.input,multiplicity:multiplicity===inside&&active.size===0&&total===hi-lo};
 if(!Object.values(conservation).every(Boolean)||![raw,inside,outside,multiplicity].every(Number.isSafeInteger))fail();
 return {schema:'pocket.lattice.l09.interval_conflict_ledger.v1',window:[lo,hi],scope:'supplied_intervals_only',counts,durations:{window:hi-lo,gap,union,double_covered,multiplicity,excess_multiplicity:multiplicity-union},input_duration_accounting:{raw,inside,outside},peak_concurrency,duration_by_concurrency:[...hist].sort(([a],[b])=>a-b).map(([count,duration])=>({count,duration})),segments,intervals,conservation};
}
export function parseRequest(s){
 if(typeof s!=='string'||new TextEncoder().encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){const a=i++;while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(a,i));if(c==='\\')i++}fail()}
 function value(depth){if(depth>12)fail();ws();const c=s[i];if(c==='"')return str();if(c==='{'||c==='['){i++;ws();const obj=c==='{',o=obj?Object.create(null):[],end=obj?'}':']';if(s[i]===end){i++;return o}while(true){ws();if(obj){if(s[i]!=='"')fail();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1)}else{o.push(value(depth+1));if(o.length>10000)fail()}ws();if(s[i]===end){i++;return o}if(s[i++]!==',')fail()}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
 const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i));if(!m||m[0].length>11)fail();i+=m[0].length;const x=Number(m[0]);if(!Number.isInteger(x)||x<MIN||x>MAX)fail();return x===0?0:x}
 const out=value(0);ws();if(i!==s.length)fail();return out;
}
