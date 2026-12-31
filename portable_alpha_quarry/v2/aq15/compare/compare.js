(function(root){
"use strict";
let apiModel;
if(typeof module==="object"&&module.exports){
 const fs=require("node:fs"),crypto=require("node:crypto"),path=require("node:path");
 const file=path.join(__dirname,"model_pinned.js"),raw=fs.readFileSync(file);
 if(crypto.createHash("sha256").update(raw).digest("hex")!=="571b8a3b030ad41d08d60018a26f90949f429b454694643ca1bf149d56e93503")throw Error("Pinned model unavailable or changed.");
 apiModel=require(file);
}else apiModel=root.ScenarioModel;
const AXES=["quantities","unit_cost_cents","batches"];
const STATUS={matched:1,added:2,removed:3,ambiguous:4};
function need(ok){if(!ok)throw Error("Invalid comparison assumptions.");}
function key(r){return [r.quantity_per_batch,r.unit_cost_cents,r.batches].join("/");}
function prepare(q){
 need(q!==null&&typeof q==="object"&&!Array.isArray(q)&&Object.keys(q).sort().join(",")==="batches,fixed_cost_cents,quantities,title,unit_cost_cents");
 let product=1;const typed={title:q.title,fixed_cost_cents:q.fixed_cost_cents},dedup={title:q.title,fixed_cost_cents:q.fixed_cost_cents},counts={};
 for(const axis of AXES){
  const v=q[axis];need(Array.isArray(v)&&v.length>=1&&v.length<=30&&v.every(Number.isSafeInteger));
  product*=v.length;need(product<=500);
  typed[axis]=v.slice();dedup[axis]=[...new Set(v)];counts[axis]=new Map();
  for(const x of v)counts[axis].set(x,(counts[axis].get(x)||0)+1);
 }
 const out=apiModel.model(dedup); // exact first-party validation and model, no duplicate first-wins
 const entries=new Map();
 for(const r of out.rows){
  const count=counts.quantities.get(r.quantity_per_batch)*counts.unit_cost_cents.get(r.unit_cost_cents)*counts.batches.get(r.batches);
  need(Number.isSafeInteger(count)&&count>=1&&count<=500&&!entries.has(key(r)));
  entries.set(key(r),{r,count});
 }
 return {typed,entries};
}
function compare(q){
 need(q!==null&&typeof q==="object"&&!Array.isArray(q)&&Object.keys(q).sort().join(",")==="after,before");
 const a=prepare(q.before),b=prepare(q.after);
 const keys=[...new Set([...a.entries.keys(),...b.entries.keys()])].map(k=>k.split("/").map(Number));
 keys.sort((x,y)=>x[0]-y[0]||x[1]-y[1]||x[2]-y[2]);
 const counts={matched:0,added:0,removed:0,ambiguous:0},rows=[];
 for(const [qty,cost,batches] of keys){
  const k=[qty,cost,batches].join("/"),x=a.entries.get(k),y=b.entries.get(k);
  const left=x?.count??0,right=y?.count??0;
  const status=left>1||right>1?"ambiguous":left&&right?"matched":left?"removed":"added";
  counts[status]++;
  const before=status!=="ambiguous"&&x?x.r.total_cost_cents:null,after=status!=="ambiguous"&&y?y.r.total_cost_cents:null;
  const delta=status==="matched"?after-before:null;
  need(delta===null||Number.isSafeInteger(delta));
  rows.push({quantity_per_batch:qty,unit_cost_cents:cost,batches,status,status_code:STATUS[status],
             before_count:left,after_count:right,before_total_cents:before,after_total_cents:after,delta_cents:delta});
 }
 return {before_assumptions:a.typed,after_assumptions:b.typed,counts,rows,cost_unit:"integer cents",key_fields:["quantity_per_batch","unit_cost_cents","batches"]};
}
const COLUMNS=["quantity_per_batch","unit_cost_cents","batches","status_code","before_count","after_count","before_total_cents","after_total_cents","delta_cents"];
function toCSV(result){
 return COLUMNS.join(",")+"\r\n"+result.rows.map(r=>COLUMNS.map(k=>{
  const v=r[k];need(v===null||Number.isSafeInteger(v));return v===null?"":String(v);
 }).join(",")).join("\r\n")+"\r\n";
}
const api={compare,toCSV,prepare,parseInput:apiModel.parseInput};
if(typeof module==="object"&&module.exports)module.exports=api;
else root.ScenarioCompare=api;
})(typeof globalThis!=="undefined"?globalThis:this);
