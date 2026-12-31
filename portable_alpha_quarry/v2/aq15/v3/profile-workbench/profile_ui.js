(function(){
"use strict";
const api=globalThis.PocketProfiles,el=id=>document.getElementById(id);
let state=api.empty(),serial=0;const fields=["title","quantities","costs","batches","fixed"];
const status=m=>{el("status").textContent=m;};
function number(v){if(!/^(0|[1-9][0-9]*)$/.test(v))throw Error("Use nonnegative whole integers.");return Number(v);}
function numbers(v){return v.split(",").map(x=>number(x.trim()));}
function invalidate(){state=api.empty();el("session").value="";el("receipt").value="";render();status("Edited plan; local results and attached receipt cleared. Run again.");}
function rows(){return Array.from(el("profiles").querySelectorAll("fieldset.profile"));}
function updateButtons(){const rs=rows();el("add").disabled=rs.length>=8;for(const r of rs)r.querySelector("button.remove").disabled=rs.length<=2;}
function profileInput(seed,focus=false){
 const n=++serial,box=document.createElement("fieldset");box.className="profile";
 const legend=document.createElement("legend");legend.textContent="Explicit profile";box.append(legend);
 const grid=document.createElement("div");grid.className="grid";box.append(grid);
 const vals=[["id","Profile ID",seed.id],["min","Minimum units",seed.constraints.min_units],["max","Maximum units",seed.constraints.max_units],["cap","Worst cents ceiling",seed.constraints.max_worst_cost_cents],["reserve","Reserve per unit cents",seed.uncertainty.reserve_per_unit_cents],["fixed","Fixed reserve cents",seed.uncertainty.fixed_reserve_cents]];
 for(const [key,title,val] of vals){
  const label=document.createElement("label"),input=document.createElement("input");input.id="profile-"+n+"-"+key;input.dataset.key=key;input.value=String(val);if(key!=="id")input.inputMode="numeric";
  label.htmlFor=input.id;label.textContent=title;label.append(input);grid.append(label);input.addEventListener("input",invalidate);
 }
 const remove=document.createElement("button");remove.type="button";remove.className="remove";remove.textContent="Remove profile";remove.addEventListener("click",()=>{if(rows().length>2){box.remove();updateButtons();invalidate();el("add").focus();}});box.append(remove);el("profiles").append(box);updateButtons();if(focus)grid.querySelector("input").focus();
}
function read(){
 const profiles=rows().map(r=>{const get=k=>r.querySelector("[data-key='"+k+"']").value;return {id:get("id"),constraints:{min_units:number(get("min")),max_units:number(get("max")),max_worst_cost_cents:number(get("cap"))},uncertainty:{reserve_per_unit_cents:number(get("reserve")),fixed_reserve_cents:number(get("fixed"))}};});
 return {assumptions:{title:el("title").value,quantities:numbers(el("quantities").value),unit_cost_cents:numbers(el("costs").value),batches:numbers(el("batches").value),fixed_cost_cents:number(el("fixed").value)},profiles};
}
function fill(p){
 const a=p.assumptions;[a.title,a.quantities.join(","),a.unit_cost_cents.join(","),a.batches.join(","),a.fixed_cost_cents].forEach((v,i)=>{el(fields[i]).value=String(v);});
 el("profiles").textContent="";p.profiles.forEach(x=>profileInput(x));updateButtons();
}
function tableRow(target,values){const tr=document.createElement("tr");for(const v of values){const td=document.createElement("td");td.textContent=v===null?"—":String(v);tr.append(td);}el(target).append(tr);}
function render(){
 for(const id of ["common-rows","profile-rows","scenario-rows","summary","receipt-summary"])el(id).textContent="";
 el("export").disabled=!state.result;el("attach").disabled=!state.result;
 if(!state.result)return;
 const r=state.result,c=r.comparison;
 el("summary").textContent=(c.status==="no_common_feasible"?"No scenario feasible under every profile.":"Common feasible IDs: "+c.common_feasible_ids.join(", ")+". Minimum maximum cost IDs: "+c.least_max_cost_ids.join(", ")+". Minimum maximum regret IDs: "+c.least_max_regret_ids.join(", ")+".")+(r.empty_profile_ids.length?" Empty individual profiles: "+r.empty_profile_ids.join(", ")+".":" No individually empty profile.")+" No decision selected.";
 for(const row of c.common_scenarios)tableRow("common-rows",[row.scenario,row.max_worst_cost_cents,row.max_regret_cents,row.max_worst_cost_profile_ids.join(", "),row.max_regret_profile_ids.join(", ")]);
 for(const p of r.profiles){
  tableRow("profile-rows",[p.id,p.feasible_ids.length?p.feasible_ids.join(", "):"none",p.profile_best_worst_cost_cents,p.profile_best_ids.join(", ")||"none"]);
  for(const v of p.scenario_results)tableRow("scenario-rows",[p.id,v.scenario,v.worst_case_cost_cents,v.feasible?"Feasible":v.reasons.join(", ")]);
 }
 if(state.summary){const dl=document.createElement("dl");for(const [k,v] of Object.entries(state.summary)){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=k.replaceAll("_"," ");dd.textContent=String(v);dl.append(dt,dd);}el("receipt-summary").append(dl);}
}
fields.forEach(id=>el(id).addEventListener("input",invalidate));
el("add").addEventListener("click",()=>{if(rows().length<8){invalidate();profileInput({id:"profile"+(serial+1),constraints:{min_units:0,max_units:100,max_worst_cost_cents:1000},uncertainty:{reserve_per_unit_cents:0,fixed_reserve_cents:0}},true);}});
el("run").addEventListener("click",()=>{try{state=api.run(api.edit(api.empty(),read()));el("session").value="";el("receipt").value="";render();status("Fresh local profile comparison. No decision selected.");}catch(e){state=api.empty();render();status(e.message);}});
el("receipt").addEventListener("input",()=>{state=api.clearReceipt(state);el("session").value="";render();status("Receipt text edited; attach again to validate exact supplied bytes.");});
el("attach").addEventListener("click",()=>{try{state=api.attach(state,el("receipt").value);render();status("Provided arithmetic matches current local result; source and workbook not authenticated.");}catch(e){state=api.clearReceipt(state);render();status(e.message);}});
el("export").addEventListener("click",()=>{try{el("session").value=api.exportSession(state);el("session").focus();el("session").select();status("Canonical session with checked plan, result and optional receipt-byte digests prepared.");}catch(e){status(e.message);}});
el("import").addEventListener("click",()=>{try{const candidate=api.importSession(el("session").value);state=candidate;fill(state.plan);el("receipt").value=state.attachment?state.attachment.raw:"";render();status("Session digests checked, local results recomputed, receipt bytes restored if present.");}catch(e){status("Import rejected: "+e.message);}});
fill({assumptions:{title:"Synthetic profiles",quantities:[2,4],unit_cost_cents:[3,9],batches:[1,3],fixed_cost_cents:5},profiles:[{id:"low",constraints:{min_units:2,max_units:9,max_worst_cost_cents:100},uncertainty:{reserve_per_unit_cents:0,fixed_reserve_cents:0}},{id:"high",constraints:{min_units:4,max_units:12,max_worst_cost_cents:90},uncertainty:{reserve_per_unit_cents:4,fixed_reserve_cents:3}},{id:"strict",constraints:{min_units:6,max_units:12,max_worst_cost_cents:100},uncertainty:{reserve_per_unit_cents:1,fixed_reserve_cents:0}}]});render();
})();