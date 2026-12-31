(function(){
"use strict";
const api=globalThis.PocketSessionCompare,b=globalThis.PocketProfiles,el=id=>document.getElementById(id);
let state=api.empty();const status=m=>{el("status").textContent=m;};
function row(id,values){const tr=document.createElement("tr");for(const v of values){const td=document.createElement("td");td.textContent=v===null?"—":String(v);tr.append(td);}el(id).append(tr);}
function summarySide(v){return v===null?"Profile absent":v.feasible?"Feasible; rank "+v.competition_rank:"Infeasible: "+v.reasons.join(", ");}
function render(){
 for(const side of ["before","after"]){const slot=state.slots[side];el(side+"-status").textContent=slot?"Checked exact saved session; plan SHA "+slot.session.plan_sha256:"Not loaded";}
 el("compare").disabled=!state.slots.before||!state.slots.after;el("export").disabled=!state.result;el("attach").disabled=!state.result;
 for(const id of ["summary","profile-rows","scenario-rows","common-rows","audit-summary"])el(id).textContent="";
 if(!state.result)return;const r=state.result;
 const list=v=>v.length?v.join(", "):"none";
 el("summary").textContent="Common feasible before: "+list(r.common_before_ids)+"; after: "+list(r.common_after_ids)+". Before min max cost IDs: "+list(r.before_tied_minimum_sets.least_max_cost_ids)+"; regret IDs: "+list(r.before_tied_minimum_sets.least_max_regret_ids)+". After min max cost IDs: "+list(r.after_tied_minimum_sets.least_max_cost_ids)+"; regret IDs: "+list(r.after_tied_minimum_sets.least_max_regret_ids)+". No decision selected.";
 for(const p of r.profiles){row("profile-rows",[p.profile_id,p.status,p.policy_edits.map(e=>e.field+": "+e.before+" → "+e.after).join("; ")||"none",p.changed_scenarios]);
  for(const z of p.scenario_changes)row("scenario-rows",[p.profile_id,z.scenario,summarySide(z.before),summarySide(z.after),z.before?.worst_cost_cents??null,z.after?.worst_cost_cents??null,z.worst_cost_delta_cents,z.rank_delta]);}
 for(const z of r.common_scenario_changes)row("common-rows",[z.scenario,z.status,z.before?.max_worst_cost_cents??null,z.after?.max_worst_cost_cents??null,z.worst_cost_delta_cents,z.before?.max_regret_cents??null,z.after?.max_regret_cents??null,z.regret_delta_cents]);
 if(state.summary){const dl=document.createElement("dl");for(const [k,v] of Object.entries(state.summary)){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=k.replaceAll("_"," ");dd.textContent=String(v);dl.append(dt,dd);}el("audit-summary").append(dl);}
}
function invalidatePair(){el("pair-json").value="";el("audit-json").value="";}
for(const side of ["before","after"]){
 el(side+"-json").addEventListener("input",()=>{state=api.clearSlot(state,side);invalidatePair();render();status("Saved session text edited; load it again. Prior comparison and audit cleared.");});
 el("load-"+side).addEventListener("click",()=>{try{state=api.importSlot(state,side,el(side+"-json").value);invalidatePair();render();status("Saved "+side+" session checked; compare after both slots loaded.");}catch(e){state=api.clearSlot(state,side);invalidatePair();render();status("Rejected: "+e.message);}});
}
el("compare").addEventListener("click",()=>{try{state=api.compare(state);invalidatePair();render();status("Local pair recomputed. Identical nominal assumptions required; no workbook opened or decision selected.");}catch(e){state={...state,result:null,result_sha256:null,attachment:null,summary:null};invalidatePair();render();status(e.message);}});
el("audit-json").addEventListener("input",()=>{state=api.clearAudit(state);el("pair-json").value="";render();status("Audit edited. Validate exact provided bytes again.");});
el("attach").addEventListener("click",()=>{try{state=api.attachAudit(state,el("audit-json").value);render();status("Provided AQ09 impact matches local comparison and supplied AQ10 receipt digests. Not authenticated.");}catch(e){state=api.clearAudit(state);render();status(e.message);}});
el("export").addEventListener("click",()=>{try{el("pair-json").value=api.exportPair(state);el("pair-json").focus();el("pair-json").select();status("Canonical pair prepared; copy to save locally.");}catch(e){status(e.message);}});
el("import").addEventListener("click",()=>{try{const s=api.importPair(el("pair-json").value);state=s;for(const side of ["before","after"])el(side+"-json").value=state.slots[side].raw;el("audit-json").value=state.attachment?state.attachment.raw:"";render();status("Exact saved session bytes and local result digests checked and recomputed.");}catch(e){status("Import rejected: "+e.message);}});
el("demo").addEventListener("click",()=>{try{
 const a={assumptions:{title:"Synthetic policy comparison",quantities:[2,4],unit_cost_cents:[3,9],batches:[1,3],fixed_cost_cents:5},profiles:[{id:"low",constraints:{min_units:2,max_units:9,max_worst_cost_cents:100},uncertainty:{reserve_per_unit_cents:0,fixed_reserve_cents:0}},{id:"high",constraints:{min_units:4,max_units:12,max_worst_cost_cents:90},uncertainty:{reserve_per_unit_cents:4,fixed_reserve_cents:3}},{id:"strict",constraints:{min_units:6,max_units:12,max_worst_cost_cents:100},uncertainty:{reserve_per_unit_cents:1,fixed_reserve_cents:0}}]};
 const c=JSON.parse(JSON.stringify(a));c.profiles[0].constraints.min_units=4;c.profiles[1].uncertainty.reserve_per_unit_cents=1;
 state=api.empty();for(const [side,p] of [["before",a],["after",c]]){const raw=b.exportSession(b.run(b.edit(b.empty(),p)));el(side+"-json").value=raw;state=api.importSlot(state,side,raw);}state=api.compare(state);invalidatePair();render();status("Synthetic local demo loaded; no external receipt attached.");
 }catch(e){status(e.message);}});
render();
})();