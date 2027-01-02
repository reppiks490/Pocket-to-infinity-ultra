/* Pure bounded L14 forward encoder; explicit typed cells avoid numeric loss. */
import {canonical,parseRequest,sha256} from "../js-recovery/recovery.mjs";
export const MAX_INPUT=5*1024*1024;
const MAX_TABLE=2*1024*1024,MAX_TRANSPORT=4*1024*1024;
const encoder=new TextEncoder();
const fail=()=>{throw new TypeError("Invalid bounded typed table");};
function keys(o,k){if(o===null||typeof o!=="object"||Array.isArray(o)||Object.keys(o).length!==k.length||!k.every(x=>Object.hasOwn(o,x)))fail();}
function text(v){
 if(typeof v!=="string"||v.length>2048||encoder.encode(v).length>2048)fail();
 for(const c of v){const cp=c.codePointAt(0);if(cp>=0xd800&&cp<=0xdfff)fail();}
 return canonical(v);
}
function cell(c){
 keys(c,["type","value"]);const v=c.value;
 if(c.type==="null"){if(v!==null)fail();return "null";}
 if(c.type==="boolean"){if(typeof v!=="boolean")fail();return String(v);}
 if(c.type==="string")return text(v);
 if(c.type==="integer"){
  if(typeof v!=="string"||v.length>312||! /^-?(0|[1-9][0-9]*)$/.test(v))fail();
  const n=BigInt(v);if(String(n)!==v||(n<0n?-n:n).toString(2).length>1024)fail();return v;
 }
 if(c.type==="real"){
  // Same explicit supported canonical dyadic subset as reviewed L14-C recovery.
  if(typeof v!=="string"||v.length>32||! /^-?(0|[1-9][0-9]*)\.[0-9]+$/.test(v))fail();
  const n=Number(v);if(!Number.isFinite(n)||Math.abs(n)>1e9||!Number.isInteger(n*64))fail();
  const repr=Object.is(n,-0)?"-0.0":Number.isInteger(n)?String(n)+".0":String(n);
  if(repr!==v)fail();return v;
 }
 fail();
}
const inert=raw=>"L14_"+btoa(raw).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
export async function encode(textInput){
 if(typeof textInput!=="string"||encoder.encode(textInput).length>MAX_INPUT)fail();
 const req=parseRequest(textInput);keys(req,["operation","table"]);if(req.operation!=="encode")fail();
 const t=req.table;keys(t,["headers","rows"]);const h=t.headers,r=t.rows;
 if(!Array.isArray(h)||h.length<1||h.length>64||!Array.isArray(r)||r.length>1000||new Set(h).size!==h.length)fail();
 const lines=[],rawRows=[];let budget=32,transportBudget=0;
 for(const [i,row] of [h,...r].entries()){
  if(!Array.isArray(row)||row.length!==h.length)fail();
  const raws=[],tokens=[];
  for(const v of row){
   const raw=i===0?text(v):cell(v);budget+=raw.length+1;if(budget>MAX_TABLE)fail();
   const token=inert(raw);transportBudget+=token.length+1;if(transportBudget>MAX_TRANSPORT)fail();
   raws.push(raw);tokens.push(token);
  }
  budget+=2;rawRows.push("["+raws.join(",")+"]");lines.push(tokens.join(",")+"\n");
 }
 const headerRaw=rawRows.shift(),raw='{"headers":'+headerRaw+',"rows":['+rawRows.join(",")+']}';
 if(raw.length>MAX_TABLE)fail();
 const transport=lines.join("");
 return {transport,manifest:{schema:"l14-inert-table-v1",rows:r.length,columns:h.length,transport_sha256:await sha256(transport),table_sha256:await sha256(raw)}};
}
