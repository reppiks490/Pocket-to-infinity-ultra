// Pure explicit panel-wave observation accounting; no external cohort inference.
export const MAX_BYTES=2097152;
const STATES=['eligible_observed','eligible_missing','ineligible','unknown'],OBS=STATES[0],UNKNOWN=STATES[3],encoder=new TextEncoder();
const fail=code=>{throw Error(code)};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
const counts=()=>Object.fromEntries(STATES.map(s=>[s,0]));
function shape(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail('invalid_schema')}
function label(s){if(typeof s!=='string'||s.length>128||blank.test(s)||/[\ud800-\udfff]/u.test(s)||encoder.encode(s).length>128)fail('invalid_label');return s}
export function audit(spec){
 shape(spec,['waves','records']);const {waves,records}=spec;
 if(!Array.isArray(waves)||waves.length<1||waves.length>64)fail('invalid_waves');
 const order=new Map();for(const [i,w] of waves.entries()){label(w);if(order.has(w))fail('duplicate_wave');order.set(w,i)}
 if(!Array.isArray(records)||records.length>16000)fail('invalid_records');
 const histories=new Map();
 for(const r of records){
  shape(r,['id','wave','eligible','observed']);const pid=label(r.id),w=label(r.wave);
  if(!order.has(w))fail('unknown_wave');if(typeof r.eligible!=='boolean'||typeof r.observed!=='boolean')fail('invalid_boolean');
  if(r.observed&&!r.eligible)fail('observed_ineligible');
  if(!histories.has(pid))histories.set(pid,new Map());const history=histories.get(pid),idx=order.get(w);
  if(history.has(idx))fail('duplicate_record');history.set(idx,r.observed?OBS:r.eligible?STATES[1]:STATES[2]);
  if(histories.size>1000)fail('too_many_ids');
 }
 const ids=[...histories.keys()].sort(cp),summaries=[],transitions=[],last=new Map();
 let prev=new Map();
 for(const [idx,w] of waves.entries()){
  const current=new Map(),c=counts(),baseline_enrolled=[],later_entrants=[],returned=[],observation_exits=[];
  const matrix=Object.fromEntries(STATES.map(s=>[s,counts()]));
  for(const pid of ids){
   const h=histories.get(pid),state=h.get(idx)??UNKNOWN;current.set(pid,state);c[state]++;
   if(state===OBS){
    if(!last.has(pid))(idx===0?baseline_enrolled:later_entrants).push(pid);
    else{const prior=last.get(pid);if(idx>prior+1){const gap=[];for(let j=prior+1;j<idx;j++)gap.push({wave:waves[j],state:h.get(j)??UNKNOWN});returned.push({id:pid,previous_observed_wave:waves[prior],gap})}}
    last.set(pid,idx);
   }else if(prev.get(pid)===OBS)observation_exits.push({id:pid,to_state:state});
   if(idx)matrix[prev.get(pid)][state]++;
  }
  const eligible_denominator=c[OBS]+c[STATES[1]];
  summaries.push({wave:w,counts:c,eligible_denominator,observed_fraction:{numerator:c[OBS],denominator:eligible_denominator},baseline_enrolled,later_entrants,returned,observation_exits});
  if(idx)transitions.push({from_wave:waves[idx-1],to_wave:w,matrix});
  prev=current;
 }
 return {counts:{ids:ids.length,reported_records:records.length,eligible_ever_observed:last.size,never_observed:ids.length-last.size},waves:summaries,transitions};
}
// Duplicate-key-preserving strict JSON parser. All valid input has no numbers.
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
