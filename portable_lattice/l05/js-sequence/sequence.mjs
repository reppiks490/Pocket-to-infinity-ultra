// Pure single-snapshot revision sequence audit; no external truth inference.
export const MAX_BYTES=4194304, MAX_OUTPUT=33554432;
const fail=()=>{throw new Error('INVALID_INPUT')};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
const cmp=(a,b)=>cp(a.entity_id,b.entity_id)||a.sequence-b.sequence||cp(a.revision_id,b.revision_id)||cp(a.payload_sha256,b.payload_sha256);
function exact(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![null,Object.prototype].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail()}
function id(s){if(typeof s!=='string'||blank.test(s)||Array.from(s).length>256||/[\ud800-\udfff]/u.test(s))fail();return s}
function n(x){if(!Number.isSafeInteger(x)||x<1)fail();return x}
function arr(x){if(!Array.isArray(x)||x.length>10000)fail();return x}
const ek=['entity_id','sequence','revision_id','payload_sha256'], wk=['entity_id','start','end'];
const key=r=>JSON.stringify(ek.map(k=>r[k])), coord=r=>JSON.stringify([r.entity_id,r.sequence]);
const add=(m,k,v)=>{if(!m.has(k))m.set(k,[]);m.get(k).push(v)};
function snapshot(events,windows,explicit){
 const bounds=new Map(), rows=new Map(), counts=new Map(), byId=new Map(), byCoord=new Map(), byEntity=new Map();
 if(explicit)for(const w of arr(windows)){exact(w,wk);const x=id(w.entity_id),start=n(w.start),end=n(w.end);if(start>end||bounds.has(x))fail();bounds.set(x,[start,end])}
 for(const r of arr(events)){exact(r,ek);const entity_id=id(r.entity_id),sequence=n(r.sequence),revision_id=id(r.revision_id),payload_sha256=r.payload_sha256;if(typeof payload_sha256!=='string'||payload_sha256.length!==64||!(/^[a-f0-9]{64}$/).test(payload_sha256))fail();if(explicit){const w=bounds.get(entity_id);if(!w||sequence<w[0]||sequence>w[1])fail()}else{bounds.set(entity_id,[1,Math.max(sequence,bounds.get(entity_id)?.[1]||0)])}const row={entity_id,sequence,revision_id,payload_sha256},k=key(row);rows.set(k,row);counts.set(k,(counts.get(k)||0)+1)}
 const sorted=[...rows.values()].sort(cmp);
 for(const r of sorted){add(byId,r.revision_id,r);add(byCoord,coord(r),r)}
 for(const rs of byCoord.values())add(byEntity,rs[0].entity_id,rs);
 const ic=new Set([...byId].filter(([,rs])=>rs.length>1).map(([k])=>k));
 const entities=[];
 for(const entity_id of [...bounds.keys()].sort(cp)){
  const [start,end]=bounds.get(entity_id),missing_ranges=[],conflicted_sequences=[],conflict_evidence=[],repeated_digest_sequences=[],reversions=[];
  let cursor=start,prevSeq=null,prevDigest=null,segment=new Map();
  for(const rs of byEntity.get(entity_id)||[]){
   const seq=rs[0].sequence;if(seq>cursor)missing_ranges.push([cursor,seq-1]);cursor=seq+1;
   const causes=[];if(rs.length>1)causes.push('SEQUENCE_CONFLICT');if(rs.some(r=>ic.has(r.revision_id)))causes.push('REVISION_ID_CONFLICT');
   if(causes.length){conflicted_sequences.push(seq);conflict_evidence.push({sequence:seq,causes,events:rs});prevSeq=null;prevDigest=null;segment.clear();continue}
   if(prevSeq===null||seq!==prevSeq+1){segment.clear();prevDigest=null}
   const d=rs[0].payload_sha256;if(d===prevDigest)repeated_digest_sequences.push(seq);else if(segment.has(d))reversions.push({sequence:seq,prior_sequence:segment.get(d),payload_sha256:d});
   segment.set(d,seq);prevSeq=seq;prevDigest=d;
  }
  if(cursor<=end)missing_ranges.push([cursor,end]);entities.push({entity_id,start,end,missing_ranges,conflicted_sequences,conflict_evidence,repeated_digest_sequences,reversions});
 }
 const report={window_mode:explicit?'explicit':'observed_end',entities,revision_id_conflicts:[...ic].sort(cp).map(revision_id=>({revision_id,events:byId.get(revision_id)})),duplicate_events:sorted.filter(r=>counts.get(key(r))>1).map(event=>({event,extra_count:counts.get(key(event))-1})),counts:{input:events.length,distinct_events:rows.size,identical_duplicates:events.length-rows.size,observed_coordinates:byCoord.size,conflicted_coordinates:entities.reduce((s,r)=>s+r.conflicted_sequences.length,0),repeated_digest:entities.reduce((s,r)=>s+r.repeated_digest_sequences.length,0),reversions:entities.reduce((s,r)=>s+r.reversions.length,0)}};
 return report;
}
export function audit(q){
 const explicit=q!==null&&typeof q==='object'&&Object.hasOwn(q,'windows');
 exact(q,explicit?['events','windows']:['events']);
 if(explicit&&!Array.isArray(q.windows))fail();
 return snapshot(q.events,q.windows,explicit);
}
export function parseRequest(s){
 if(typeof s!=='string'||new TextEncoder().encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){const a=i++;while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(a,i));if(c==='\\')i++}fail()}
 function value(depth){if(depth>12)fail();ws();const c=s[i];if(c==='"')return str();if(c==='{'||c==='['){i++;ws();const obj=c==='{',o=obj?Object.create(null):[],end=obj?'}':']';if(s[i]===end){i++;return o}while(true){ws();if(obj){if(s[i]!=='"')fail();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1)}else{o.push(value(depth+1));if(o.length>10000)fail()}ws();if(s[i]===end){i++;return o}if(s[i++]!==',')fail()}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
 const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i));if(!m||m[0].length>17)fail();i+=m[0].length;const x=Number(m[0]);if(!Number.isSafeInteger(x))fail();return x}
 const out=value(0);ws();if(i!==s.length)fail();return out;
}
