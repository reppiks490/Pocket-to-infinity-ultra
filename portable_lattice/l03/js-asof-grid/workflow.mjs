/* Fixed offline multi-source point-in-time selection -> UTC grid observation coverage. */
import {retrieve} from "../../l04/js-asof/asof.mjs";
import {audit as gridAudit} from "../js-coverage/grid.mjs";
import {parseRequest,sha256} from "../../l14/js-recovery/recovery.mjs";
export const MAX_BYTES=1048576;
const encoder=new TextEncoder();
function fail(){throw new TypeError("Invalid bounded as-of grid request");}
function keys(o,k){if(o===null||typeof o!=="object"||Array.isArray(o)||Object.keys(o).length!==k.length||!k.every(x=>Object.hasOwn(o,x)))fail();}
function cmp(a,b){const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;}
function ascii(v){return JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0"));}
function canon(v){
 if(v===null||typeof v==="boolean")return String(v);
 if(typeof v==="number"){if(!Number.isSafeInteger(v))fail();return String(v===0?0:v);}
 if(typeof v==="string")return ascii(v);
 if(Array.isArray(v))return "["+v.map(canon).join(",")+"]";
 if(v&&typeof v==="object")return "{"+Object.keys(v).sort(cmp).map(k=>ascii(k)+":"+canon(v[k])).join(",")+"}";
 fail();
}
function label(v){
 if(typeof v!=="string"||encoder.encode(v).length>128||/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(v))fail();
 for(const c of v){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)fail();}return v;
}
export async function workflow(text){
 if(typeof text!=="string"||encoder.encode(text).length>MAX_BYTES)fail();
 const req=parseRequest(text);keys(req,["effective_at","known_at","grid","sources"]);
 keys(req.grid,["start","end","step_seconds"]);
 if(canon(req).length>MAX_BYTES||!Array.isArray(req.sources)||req.sources.length<1||req.sources.length>16)fail();
 const byId=new Map();let total=0;
 for(const s of req.sources){
  keys(s,["source_id","revisions"]);const id=label(s.source_id);
  if(byId.has(id)||!Array.isArray(s.revisions))fail();
  total+=s.revisions.length;if(total>10000)fail();byId.set(id,s.revisions);
 }
 const selection=[],sources=[];
 for(const id of [...byId.keys()].sort(cmp)){
  const q={effective_at:req.effective_at,known_at:req.known_at,revisions:byId.get(id)};
  // Outer reviewed strict decoder has already validated integer lexical transport.
  // Inner reviewed retrieval validates every row, including excluded rows.
  const input=canon(q),report=retrieve(input),observations=report.selected.map(x=>x.effective_at);
  sources.push({source_id:id,observations});
  selection.push({source_id:id,input_sha256:await sha256(input),selection_sha256:await sha256(canon(report)),selected_count:observations.length,counts:report.counts});
 }
 const coverage=gridAudit({...req.grid,sources});
 for(const s of selection){
  const g=coverage.sources.find(x=>x.source_id===s.source_id);
  s.grid_receipt_sha256=await sha256(canon(g.receipt));
 }
 return {schema:"pocket.lattice.l03.asof_grid.v1",effective_at:req.effective_at,known_at:req.known_at,
   observation_only:true,source_completeness_verified:false,request_canonical_sha256:await sha256(canon(req)),
   coverage_sha256:await sha256(canon(coverage)),source_receipts:selection,coverage};
}
