"use strict";
const assert=require("node:assert/strict");
const api=globalThis.PocketMaterials||require("./model.js");
const fixture=globalThis.FIXTURES||require("./fixtures.json");
let methods=0;
function test(name,fn){fn();methods++;console.log("PASS "+name);}
const q=()=>structuredClone(fixture.plan);
function oracle(p){
 const vals=[];
 let id=0;
 for(const quantity of p.assumptions.quantities)for(const unitCost of p.assumptions.unit_cost_cents)for(const batch of p.assumptions.batches){
  id++;const units=quantity*batch,nom=units*unitCost+p.assumptions.fixed_cost_cents;
  const worst=nom+units*p.uncertainty.reserve_per_unit_cents+p.uncertainty.fixed_reserve_cents;
  const reasons=[];if(units<p.constraints.min_units)reasons.push("below_min_units");if(units>p.constraints.max_units)reasons.push("above_max_units");if(worst>p.constraints.max_worst_cost_cents)reasons.push("above_worst_cost_limit");
  vals.push({scenario:id,total_units:units,nominal_cost_cents:nom,worst_case_cost_cents:worst,reasons});
 }
 const key=p.objective==="min_nominal_cost_cents"?"nominal_cost_cents":"worst_case_cost_cents";
 return {rows:vals,ranked:vals.filter(v=>v.reasons.length===0).sort((a,b)=>a[key]-b[key]||a.scenario-b.scenario).map(v=>v.scenario)};
}
function check(p,result){
 const o=oracle(p);assert.deepEqual(result.scenarios.map(r=>({scenario:r.scenario,total_units:r.total_units,nominal_cost_cents:r.nominal_cost_cents,worst_case_cost_cents:r.worst_case_cost_cents,reasons:r.reasons})),o.rows);assert.deepEqual(result.ranked_feasible_ids,o.ranked);assert.equal(result.selected_id,o.ranked[0]??null);
}
test("actual AQ10 fixture parity",()=>{
 const s=api.run(api.edit(api.empty(),q()));check(q(),s.result);
 assert.deepEqual(s.result,fixture.aq10.decision);const a=api.attach(s,"aq10",fixture.aq10);
 assert.equal(a.summaries.aq10.status,"provided_decision_matches_local");assert.equal(a.summaries.aq10.scenarios,8);
});
test("typed independent audit summaries",()=>{
 let s=api.run(api.edit(api.empty(),q()));s=api.attach(s,"aq09",fixture.aq09);s=api.attach(s,"aq11",fixture.aq11);
 assert.equal(s.summaries.aq09.changed_cache_cells,16);assert.equal(s.summaries.aq09.scope,"separate_provided_receipt");
 assert.equal(s.summaries.aq11.baseline_status,"review_required");assert.equal(s.summaries.aq11.hypotheticals,2);
 assert.equal(s.summaries.aq11.applied,0);
});
test("stale invalidation and refusal",()=>{
 let s=api.run(api.edit(api.empty(),q()));s=api.attach(s,"aq10",fixture.aq10);
 let changed=q();changed.assumptions.fixed_cost_cents+=1;let e=api.edit(s,changed);assert.equal(e.result,null);assert.deepEqual(e.summaries,{});assert.throws(()=>api.exportSession(e));
 e=api.run(e);assert.throws(()=>api.attach(e,"aq10",fixture.aq10));assert.throws(()=>api.attach(api.empty(),"aq09",fixture.aq09));
});
test("canonical round trip validates and recomputes",()=>{
 let s=api.run(api.edit(api.empty(),q()));s=api.attach(s,"aq09",fixture.aq09);s=api.attach(s,"aq11",fixture.aq11);s=api.attach(s,"aq10",fixture.aq10);
 const raw=api.exportSession(s);let t=api.importSession(raw);
 assert.equal(api.exportSession(t),raw);assert.deepEqual(t.result,s.result);assert.deepEqual(t.summaries,s.summaries);
 assert.throws(()=>api.importSession(raw.replace('"schema":','"schema":"bad","schema":')));assert.throws(()=>api.importSession(" "+raw));
});
test("refusals and bound",()=>{
 let p=q();p.assumptions.quantities=Array.from({length:7},(_,i)=>i+1);p.assumptions.unit_cost_cents=[1,2];p.assumptions.batches=[1,2];check(p,api.run(api.edit(api.empty(),p)).result);
 p.assumptions.quantities.push(8);assert.throws(()=>api.edit(api.empty(),p));
 p=q();p.uncertainty.reserve_per_unit_cents=-1;assert.throws(()=>api.edit(api.empty(),p));
 p=q();p.assumptions.quantities=[100000];p.assumptions.unit_cost_cents=[10000000];p.assumptions.batches=[1000];assert.throws(()=>api.run(api.edit(api.empty(),p)));
 let s=api.run(api.edit(api.empty(),q()));let a=structuredClone(fixture.aq09);a.recalculation_executed=true;assert.throws(()=>api.attach(s,"aq09",a));a=structuredClone(fixture.aq11);a.scenarios[0].applied=true;assert.throws(()=>api.attach(s,"aq11",a));assert.throws(()=>api.attach(s,"unknown",{}));
});
test("seeded independent local arithmetic",()=>{
 let seed=117;
 const rnd=n=>{seed=(seed*1664525+1013904223)>>>0;return seed%n;};
 for(let i=0;i<30;i++){const p=q();p.assumptions.quantities=[1+rnd(5),6+rnd(5)];p.assumptions.unit_cost_cents=[rnd(5),5+rnd(5)];p.assumptions.batches=[1,2];p.assumptions.fixed_cost_cents=rnd(10);p.constraints.max_worst_cost_cents=rnd(200);p.uncertainty.reserve_per_unit_cents=rnd(10);p.objective=i%2?"min_nominal_cost_cents":"min_worst_case_cost_cents";check(p,api.run(api.edit(api.empty(),p)).result);}
});
console.log("methods="+methods+" seeded_arithmetic_cases=30");
