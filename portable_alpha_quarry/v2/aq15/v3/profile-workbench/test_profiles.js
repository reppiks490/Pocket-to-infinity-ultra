"use strict";
const assert=require("node:assert/strict"),crypto=require("node:crypto");
const api=globalThis.PocketProfiles||require("./profile_model.js");
const f=globalThis.PROFILE_FIXTURES||require("./profile-fixtures.json");
let methods=0;
function test(name,fn){fn();methods++;console.log("PASS "+name);}
const cp=x=>structuredClone(x),q=()=>cp(f.plan);
const sha=x=>crypto.createHash("sha256").update(x,"utf8").digest("hex");
function oracle(p){
 const a=p.assumptions;let id=0;const rows=[];
 for(const qty of a.quantities)for(const c of a.unit_cost_cents)for(const b of a.batches){
  const units=qty*b;rows.push({scenario:++id,qty,c,b,units,nominal:a.fixed_cost_cents+units*c});
 }
 const profiles=p.profiles.map(profile=>{
  const c=profile.constraints,u=profile.uncertainty;
  const w=rows.map(r=>{let worst=r.nominal+r.units*u.reserve_per_unit_cents+u.fixed_reserve_cents;
   const reasons=[];if(r.units<c.min_units)reasons.push("below_min_units");if(r.units>c.max_units)reasons.push("above_max_units");if(worst>c.max_worst_cost_cents)reasons.push("above_worst_cost_limit");return {scenario:r.scenario,worst,reasons};});
  const feasible=w.filter(x=>x.reasons.length===0),best=feasible.length?Math.min(...feasible.map(x=>x.worst)):null;
  return {id:profile.id,rows:w,feasible:feasible.map(x=>x.scenario),best,ties:feasible.filter(x=>x.worst===best).map(x=>x.scenario)};
 }).sort((x,y)=>x.id.localeCompare(y.id));
 const common=rows.filter(r=>profiles.every(p=>p.feasible.includes(r.scenario))).map(r=>r.scenario);
 return {profiles,common,summary:common.map(i=>[i,Math.max(...profiles.map(p=>p.rows[i-1].worst)),Math.max(...profiles.map(p=>p.rows[i-1].worst-p.best))])};
}
function check(p,s){
 const o=oracle(p),r=s.result;
 assert.deepEqual(r.comparison.common_feasible_ids,o.common);
 assert.deepEqual(r.comparison.common_scenarios.map(x=>[x.scenario,x.max_worst_cost_cents,x.max_regret_cents]),o.summary);
 assert.deepEqual(r.empty_profile_ids,o.profiles.filter(x=>!x.feasible.length).map(x=>x.id));
 for(const a of r.profiles){const b=o.profiles.find(x=>x.id===a.id);assert.deepEqual(a.feasible_ids,b.feasible);assert.equal(a.profile_best_worst_cost_cents,b.best);assert.deepEqual(a.profile_best_ids,b.ties);assert.deepEqual(a.scenario_results.map(x=>[x.scenario,x.worst_case_cost_cents,x.reasons]),b.rows.map(x=>[x.scenario,x.worst,x.reasons]));}
 const costs=o.summary.map(x=>x[1]),regrets=o.summary.map(x=>x[2]);
 assert.deepEqual(r.comparison.least_max_cost_ids,o.summary.filter(x=>x[1]===Math.min(...costs)).map(x=>x[0]));
 assert.deepEqual(r.comparison.least_max_regret_ids,o.summary.filter(x=>x[2]===Math.min(...regrets)).map(x=>x[0]));assert.equal(r.comparison.selected_id,null);
}
test("actual pinned AQ10 V3-B parity",()=>{let p=q(),s=api.run(api.edit(api.empty(),p));check(p,s);const receipt=JSON.parse(f.receiptRaw);assert.deepEqual(s.result.comparison,receipt.comparison);assert.deepEqual(s.result.scenario_identities,receipt.scenario_identities);s=api.attach(s,f.receiptRaw);assert.equal(s.attachment.sha256,sha(f.receiptRaw));assert.equal(s.summary.status,"provided_profile_arithmetic_matches");});
test("empty intersection versus empty individual",()=>{let p=q();p.profiles[0].constraints.max_units=2;let s=api.run(api.edit(api.empty(),p));check(p,s);assert.deepEqual(s.result.empty_profile_ids,[]);assert.equal(s.result.comparison.status,"no_common_feasible");s=api.attach(s,f.emptyReceiptRaw);assert.equal(s.summary.status,"provided_profile_arithmetic_matches");p.profiles[1].constraints.max_worst_cost_cents=0;s=api.run(api.edit(api.empty(),p));check(p,s);assert.deepEqual(s.result.empty_profile_ids,["high"]);});
test("all tied minima no choice",()=>{let p=q();p.assumptions.quantities=[2,4];p.assumptions.batches=[1,2];p.assumptions.unit_cost_cents=[3];p.profiles=p.profiles.slice(0,2);p.profiles.forEach(x=>{x.constraints.min_units=4;x.constraints.max_units=4;x.constraints.max_worst_cost_cents=100;});let s=api.run(api.edit(api.empty(),p));check(p,s);assert.deepEqual(s.result.comparison.least_max_regret_ids,[2,3]);});
test("success roundtrip bytes and stale invalidation",()=>{let s=api.attach(api.run(api.edit(api.empty(),q())),f.receiptRaw);const raw=api.exportSession(s);const out=api.importSession(raw);assert.equal(api.exportSession(out),raw);assert.equal(out.attachment.raw,f.receiptRaw);assert.equal(out.attachment.sha256,sha(f.receiptRaw));assert.equal(api.clearReceipt(out).attachment,null);assert.deepEqual(api.clearReceipt(out).result,out.result);assert.equal(out.plan_sha256,sha(api.canonical(out.plan)));let p=q();p.profiles[0].uncertainty.reserve_per_unit_cents++;let edited=api.edit(s,p);assert.equal(edited.result,null);assert.equal(edited.attachment,null);assert.throws(()=>api.exportSession(edited));edited=api.run(edited);assert.throws(()=>api.attach(edited,f.receiptRaw));});
test("tamper refusals and exact SHA",()=>{assert.equal(api.sha256("abc"),sha("abc"));assert.equal(api.sha256(""),sha(""));assert.equal(api.sha256("é 🌱"),sha("é 🌱"));let s=api.attach(api.run(api.edit(api.empty(),q())),f.receiptRaw);let raw=api.exportSession(s);let changed=JSON.parse(raw);changed.attachment.raw+=" ";assert.throws(()=>api.importSession(api.canonical(changed)));changed=JSON.parse(raw);changed.plan_sha256="0".repeat(64);assert.throws(()=>api.importSession(api.canonical(changed)));assert.throws(()=>api.importSession(" "+raw));let r=JSON.parse(f.receiptRaw);r.comparison.common_scenarios[0].max_regret_cents++;assert.throws(()=>api.attach(s,JSON.stringify(r)));r=JSON.parse(f.receiptRaw);r.profiles[0].workbook_reconciliation.recalculation_executed=true;assert.throws(()=>api.attach(s,JSON.stringify(r)));});
test("bounds and 30 independent profile matrices",()=>{let p=q();p.assumptions.quantities=Array.from({length:7},(_,i)=>i+1);p.assumptions.unit_cost_cents=[1,2];p.assumptions.batches=[1,2];p.profiles=Array.from({length:8},(_,i)=>({id:"p"+i,constraints:{min_units:1,max_units:100,max_worst_cost_cents:1000},uncertainty:{reserve_per_unit_cents:i,fixed_reserve_cents:0}}));check(p,api.run(api.edit(api.empty(),p)));p.profiles.push(cp(p.profiles[0]));assert.throws(()=>api.edit(api.empty(),p));p=q();p.profiles=p.profiles.slice(0,1);assert.throws(()=>api.edit(api.empty(),p));p=q();p.profiles[1].id=p.profiles[0].id;assert.throws(()=>api.edit(api.empty(),p));p=q();p.profiles[0].uncertainty.reserve_per_unit_cents=-1;assert.throws(()=>api.edit(api.empty(),p));let seed=754;const rnd=n=>{seed=(seed*1664525+1013904223)>>>0;return seed%n;};for(let i=0;i<30;i++){p=q();p.assumptions.quantities=[1+rnd(4),5+rnd(4)];p.assumptions.unit_cost_cents=[rnd(5),5+rnd(5)];p.assumptions.batches=[1,2];for(const r of p.profiles){r.constraints.min_units=rnd(9);r.constraints.max_units=9+rnd(12);r.constraints.max_worst_cost_cents=rnd(180);r.uncertainty.reserve_per_unit_cents=rnd(10);}check(p,api.run(api.edit(api.empty(),p)));}});
console.log("methods="+methods+" seeded_profile_cases=30");