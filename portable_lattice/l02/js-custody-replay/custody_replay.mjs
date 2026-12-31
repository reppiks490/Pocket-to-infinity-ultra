// Fixed supplied-inventory custody-to-multiset workflow. Pure ECMAScript + Web Crypto.
import {restore} from '../../l16/js-custody/custody.mjs';
import {compare,replay,canonical,compareCodePoints} from '../js-replay/replay.mjs';
export const MAX_BYTES=16777216,MAX_OUTPUT=2097152;
const MAX_SOURCE=524288,encoder=new TextEncoder();
const fail=()=>{throw Error('INVALID_INPUT')};
function shape(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)))fail()}
const sha=async bytes=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('');
const digest=v=>sha(encoder.encode(canonical(v)));
function keyCheck(keys){if(!Array.isArray(keys)||keys.length<1||keys.length>8||new Set(keys).size!==keys.length||keys.some(k=>typeof k!=='string'||encoder.encode(k).length>128||/[\ud800-\udfff]/u.test(k)))fail()}
function decode64(s){return Uint8Array.from(atob(s),x=>x.charCodeAt(0))}
function independent(rows){
 const m=new Map();
 for(const row of rows){
  const token=JSON.stringify(Object.keys(row).sort(compareCodePoints).map(k=>[k,row[k]===null?'null':typeof row[k],row[k]]));
  m.set(token,(m.get(token)||0)+1);
 }
 return m;
}
function sameCounter(a,b){return a.size===b.size&&[...a].every(([k,v])=>b.get(k)===v)}
async function multisetHash(rows){return sha(encoder.encode('['+rows.map(r=>canonical(r)).sort(compareCodePoints).join(',')+']'))}
async function custody(inventory){
 if(!inventory||!Number.isSafeInteger(inventory.source_length)||inventory.source_length<0||inventory.source_length>MAX_SOURCE)fail();
 // Input was lexically parsed before this reserialization; no decimal/exponent/-0 or unsafe integer can vanish.
 const restored=await restore(JSON.stringify({operation:'restore',inventory}));
 const bytes=decode64(restored.source_base64);
 if(restored.source_length!==bytes.length||restored.source_length!==inventory.source_length||await sha(bytes)!==inventory.source_sha256||restored.source_sha256!==inventory.source_sha256)fail();
 const receipt=inventory.receipt,counts=receipt.counts;
 if(counts.lines!==counts.accepted+counts.rejected||receipt.accepted.length!==counts.accepted||receipt.rejected.length!==counts.rejected)fail();
 return {rows:receipt.accepted.map(x=>x.record),summary:{source_sha256:inventory.source_sha256,restored_sha256:restored.source_sha256,source_length:bytes.length,split_inventory_sha256:await digest(inventory),quarantine_receipt_sha256:await digest(receipt),exact_byte_restore_verified:true,counts}};
}
export async function consume(text){
 const q=parseRequest(text);shape(q,['before_inventory','after_inventory','key_fields','policy']);keyCheck(q.key_fields);
 if(!['strict','accepted-only'].includes(q.policy))fail();
 const b=await custody(q.before_inventory),a=await custody(q.after_inventory),custodySummary={before:b.summary,after:a.summary};
 const partial=Boolean(b.summary.counts.rejected||a.summary.counts.rejected);
 if(partial&&q.policy==='strict'){const e=Error('QUARANTINE_REJECTED');e.code='QUARANTINE_REJECTED';e.summary={before:{counts:b.summary.counts},after:{counts:a.summary.counts}};throw e}
 const delta=compare(b.rows,a.rows,q.key_fields),proof=await replay({before:b.rows,key_fields:q.key_fields,report:delta});
 if(!proof.inverse_verified||!sameCounter(independent(b.rows),independent(proof.inverse))||!sameCounter(independent(a.rows),independent(proof.target)))fail();
 const [bh,ah,th,ih]=await Promise.all([b.rows,a.rows,proof.target,proof.inverse].map(multisetHash));
 const report_sha256=await digest(delta);
 if(bh!==ih||ah!==th||proof.original_row_multiset_sha256!==bh||proof.target_row_multiset_sha256!==th||proof.forward_report_sha256!==report_sha256||delta.rows_before!==b.rows.length||delta.rows_after!==a.rows.length||delta.unchanged_rows+delta.removed_rows!==b.rows.length||delta.unchanged_rows+delta.added_rows!==a.rows.length)fail();
 const counts=Object.fromEntries(['rows_before','rows_after','unchanged_rows','removed_rows','added_rows','duplicate_key_groups','unique_changed_groups'].map(k=>[k,delta[k]]));
 return {schema:'pocket.lattice.e07.inventory_custody_inverse_replay.v1',policy:q.policy,scope:partial?'accepted_rows_only_partial':'supplied_rows_only',source_completeness_verified:false,source_authenticity_verified:false,hashes_assure_privacy:false,raw_values_emitted:false,row_order_preserved_by_multiset_replay:false,stage_digest_format:'compact_sorted_UTF8_JSON',custody:custodySummary,delta:{report_sha256,counts,accepted_row_count_conservation_verified:true},replay:{result_sha256:await digest(proof),original_accepted_before_multiset_sha256:bh,actual_accepted_after_multiset_sha256:ah,reconstructed_target_multiset_sha256:th,inverse_multiset_sha256:ih,inverse_report_sha256:proof.inverse_report_sha256,counts:proof.counts},inverse_verified:true,target_matches_actual_accepted_after:true,request_sha256:await sha(encoder.encode(text))};
}
export function parseRequest(s){
 if(typeof s!=='string'||new TextEncoder().encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){const a=i++;while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(a,i));if(c==='\\')i++}fail()}
 function value(depth){if(depth>12)fail();ws();const c=s[i];if(c==='"')return str();if(c==='{'||c==='['){i++;ws();const obj=c==='{',o=obj?Object.create(null):[],end=obj?'}':']';if(s[i]===end){i++;return o}while(true){ws();if(obj){if(s[i]!=='"')fail();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1)}else{o.push(value(depth+1));if(o.length>10000)fail()}ws();if(s[i]===end){i++;return o}if(s[i++]!==',')fail()}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
 const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i));if(!m||m[0]==="-0"||m[0].length>17)fail();i+=m[0].length;const x=Number(m[0]);if(!Number.isSafeInteger(x))fail();return x}
 const out=value(0);ws();if(i!==s.length)fail();return out;
}
