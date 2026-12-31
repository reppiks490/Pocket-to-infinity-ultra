(function(){
"use strict";
const api=globalThis.PocketMaterials,el=id=>document.getElementById(id);
let state=api.empty();
const ids=["title","quantities","costs","batches","fixed","min-units","max-units","max-cost","unit-reserve","fixed-reserve","objective"];
const status=s=>{el("status").textContent=s;};
function num(v){if(!/^(0|[1-9][0-9]*)$/.test(v))throw Error("Enter whole nonnegative integers.");return Number(v);}
function list(v){return v.split(",").map(x=>num(x.trim()));}
function read(){return {assumptions:{title:el("title").value,quantities:list(el("quantities").value),unit_cost_cents:list(el("costs").value),batches:list(el("batches").value),fixed_cost_cents:num(el("fixed").value)},constraints:{min_units:num(el("min-units").value),max_units:num(el("max-units").value),max_worst_cost_cents:num(el("max-cost").value)},uncertainty:{reserve_per_unit_cents:num(el("unit-reserve").value),fixed_reserve_cents:num(el("fixed-reserve").value)},objective:el("objective").value};}
function fill(p){const a=p.assumptions,c=p.constraints,u=p.uncertainty;const vals=[a.title,a.quantities.join(","),a.unit_cost_cents.join(","),a.batches.join(","),a.fixed_cost_cents,c.min_units,c.max_units,c.max_worst_cost_cents,u.reserve_per_unit_cents,u.fixed_reserve_cents,p.objective];ids.forEach((id,i)=>{el(id).value=String(vals[i]);});}
function render(){
 el("rows").textContent="";el("summary").textContent="";el("receipt-summary").textContent="";
 el("export").disabled=!state.result;el("attach").disabled=!state.result;
 if(!state.result)return;
 const r=state.result;el("summary").textContent=r.selected_id===null?"No feasible scenario.":"Selected scenario "+r.selected_id+"; rank "+r.ranked_feasible_ids.join(", ");
 for(const row of r.scenarios){const tr=document.createElement("tr");for(const v of [row.scenario,row.total_units,row.nominal_cost_cents,row.worst_case_cost_cents,row.feasible?"Feasible":row.reasons.join(", ")]){const td=document.createElement("td");td.textContent=String(v);tr.appendChild(td);}el("rows").appendChild(tr);}
 for(const [kind,summary] of Object.entries(state.summaries)){const h=document.createElement("h3");h.textContent=kind.toUpperCase()+" provided receipt";const dl=document.createElement("dl");for(const [k,v] of Object.entries(summary)){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=k.replaceAll("_"," ");dd.textContent=String(v);dl.append(dt,dd);}el("receipt-summary").append(h,dl);}
}
function invalidate(){state=api.empty();el("session").value="";render();status("Plan edited. Previous results and receipts cleared; run again.");}
ids.forEach(id=>el(id).addEventListener("input",invalidate));
el("run").addEventListener("click",()=>{try{state=api.run(api.edit(api.empty(),read()));render();status("Fresh local calculation complete. Provided receipts are optional and read-only.");}catch(e){state=api.empty();render();status(e.message);}});
el("attach").addEventListener("click",()=>{try{const raw=el("receipt").value;if(raw.length>1048576)throw Error("Receipt too large.");state=api.attach(state,el("receipt-kind").value,JSON.parse(raw));render();status("Provided receipt summary attached; not authenticated or executed.");}catch(e){status(e.message);}});
el("export").addEventListener("click",()=>{try{el("session").value=api.exportSession(state);el("session").focus();el("session").select();status("Canonical JSON prepared. Copy it to save locally.");}catch(e){status(e.message);}});
el("import").addEventListener("click",()=>{try{const candidate=api.importSession(el("session").value);state=candidate;fill(state.plan);render();status("Session validated; local result recomputed, provided receipt summaries restored.");}catch(e){status("Import rejected: "+e.message);}});
render();
})();