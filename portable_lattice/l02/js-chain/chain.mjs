// Pure fixed ordered supplied-snapshot ledger. No time or provenance inference.
import {compare,replay,canonical,compareCodePoints,decode,MAX_INPUT_BYTES} from '../js-replay/replay.mjs';
export const MAX_BYTES=MAX_INPUT_BYTES,MAX_OUTPUT=2097152;
const encoder=new TextEncoder(),fail=()=>{throw Error('INVALID_INPUT')};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
const hash=async v=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(canonical(v))))].map(x=>x.toString(16).padStart(2,'0')).join('');
function shape(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o))||Reflect.ownKeys(o).length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail()}
function label(s){if(typeof s!=='string'||blank.test(s)||s.length>128||encoder.encode(s).length>128||/[\ud800-\udfff]/u.test(s))fail();return s}
function independent(rows){const m=new Map();for(const r of rows){const t=JSON.stringify(Object.keys(r).sort(compareCodePoints).map(k=>[k,r[k]===null?'null':typeof r[k],r[k]]));m.set(t,(m.get(t)||0)+1)}return m}
function same(a,b){const x=independent(a),y=independent(b);return x.size===y.size&&[...x].every(([k,v])=>y.get(k)===v)}
async function multiset(rows){const tokens=rows.map(r=>canonical(r)).sort(compareCodePoints);return [...new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode('['+tokens.join(',')+']')))].map(x=>x.toString(16).padStart(2,'0')).join('')}
const tally=r=>Object.fromEntries(['rows_before','rows_after','unchanged_rows','removed_rows','added_rows','duplicate_key_groups','unique_changed_groups'].map(k=>[k,r[k]]));
function conserve(r){if(r.rows_before!==r.unchanged_rows+r.removed_rows||r.rows_after!==r.unchanged_rows+r.added_rows)fail()}
export function parseRequest(text){if(typeof text!=='string')fail();return decode(encoder.encode(text))}
export async function chain(q){
 shape(q,['key_fields','snapshots']);const {key_fields:k,snapshots}=q;
 if(!Array.isArray(snapshots)||snapshots.length<2||snapshots.length>16)fail();
 const ids=new Set();let totalRows=0,totalBytes=0;const rows=[],snapshot_summaries=[];
 for(const [position,s] of snapshots.entries()){
  shape(s,['snapshot_id','rows']);const sid=label(s.snapshot_id);if(ids.has(sid))fail();ids.add(sid);
  if(!Array.isArray(s.rows)||s.rows.length>1000||(totalRows+=s.rows.length)>8000)fail();
  // Validate each snapshot through the pinned matcher before hashing/counter work.
  compare(s.rows,[],k);
  totalBytes+=s.rows.reduce((n,r)=>n+encoder.encode(canonical(r)).length,0);if(totalBytes>2097152)fail();
  rows.push(s.rows);snapshot_summaries.push({position,snapshot_id_sha256:await hash(sid),row_count:s.rows.length,row_multiset_sha256:await multiset(s.rows)});
 }
 const adjacent=[],forwards=[],backwards=[];let gross_added_rows=0,gross_removed_rows=0,gross_unchanged_rows=0;
 let cursor=rows[0];
 for(let i=1;i<rows.length;i++){
  const before=rows[i-1],after=rows[i],delta=compare(before,after,k),back=compare(after,before,k);
  conserve(delta);conserve(back);
  if(!same(cursor,before))fail();
  const p=await replay({before:cursor,key_fields:k,report:delta});
  if(!p.inverse_verified||!same(p.target,after)||!same(p.inverse,before)||p.original_row_multiset_sha256!==snapshot_summaries[i-1].row_multiset_sha256||p.target_row_multiset_sha256!==snapshot_summaries[i].row_multiset_sha256)fail();
  const dh=await hash(delta),bh=await hash(back);if(p.forward_report_sha256!==dh||p.inverse_report_sha256!==bh)fail();
  forwards.push(delta);backwards.push(back);cursor=p.target;
  gross_added_rows+=delta.added_rows;gross_removed_rows+=delta.removed_rows;gross_unchanged_rows+=delta.unchanged_rows;
  adjacent.push({before_position:i-1,after_position:i,forward_report_sha256:dh,inverse_report_sha256:bh,forward_replay_sha256:await hash(p),counts:tally(delta),actual_target_verified:true,actual_inverse_verified:true});
 }
 const final=rows.at(-1);if(!same(cursor,final))fail();const final_multiset_sha256=await multiset(cursor);
 for(let i=backwards.length-1;i>=0;i--){
  if(!same(cursor,rows[i+1]))fail();
  const p=await replay({before:cursor,key_fields:k,report:backwards[i]});
  if(!p.inverse_verified||!same(p.target,rows[i])||!same(p.inverse,rows[i+1])||p.forward_report_sha256!==adjacent[i].inverse_report_sha256||p.inverse_report_sha256!==adjacent[i].forward_report_sha256)fail();
  adjacent[i].reverse_replay_sha256=await hash(p);adjacent[i].cumulative_reverse_step_verified=true;cursor=p.target;
 }
 if(!same(cursor,rows[0]))fail();const first_multiset_sha256=await multiset(cursor);
 const direct=compare(rows[0],final,k);conserve(direct);
 const net=await replay({before:rows[0],key_fields:k,report:direct});
 if(!net.inverse_verified||!same(net.target,final)||!same(net.inverse,rows[0]))fail();
 const transient_canceled_add_remove_pairs=gross_added_rows-direct.added_rows;
 if(transient_canceled_add_remove_pairs<0||transient_canceled_add_remove_pairs!==gross_removed_rows-direct.removed_rows||gross_added_rows-gross_removed_rows!==final.length-rows[0].length)fail();
 const out={schema:'pocket.lattice.l02.supplied_snapshot_chain.v1',supplied_order_only:true,temporal_truth_verified:false,source_completeness_verified:false,hashes_assure_privacy:false,raw_values_emitted:false,row_order_preserved:false,cumulative_forward_verified:true,cumulative_reverse_verified:true,net_direct_replay_verified:true,conservation_verified:true,first_multiset_sha256,final_multiset_sha256,snapshot_summaries,adjacent,direct:{report_sha256:await hash(direct),replay_sha256:await hash(net),counts:tally(direct)},counts:{snapshots:rows.length,adjacent_steps:adjacent.length,total_supplied_rows:totalRows,gross_added_rows,gross_removed_rows,gross_unchanged_rows,direct_added_rows:direct.added_rows,direct_removed_rows:direct.removed_rows,transient_canceled_add_remove_pairs}};
 return {...out,ledger_sha256:await hash(out)};
}
