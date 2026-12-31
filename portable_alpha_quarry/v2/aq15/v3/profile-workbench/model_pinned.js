/* AQ15 V3-A fixed local materials workbench, dependency-free. */
(function(){
"use strict";
const MAX=1048576,component=999999999999,total=999999999999999;
const ok=(v,msg="Invalid input")=>{if(!v)throw Error(msg);};
const plain=x=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&[Object.prototype,null].includes(Object.getPrototypeOf(x));
const shape=(x,keys)=>ok(plain(x)&&Object.keys(x).sort().join("|")===keys.slice().sort().join("|"));
const integer=(x,lo,hi)=>ok(Number.isSafeInteger(x)&&x>=lo&&x<=hi);
const array=(x,max)=>ok(Array.isArray(x)&&x.length<=max);
const hex=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
function canonical(x,depth=0){
 ok(depth<=25,"JSON depth limit");
 if(x===null||typeof x==="string"||typeof x==="boolean")return JSON.stringify(x);
 if(typeof x==="number"){ok(Number.isSafeInteger(x));return JSON.stringify(x);}
 if(Array.isArray(x)){ok(x.length<=8192);return "["+x.map(v=>canonical(v,depth+1)).join(",")+"]";}
 ok(plain(x));const keys=Object.keys(x).sort();ok(keys.length<=8192&&!keys.some(k=>["__proto__","constructor","prototype"].includes(k)));
 return "{"+keys.map(k=>JSON.stringify(k)+":"+canonical(x[k],depth+1)).join(",")+"}";
}
function copy(x){const s=canonical(x);ok(s.length<=MAX,"JSON limit");return JSON.parse(s);}
function validate(q){
 shape(q,["assumptions","constraints","uncertainty","objective"]);const a=q.assumptions,c=q.constraints,u=q.uncertainty;
 shape(a,["title","quantities","unit_cost_cents","batches","fixed_cost_cents"]);
 ok(typeof a.title==="string"&&a.title.length>=1&&a.title.length<=100&&a.title.trim()===a.title&&!/[\p{C}\p{Zl}\p{Zp}]/u.test(a.title));
 for(const [k,lo,hi] of [["quantities",1,100000],["unit_cost_cents",0,10000000],["batches",1,1000]]){
  array(a[k],30);ok(a[k].length>=1&&new Set(a[k]).size===a[k].length);a[k].forEach(x=>integer(x,lo,hi));
 }
 integer(a.fixed_cost_cents,0,100000000);
 const n=a.quantities.length*a.unit_cost_cents.length*a.batches.length;
 ok(15+a.quantities.length+a.unit_cost_cents.length+a.batches.length+8*n<=256,"Whole-workbook audit bound (256 cells)");
 shape(c,["min_units","max_units","max_worst_cost_cents"]);integer(c.min_units,0,100000000);integer(c.max_units,0,100000000);ok(c.min_units<=c.max_units);integer(c.max_worst_cost_cents,0,total);
 shape(u,["reserve_per_unit_cents","fixed_reserve_cents"]);integer(u.reserve_per_unit_cents,0,10000000);integer(u.fixed_reserve_cents,0,100000000);
 ok(["min_nominal_cost_cents","min_worst_case_cost_cents"].includes(q.objective));
 return copy(q);
}
function calculate(p){
 p=validate(p);const a=p.assumptions,c=p.constraints,u=p.uncertainty;let id=0;const rows=[];
 for(const quantity of a.quantities)for(const cost of a.unit_cost_cents)for(const batches of a.batches){
  const units=quantity*batches,variable=units*cost,reserve=units*u.reserve_per_unit_cents;
  const nominal=a.fixed_cost_cents+variable,worst=nominal+reserve+u.fixed_reserve_cents;
  ok(Math.max(variable,reserve,a.fixed_cost_cents,u.fixed_reserve_cents)<=component&&worst<=total,"Control amount bound");
  const reasons=[];if(units<c.min_units)reasons.push("below_min_units");if(units>c.max_units)reasons.push("above_max_units");if(worst>c.max_worst_cost_cents)reasons.push("above_worst_cost_limit");
  rows.push({scenario:++id,quantity_per_batch:quantity,unit_cost_cents:cost,batches,total_units:units,nominal_cost_cents:nominal,reserve_per_unit_total_cents:reserve,fixed_reserve_cents:u.fixed_reserve_cents,worst_case_cost_cents:worst,feasible:!reasons.length,reasons});
 }
 const k=p.objective==="min_nominal_cost_cents"?"nominal_cost_cents":"worst_case_cost_cents";
 const ranked=rows.filter(r=>r.feasible).sort((a,b)=>a[k]-b[k]||a.scenario-b.scenario).map(r=>r.scenario);
 return {scenarios:rows,ranked_feasible_ids:ranked,selected_id:ranked[0]??null,tie_break:"generated scenario ID ascending"};
}
function empty(){return {plan:null,result:null,receipts:{},summaries:{}};}
function edit(state,plan){return {...empty(),plan:validate(plan)};}
function run(state){ok(state.plan);return {...empty(),plan:copy(state.plan),result:calculate(state.plan)};}
function aq10(receipt,state){
 ok(receipt.schema==="aq10.materials-decision.v3");
 const p={assumptions:receipt.assumptions,constraints:receipt.constraints,uncertainty:receipt.uncertainty,objective:receipt.objective};
 ok(canonical(validate(p))===canonical(state.plan),"Provided AQ10 plan differs");
 ok(canonical(receipt.decision)===canonical(state.result),"Provided AQ10 ranking differs");
 const w=receipt.workbook_reconciliation,d=receipt.dependency_audit,c=receipt.control_reconciliation,n=state.result.scenarios.length;
 ok(plain(w)&&w.status==="matched_generated_template"&&hex(w.workbook_sha256)&&w.scenario_count===n&&w.formula_cells_checked===7*n&&w.cached_cells_checked===7*n&&w.recalculation_executed===false&&w.source_assumptions_exact===true);
 ok(plain(d)&&d.verdict==="clear"&&d.formulas===7*n&&d.edges===10*n&&plain(c)&&c.status==="pass"&&c.failed_groups===0);
 return {status:"provided_decision_matches_local",scenarios:n,reported_workbook_sha256:w.workbook_sha256,reported_formula_cells:7*n,reported_edges:10*n,scope:"local_arithmetic_matches_provided_receipt_not_workbook_verified"};
}
function aq09(o){
 ok(o.schema==="aq09-template-edition-result-v1"&&o.scope==="synthetic_generated_template_static_only"&&o.coordinate_identity_only===true&&o.recalculation_executed===false);
 for(const w of [o.before,o.after]){ok(plain(w)&&hex(w.workbook_sha256)&&w.source_and_caches_reconciled===true);integer(w.explicit_cells,1,256);integer(w.scenario_count,1,30);ok(w.formulas===7*w.scenario_count&&w.cache_values_checked===w.formulas&&w.edges===10*w.scenario_count);}
 array(o.common_cache_changes,256);array(o.assumption_edits,256);array(o.edges_added,8192);array(o.edges_removed,8192);
 ok(o.common_cache_changes.every(v=>plain(v)&&typeof v.cell==="string"&&/^scenarios![B-H][1-9][0-9]{0,2}$/.test(v.cell)&&Number.isSafeInteger(v.before)&&Number.isSafeInteger(v.after)&&v.before!==v.after));
 ok(new Set(o.common_cache_changes.map(v=>v.cell)).size===o.common_cache_changes.length);
 ok(typeof o.cache_changes_within_impact==="boolean"&&typeof o.grid_shape_changed==="boolean");
 return {scope:"separate_provided_receipt",before_reported_sha256:o.before.workbook_sha256,after_reported_sha256:o.after.workbook_sha256,changed_cache_cells:o.common_cache_changes.length,assumption_edits:o.assumption_edits.length,edges_added:o.edges_added.length,edges_removed:o.edges_removed.length,reported_changes_within_impact:o.cache_changes_within_impact,grid_shape_changed:o.grid_shape_changed};
}
function aq11(o){
 ok(o.schema==="aq11.exception-dossier.v1"&&hex(o.baseline_sha256)&&plain(o.baseline));
 const statuses=["balanced","review_required"];
 function report(r){ok(plain(r)&&statuses.includes(r.status)&&r.meaning==="synthetic_read_only_reconciliation_not_accounting_action"&&plain(r.controls)&&["pass","fail"].includes(r.controls.status)&&plain(r.identity)&&["pass","review_required","fail"].includes(r.identity.status));array(r.identity.rows,512);return r.identity.rows.filter(v=>v.status==="mismatch").length;}
 let mismatches=report(o.baseline);array(o.scenarios,32);const ids=new Set();
 for(const s of o.scenarios){ok(plain(s)&&s.applied===false&&typeof s.id==="string"&&s.id.length<=64&&!ids.has(s.id)&&hex(s.hypothetical_sha256));ids.add(s.id);report(s.report);}
 return {scope:"separate_provided_receipt",baseline_reported_sha256:o.baseline_sha256,baseline_status:o.baseline.status,baseline_row_mismatches:mismatches,hypotheticals:o.scenarios.length,applied:0};
}
function attach(state,kind,data){
 ok(state.result&&state.plan,"Run local plan first");
 ok(["aq10","aq09","aq11"].includes(kind),"Unknown fixed receipt");
 const receipt=copy(data);ok(plain(receipt));
 const summary=kind==="aq10"?aq10(receipt,state):kind==="aq09"?aq09(receipt):aq11(receipt);
 return {...state,receipts:{...state.receipts,[kind]:receipt},summaries:{...state.summaries,[kind]:summary}};
}
function exportSession(state){ok(state.result&&state.plan,"Run local plan first");return canonical(copy({schema:"aq15.materials-session.v3",plan:state.plan,receipts:state.receipts}));}
function importSession(raw){
 ok(typeof raw==="string"&&raw.length<=MAX,"Session limit");const q=JSON.parse(raw);shape(q,["schema","plan","receipts"]);ok(q.schema==="aq15.materials-session.v3"&&canonical(q)===raw,"Canonical session required");ok(plain(q.receipts));
 let state=run(edit(empty(),q.plan));for(const k of Object.keys(q.receipts))state=attach(state,k,q.receipts[k]);return state;
}
const api=Object.freeze({empty,edit,run,attach,exportSession,importSession,canonical});
globalThis.PocketMaterials=api;if(typeof module!=="undefined")module.exports=api;
})();
