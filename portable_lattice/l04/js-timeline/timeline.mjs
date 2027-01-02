// L04-C independent pure JS known-time identity timeline.
export const MAX_INPUT_BYTES=1048576;
const MAX_OUTPUT=8*1024*1024;
const MAX_REVISIONS=512,MAX_EVENT_GROUPS=128,MAX_ENTRIES=8192;
const encoder=new TextEncoder();
const fail=()=>{throw new Error('INVALID_INPUT')};
const stamp=/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/;
const whitespace=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
function object(o){
 if(o===null||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();
 const keys=Reflect.ownKeys(o);
 if(keys.some(k=>typeof k!=='string'||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail();
 return keys;
}
function exact(o,keys){const own=object(o);if(own.length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)))fail()}
function string(v,bound,nonblank=false){
 if(typeof v!=='string'||Array.from(v).length>bound||v.length>bound*2||(nonblank&&whitespace.test(v)))fail();
 for(let i=0;i<v.length;i++){
  const c=v.charCodeAt(i);
  if(c>=0xd800&&c<=0xdbff){if(++i===v.length||v.charCodeAt(i)<0xdc00||v.charCodeAt(i)>0xdfff)fail()}
  else if(c>=0xdc00&&c<=0xdfff)fail();
 }
}
const leap=y=>y%4===0&&(y%100!==0||y%400===0);
const daysBefore=y=>365*(y-1)+Math.floor((y-1)/4)-Math.floor((y-1)/100)+Math.floor((y-1)/400);
const months=y=>[31,leap(y)?29:28,31,30,31,30,31,31,30,31,30,31];
export function toSeconds(v){
 if(typeof v!=='string'||v.length!==20||!stamp.test(v))fail();
 const y=+v.slice(0,4),m=+v.slice(5,7),d=+v.slice(8,10),h=+v.slice(11,13),mi=+v.slice(14,16),s=+v.slice(17,19);
 if(y<1||m<1||m>12||d<1||d>months(y)[m-1]||h>23||mi>59||s>59)fail();
 const day=daysBefore(y)+months(y).slice(0,m-1).reduce((a,b)=>a+b,0)+d-1;
 return day*86400+h*3600+mi*60+s;
}
export function formatSeconds(v){
 if(!Number.isSafeInteger(v)||v<0||v>=daysBefore(10000)*86400)fail();
 let day=Math.floor(v/86400),s=v%86400,lo=1,hi=10000;
 while(hi-lo>1){const mid=Math.floor((lo+hi)/2);if(daysBefore(mid)<=day)lo=mid;else hi=mid}
 const y=lo;day-=daysBefore(y);let m=1;
 for(const length of months(y)){if(day<length)break;day-=length;m++}
 const pad=(n,k=2)=>String(n).padStart(k,'0');
 return pad(y,4)+'-'+pad(m)+'-'+pad(day+1)+'T'+pad(Math.floor(s/3600))+':'+pad(Math.floor(s%3600/60))+':'+pad(s%60)+'Z';
}
function pyOrder(a,b){
 const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
 for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;
}
function asciiString(v){return JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))}
function budget(v){
 if(typeof v==='string')return asciiString(v).length;
 if(typeof v==='number')return 32; // conservative over both Python and JS finite binary64 serializations
 if(v===null||typeof v==='boolean')return 5;
 if(Array.isArray(v))return 2+v.reduce((s,x)=>s+budget(x)+1,0);
 return 2+Object.keys(v).reduce((s,k)=>s+budget(k)+budget(v[k])+2,0);
}
const identity=r=>({entity_id:r.entity_id,revision_id:r.revision_id,effective_at:r.effective_at,recorded_at:r.recorded_at});
function validate(revisions){
 if(!Array.isArray(revisions)||revisions.length>MAX_REVISIONS)fail();
 const ids=new Set(),coords=new Set();let size=2;
 for(const r of revisions){
  exact(r,['entity_id','revision_id','effective_at','recorded_at','payload']);
  string(r.entity_id,256,true);string(r.revision_id,256,true);toSeconds(r.effective_at);toSeconds(r.recorded_at);
  const fields=object(r.payload);if(fields.length>64)fail();
  for(const k of fields){
   string(k,256);const v=r.payload[k];
   if(typeof v==='string')string(v,4096);
   else if(v===null||typeof v==='boolean'){}
   else if(typeof v!=='number'||!Number.isFinite(v))fail();
  }
  const coord=JSON.stringify([r.entity_id,r.effective_at,r.recorded_at]);
  if(ids.has(r.revision_id)||coords.has(coord))fail();
  ids.add(r.revision_id);coords.add(coord);size+=budget(r)+1;if(size>MAX_INPUT_BYTES)fail();
 }
}
// Strict bounded JSON scanner: lexical integers safe, finite reals separate during parse.
export function parseRequest(s){
 if(typeof s!=='string'||encoder.encode(s).length>MAX_INPUT_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&' \t\r\n'.includes(s[i]))i++};
 function str(){
  if(s[i]!=='"')fail();const start=i++;
  while(i<s.length){const c=s[i++];if(c==='\\'){if(i>=s.length)fail();i++}
   else if(c==='"'){try{return JSON.parse(s.slice(start,i))}catch{fail()}}}
  fail();
 }
 function read(depth){
  if(depth>32)fail();ws();const c=s[i];
  if(c==='"')return str();
  if(c==='{'){
   i++;ws();const o=Object.create(null),seen=new Set();if(s[i]==='}'){i++;return o}
   while(true){ws();const k=str();if(seen.has(k))fail();seen.add(k);ws();if(s[i++]!==':')fail();
    o[k]=read(depth+1);ws();if(s[i]==='}'){i++;return o}if(s[i++]!==',')fail()}
  }
  if(c==='['){i++;ws();const a=[];if(s[i]===']'){i++;return a}
   while(true){a.push(read(depth+1));ws();if(s[i]===']'){i++;return a}if(s[i++]!==',')fail()}}
  for(const [token,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(token,i)){i+=token.length;return v}
  const m=/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/.exec(s.slice(i,i+513));
  if(!m||m[0].length>512)fail();i+=m[0].length;
  if(/[0-9.eE]/.test(s[i]??''))fail();
  const value=Number(m[0]);if(!Number.isFinite(value))fail();
  if(!/[.eE]/.test(m[0])&&(!Number.isSafeInteger(value)||m[0].length>17))fail();
  return value;
 }
 const result=read(0);ws();if(i!==s.length)fail();return result;
}
export function timeline(q){
 exact(q,['revisions','effective_at','known_start','known_end']);
 const begin=toSeconds(q.known_start),end=toSeconds(q.known_end);toSeconds(q.effective_at);
 if(end<begin)fail();validate(q.revisions);
 const best=new Map(),groups=new Map();
 const update=r=>{
  if(r.effective_at>q.effective_at)return;
  const old=best.get(r.entity_id);
  if(!old||r.effective_at>old.effective_at||(r.effective_at===old.effective_at&&r.recorded_at>old.recorded_at))best.set(r.entity_id,r);
 };
 for(const r of q.revisions){
  if(r.recorded_at<q.known_start)update(r);
  else if(r.recorded_at<q.known_end){if(!groups.has(r.recorded_at))groups.set(r.recorded_at,[]);groups.get(r.recorded_at).push(r)}
 }
 if(groups.size>MAX_EVENT_GROUPS)fail();
 const state=()=>[...best.keys()].sort(pyOrder).map(e=>identity(best.get(e)));
 let current=state(),cursor=q.known_start,entries=0;
 const intervals=[],events=[],counts={input_revisions:q.revisions.length,arrivals_in_window:0,selected_arrivals:0,eligible_not_selected_arrivals:0,effective_future_arrivals:0,state_change_events:0};
 function add(lo,hi,s){
  if(lo===hi)return;
  entries+=s.length;if(entries>MAX_ENTRIES)fail();
  intervals.push({known_start:lo,known_end:hi,selected:s});
 }
 for(const known of [...groups.keys()].sort()){
  const arrivals=groups.get(known),before=current;
  arrivals.forEach(update);current=state();
  const prior=new Map(before.map(x=>[x.entity_id,x.revision_id])),next=new Map(current.map(x=>[x.entity_id,x.revision_id]));
  const changes=[...new Set([...prior.keys(),...next.keys()])].sort(pyOrder).filter(e=>prior.get(e)!==next.get(e))
     .map(e=>({entity_id:e,before_revision_id:prior.get(e)??null,after_revision_id:next.get(e)??null}));
  const changed=changes.length>0;
  if(changed){add(cursor,known,before);cursor=known;counts.state_change_events++}
  const ordered=[...arrivals].sort((a,b)=>pyOrder(a.entity_id,b.entity_id)||pyOrder(a.effective_at,b.effective_at)||pyOrder(a.revision_id,b.revision_id));
  const classified=ordered.map(a=>{
   const kind=a.effective_at>q.effective_at?'effective_future':next.get(a.entity_id)===a.revision_id?'selected':'eligible_not_selected';
   counts[kind+'_arrivals']++;return {...identity(a),classification:kind};
  });
  counts.arrivals_in_window+=arrivals.length;
  events.push({known_at:known,arrivals:classified,selection_changed:changed,changes});
 }
 add(cursor,q.known_end,current);
 const times=new Set();
 if(begin<end){
  const last=end-1;times.add(begin);times.add(last);
  for(const known of groups.keys()){
   const t=toSeconds(known);times.add(t);if(t>begin)times.add(t-1);if(t<last)times.add(t+1);
  }
 }
 const probes=[];let pos=0,probeBudget=0;
 for(const t of [...times].sort((a,b)=>a-b)){
  const known=formatSeconds(t);
  while(intervals[pos].known_end<=known)pos++;
  const selected=intervals[pos].selected;
  const ids=selected.map(r=>r.revision_id);
  probeBudget+=ids.reduce((s,r)=>s+budget(r)+1,64);
  if(probeBudget>MAX_OUTPUT)fail();
  probes.push({known_at:known,selected_count:ids.length,selected_revision_ids:ids});
 }
 const result={effective_at:q.effective_at,known_start:q.known_start,known_end:q.known_end,counts,events,intervals,probes,probe_count:probes.length};
 if(budget(result)>MAX_OUTPUT)fail();
 return result;
}
