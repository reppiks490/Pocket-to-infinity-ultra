/* Fixed single-snapshot assignment and proposed assignment audit.
 * Reuses exact pinned L11-C manifest; no duplicated hash partition algorithm.
 */
import {MAX_INPUT_BYTES,decode,canonical,compareCodePoints,audit as stability} from "../js-stability/stability.mjs";
export {MAX_INPUT_BYTES};
const fail=()=>{throw new TypeError("Invalid bounded assignment request");};
const sorted=xs=>[...xs].sort(compareCodePoints);
function shape(o,keys){
 if(o===null||typeof o!=="object"||Array.isArray(o)||Object.keys(o).length!==keys.length||!keys.every(k=>Object.hasOwn(o,k)))fail();
}
function label(v){
 if(typeof v!=="string"||Array.from(v).length>256||/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(v))fail();
 for(const c of v){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)fail();}
 return v;
}
export async function assignmentAudit(raw){
 const req=decode(raw);
 if(req===null||typeof req!=="object"||Array.isArray(req))fail();
 const has=Object.hasOwn(req,"assignments");
 shape(req,has?["records","salt","partitions","assignments"]:["records","salt","partitions"]);
 // The reused stability module bounds its synthetic before/after envelope;
 // additionally bound the entire caller's canonical ASCII request.
 if(canonical(req,true).length>MAX_INPUT_BYTES)fail();
 let proposed=null;
 if(has){
  if(!Array.isArray(req.assignments)||req.assignments.length>10000||!Array.isArray(req.partitions))fail();
  const partitions=new Set(req.partitions.map(p=>{if(p===null||typeof p!=="object")fail();return label(p.partition);}));
  proposed=new Map();
  for(const r of req.assignments){
   shape(r,["record_id","group_id","partition"]);
   const id=label(r.record_id),group=label(r.group_id),part=label(r.partition);
   if(proposed.has(id)||!partitions.has(part))fail();
   proposed.set(id,{record_id:id,group_id:group,partition:part});
  }
 }
 const result=(await stability({before:req.records,after:[],salt:req.salt,partitions:req.partitions})).before.manifest;
 if(!has)return result;
 const authentic=new Map(result.assignments.map(r=>[r.record_id,r]));
 const missing_record_ids=sorted([...authentic.keys()].filter(id=>!proposed.has(id)));
 const unknown_record_ids=sorted([...proposed.keys()].filter(id=>!authentic.has(id)));
 const wrong_group_record_ids=[],differing_partition_record_ids=[],observed=new Map();
 for(const id of sorted([...authentic.keys()].filter(id=>proposed.has(id)))){
  const actual=authentic.get(id),claimed=proposed.get(id);
  if(claimed.group_id!==actual.group_id)wrong_group_record_ids.push(id);
  if(claimed.partition!==actual.partition)differing_partition_record_ids.push(id);
  if(!observed.has(actual.group_id))observed.set(actual.group_id,new Set());
  observed.get(actual.group_id).add(claimed.partition);
 }
 const leaked_group_ids=sorted([...observed.keys()].filter(g=>observed.get(g).size>1));
 const passes=![missing_record_ids,unknown_record_ids,wrong_group_record_ids,leaked_group_ids,differing_partition_record_ids].some(a=>a.length);
 return {...result,audit:{missing_record_ids,unknown_record_ids,wrong_group_record_ids,leaked_group_ids,differing_partition_record_ids,passes}};
}
