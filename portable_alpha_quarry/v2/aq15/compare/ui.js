(function(){
"use strict";
const api=globalThis.ScenarioCompare, slots={a:null,b:null};
let result=null;
const el=id=>document.getElementById(id);
const fields=["title","quantities","costs","batches","fixed"];
function invalidate(){
 result=null;el("rows").textContent="";el("csv").disabled=true;el("json").disabled=true;
 el("compare").disabled=!slots.a||!slots.b;
}
for(const slot of ["a","b"]){
 for(const field of fields)el(field+"-"+slot).addEventListener("input",()=>{
  slots[slot]=null;el("state-"+slot).textContent="Not saved";invalidate();
  el("status").textContent="Edited slot "+slot.toUpperCase()+". Save it again before comparing.";
 });
 el("save-"+slot).addEventListener("click",()=>{
  try{
   const raw=Object.fromEntries(fields.map(field=>[field,el(field+"-"+slot).value]));
   const saved=api.prepare(api.parseInput(raw));slots[slot]=saved.typed;
   el("state-"+slot).textContent="Saved in memory";invalidate();
   el("status").textContent="Slot "+slot.toUpperCase()+" saved."+(slots.a&&slots.b?" Ready to compare.":" Save the other slot.");
  }catch(e){slots[slot]=null;el("state-"+slot).textContent="Invalid — not saved";invalidate();el("status").textContent=e.message;}
 });
}
el("compare").addEventListener("click",()=>{
 try{
  if(!slots.a||!slots.b)throw Error("Save both slots first.");
  result=api.compare({before:slots.a,after:slots.b});
  el("rows").textContent="";
  for(const r of result.rows){
   const tr=document.createElement("tr");
   for(const value of [r.status,r.quantity_per_batch,r.unit_cost_cents,r.batches,r.before_count,r.after_count,r.before_total_cents,r.after_total_cents,r.delta_cents]){
    const td=document.createElement("td");td.textContent=value===null?"—":String(value);tr.appendChild(td);
   }
   el("rows").appendChild(tr);
  }
  const c=result.counts;
  el("status").textContent=c.matched+" matched, "+c.added+" added, "+c.removed+" removed, "+c.ambiguous+" ambiguous keys.";
  el("csv").disabled=false;el("json").disabled=false;
 }catch(e){invalidate();el("status").textContent=e.message;}
});
function download(text,name,mime){
 const url=URL.createObjectURL(new Blob([text],{type:mime})),a=document.createElement("a");
 a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
el("csv").addEventListener("click",()=>{if(result)download(api.toCSV(result),"scenario-comparison.csv","text/csv;charset=utf-8");});
el("json").addEventListener("click",()=>{if(result)download(JSON.stringify(result,null,2)+"\n","scenario-comparison.json","application/json;charset=utf-8");});
})();
