"use strict";
const assert=require("node:assert/strict"),crypto=require("node:crypto");
const b=globalThis.PocketProfiles||require("./profile_model_pinned.js"),api=globalThis.PocketSessionCompare||require("./comparison_model.js");
const f=globalThis.SESSION_FIXTURES||require("./session-fixtures.json");
const cp=x=>structuredClone(x),sha=x=>crypto.createHash("sha256").update(x,"utf8").digest("hex");let methods=0;
function test(name,fn){fn();methods++;console.log("PASS "+name);}
function session(p,receipt=null){let s=b.run(b.edit(b.empty(),p));if(receipt!==null)s=b.attach(s,receipt);return b.exportSession(s);}
function pair(a=f.before,c=f.after,receipts=false){let s=api.empty();s=api.importSlot(s,"before",session(a,receipts?f.beforeReceipt:null));s=api.importSlot(s,"after",session(c,receipts?f.afterReceipt:null));return api.compare(s);}
function oracle(p){
 const a=p.assumptions;const profiles={};
 for(const prof of p.profiles){const u=prof.uncertainty,c=prof.constraints,rows=[];let id=0;
  for(const qty of a.quantities)for(const cost of a.unit_cost_cents)for(const batch of a.batches){
   const units=qty*batch,worst=a.fixed_cost_cents+units*(cost+u.reserve_per_unit_cents)+u.fixed_reserve_cents,reasons=[];
   if(units<c.min_units)reasons.push("below_min_units");if(units>c.max_units)reasons.push("above_max_units");if(worst>c.max_worst_cost_cents)reasons.push("above_worst_cost_limit");
   rows.push({scenario:++id,worst_cost_cents:worst,reserve_per_unit_total_cents:units*u.reserve_per_unit_cents,fixed_reserve_cents:u.fixed_reserve_cents,feasible:!reasons.length,reasons});
  }const feasible=rows.filter(r=>r.feasible);for(const r of rows)r.competition_rank=r.feasible?1+feasible.filter(x=>x.worst_cost_cents<r.worst_cost_cents).length:null;profiles[prof.id]=rows;
 }
 const vals=Object.values(profiles),common=vals[0].filter(r=>vals.every(v=>v[r.scenario-1].feasible)).map(r=>r.scenario);
 const commonRows=Object.fromEntries(common.map(i=>[i,{max_worst_cost_cents:Math.max(...vals.map(v=>v[i-1].worst_cost_cents)),max_regret_cents:Math.max(...vals.map(v=>v[i-1].worst_cost_cents-Math.min(...v.filter(x=>x.feasible).map(x=>x.worst_cost_cents))))}]));
 return {profiles,common,commonRows};
}
function check(a,c,s){const x=oracle(a),y=oracle(c),r=s.result;
 assert.deepEqual(r.common_before_ids,x.common);assert.deepEqual(r.common_after_ids,y.common);assert.equal(r.selected_id,null);
 for(const p of r.profiles){for(const z of p.scenario_changes){const i=z.scenario-1;
  const old=x.profiles[p.profile_id]?.[i]??null,now=y.profiles[p.profile_id]?.[i]??null;
  function strip(v){if(v===null)return null;const {scenario,...rest}=v;return rest;}
  assert.deepEqual(z.before,strip(old));assert.deepEqual(z.after,strip(now));
  assert.equal(z.worst_cost_delta_cents,old&&now?now.worst_cost_cents-old.worst_cost_cents:null);
 }}
 for(const z of r.common_scenario_changes){const old=x.commonRows[z.scenario]??null,now=y.commonRows[z.scenario]??null;assert.deepEqual(z.before,old);assert.deepEqual(z.after,now);assert.equal(z.regret_delta_cents,old&&now?now.max_regret_cents-old.max_regret_cents:null);}
}
test("actual AQ09 C supplied parity and exact B sessions",()=>{let s=pair(f.before,f.after,true);check(f.before,f.after,s);s=api.attachAudit(s,f.auditRaw);assert.equal(s.attachment.sha256,sha(f.auditRaw));assert.equal(s.summary.status,"provided_policy_impact_matches_local");assert.deepEqual(s.result.common_before_ids,[2,4]);assert.deepEqual(s.result.common_after_ids,[2,4,5,7]);});
test("canonical pair session exact roundtrip",()=>{let s=api.attachAudit(pair(f.before,f.after,true),f.auditRaw),raw=api.exportPair(s);let t=api.importPair(raw);assert.equal(api.exportPair(t),raw);assert.deepEqual(t.result,s.result);assert.equal(t.attachment.raw,f.auditRaw);assert.equal(t.result_sha256,sha(api.canonical(t.result)));});
test("stale invalidation and no fabricated audit",()=>{let s=api.attachAudit(pair(f.before,f.after,true),f.auditRaw);s=api.clearSlot(s,"after");assert.equal(s.result,null);assert.equal(s.attachment,null);assert.throws(()=>api.exportPair(s));s=api.importSlot(s,"after",session(f.after));s=api.compare(s);assert.throws(()=>api.attachAudit(s,f.auditRaw));assert.equal(s.result.selected_id,null);});
test("tamper and grid refusals",()=>{let s=api.attachAudit(pair(f.before,f.after,true),f.auditRaw);let raw=api.exportPair(s),x=JSON.parse(raw);x.attachment.raw+=" ";assert.throws(()=>api.importPair(api.canonical(x)));x=JSON.parse(raw);x.slots.before.sha256="0".repeat(64);assert.throws(()=>api.importPair(api.canonical(x)));x=JSON.parse(raw);x.result_sha256="0".repeat(64);assert.throws(()=>api.importPair(api.canonical(x)));assert.throws(()=>api.importPair(" "+raw));let r=JSON.parse(f.auditRaw);r.profiles[0].scenario_changes[0].worst_cost_delta_cents+=1;assert.throws(()=>api.attachAudit(s,JSON.stringify(r)));r=JSON.parse(f.auditRaw);r.before_receipt_sha256="0".repeat(64);assert.throws(()=>api.attachAudit(s,JSON.stringify(r)));let c=cp(f.after);c.assumptions.quantities.reverse();assert.throws(()=>pair(f.before,c));});
test("ties and empty intersections",()=>{let a=cp(f.before);a.assumptions.quantities=[2,4];a.assumptions.unit_cost_cents=[3];a.assumptions.batches=[1,2];a.profiles=a.profiles.slice(0,2);for(const p of a.profiles){p.constraints.min_units=4;p.constraints.max_units=4;p.constraints.max_worst_cost_cents=100;}let c=cp(a);c.profiles[0].constraints.min_units=9;c.profiles[0].constraints.max_units=10;let s=pair(a,c);check(a,c,s);assert.deepEqual(s.result.before_tied_minimum_sets.least_max_regret_ids,[2,3]);assert.deepEqual(s.result.common_after_ids,[]);});
test("bound and independent seeded impact",()=>{let a=cp(f.before);a.assumptions.quantities=Array.from({length:7},(_,i)=>i+1);a.assumptions.unit_cost_cents=[1,2];a.assumptions.batches=[1,2];a.profiles=Array.from({length:8},(_,i)=>({id:"p"+i,constraints:{min_units:1,max_units:100,max_worst_cost_cents:1000},uncertainty:{reserve_per_unit_cents:i,fixed_reserve_cents:0}}));let c=cp(a);c.profiles[0].uncertainty.reserve_per_unit_cents=11;check(a,c,pair(a,c));let seed=150915;const rnd=n=>{seed=(seed*1664525+1013904223)>>>0;return seed%n;};for(let i=0;i<24;i++){a=cp(f.before);a.assumptions.quantities=[1+rnd(4),5+rnd(4)];a.assumptions.unit_cost_cents=[rnd(5),5+rnd(5)];a.assumptions.batches=[1,2];c=cp(a);for(const q of [a,c])for(const v of q.profiles){v.constraints.min_units=rnd(8);v.constraints.max_units=9+rnd(12);v.constraints.max_worst_cost_cents=rnd(180);v.uncertainty.reserve_per_unit_cents=rnd(10);}check(a,c,pair(a,c));}});
console.log("methods="+methods+" seeded_policy_pair_cases=24");