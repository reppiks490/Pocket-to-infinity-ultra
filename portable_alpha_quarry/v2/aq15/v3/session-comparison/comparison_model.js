/* AQ15 V3-C local byte-bound saved profile session comparison, exact fixed B only. */
(function(){
"use strict";
const b=globalThis.PocketProfiles||(typeof require==="function"?require("./profile_model_pinned.js"):null);
const canonical=b.canonical,sha256=b.sha256,MAX=2097152;
const ok=(v,m="Invalid input")=>{if(!v)throw Error(m);};
const plain=x=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&[Object.prototype,null].includes(Object.getPrototypeOf(x));
const shape=(x,keys)=>ok(plain(x)&&Object.keys(x).sort().join("|")===keys.slice().sort().join("|"));
const eq=(a,c)=>canonical(a)===canonical(c);
const copy=x=>JSON.parse(canonical(x));
function empty(){return {slots:{before:null,after:null},result:null,result_sha256:null,attachment:null,summary:null};}
function importSlot(s,side,raw){ok(["before","after"].includes(side));const session=b.importSession(raw);return {...empty(),slots:{...s.slots,[side]:{raw,sha256:sha256(raw),session}}};}
function clearSlot(s,side){ok(["before","after"].includes(side));return {...empty(),slots:{...s.slots,[side]:null}};}
function resolve(slot){ok(slot&&typeof slot.raw==="string"&&slot.sha256===sha256(slot.raw),"Saved slot digest mismatch");return b.importSession(slot.raw);}
function policy(p){if(!p)return null;const out={};for(const group of ["constraints","uncertainty"])for(const [k,v] of Object.entries(p[group]))out[group+"."+k]=v;return out;}
function rows(p){
 if(!p)return {};
 const feasible=p.scenario_results.filter(r=>r.feasible).map(r=>r.worst_case_cost_cents);
 return Object.fromEntries(p.scenario_results.map(r=>[r.scenario,{worst_cost_cents:r.worst_case_cost_cents,reserve_per_unit_total_cents:r.reserve_per_unit_total_cents,fixed_reserve_cents:r.fixed_reserve_cents,feasible:r.feasible,reasons:r.reasons,competition_rank:r.feasible?1+feasible.filter(v=>v<r.worst_case_cost_cents).length:null}]));
}
function delta(a,c,key){return a===null||c===null||a[key]===null||c[key]===null?null:c[key]-a[key];}
function common(s){return Object.fromEntries(s.result.comparison.common_scenarios.map(r=>[r.scenario,{max_worst_cost_cents:r.max_worst_cost_cents,max_regret_cents:r.max_regret_cents}]));}
function compare(s){
 const a=resolve(s.slots.before),c=resolve(s.slots.after);
 ok(eq(a.plan.assumptions,c.plan.assumptions)&&eq(a.result.scenario_identities,c.result.scenario_identities),"Nominal grid differs; compare only identical ordered assumptions");
 const ids=a.result.scenario_identities.map(r=>r.scenario),aa=Object.fromEntries(a.result.profiles.map(p=>[p.id,p])),cc=Object.fromEntries(c.result.profiles.map(p=>[p.id,p]));
 const profiles=[];
 for(const id of [...new Set([...Object.keys(aa),...Object.keys(cc)])].sort()){
  const x=aa[id]||null,y=cc[id]||null,ar=rows(x),cr=rows(y),beforePolicy=policy(x),afterPolicy=policy(y);
  const edits=x&&y?Object.keys(beforePolicy).sort().filter(k=>beforePolicy[k]!==afterPolicy[k]).map(k=>({field:k,before:beforePolicy[k],after:afterPolicy[k]})):[];
  const changes=ids.map(i=>{
   const old=ar[i]||null,now=cr[i]||null;
   const transition=!old?"profile_introduced":!now?"profile_withdrawn":!old.feasible&&now.feasible?"entered_feasible":old.feasible&&!now.feasible?"left_feasible":old.feasible?"remained_feasible":"remained_infeasible";
   return {scenario:i,before:old,after:now,feasibility_transition:transition,worst_cost_delta_cents:delta(old,now,"worst_cost_cents"),rank_delta:delta(old,now,"competition_rank"),
    reason_codes_added:old&&now?now.reasons.filter(v=>!old.reasons.includes(v)):null,reason_codes_removed:old&&now?old.reasons.filter(v=>!now.reasons.includes(v)):null,changed:!eq(old,now)};
  });
  profiles.push({profile_id:id,status:!x?"introduced":!y?"withdrawn":"matched",policy_edits:edits,before_policy:beforePolicy,after_policy:afterPolicy,scenario_changes:changes,changed_scenarios:changes.filter(r=>r.changed).length});
 }
 const ac=common(a),bc=common(c),cross=ids.map(i=>{
  const old=ac[i]||null,now=bc[i]||null;
  return {scenario:i,before:old,after:now,status:!old&&now?"entered_common":old&&!now?"left_common":old?"remained_common":"not_common_either",worst_cost_delta_cents:delta(old,now,"max_worst_cost_cents"),regret_delta_cents:delta(old,now,"max_regret_cents")};
 });
 const tied=s=>({least_max_cost_ids:s.result.comparison.least_max_cost_ids,least_max_regret_ids:s.result.comparison.least_max_regret_ids});
 const result={scenario_identities:a.result.scenario_identities,profiles,common_before_ids:a.result.comparison.common_feasible_ids,common_after_ids:c.result.comparison.common_feasible_ids,
  common_scenario_changes:cross,before_tied_minimum_sets:tied(a),after_tied_minimum_sets:tied(c),selected_id:null};
 return {...empty(),slots:{before:{...s.slots.before,session:a},after:{...s.slots.after,session:c}},result,result_sha256:sha256(canonical(result))};
}
/* Python AQ09/AQ10 canonical JSON uses ensure_ascii=True; preserve escaped UTF-16 units in digest. */
function asciiCanonical(x){return canonical(x).replace(/[\u007f-\uffff]/g,v=>"\\u"+v.charCodeAt(0).toString(16).padStart(4,"0"));}
function attachAudit(s,raw){
 ok(s.result,"Compare sessions first");ok(typeof raw==="string"&&raw.length<=1048576,"Audit receipt bound");
 // Recompute pair from exact saved bytes and reject stale result, rather than trusting caller state.
 const recomputed=compare(s);ok(s.result_sha256===recomputed.result_sha256&&eq(s.result,recomputed.result),"Stale local comparison");
 const x=recomputed.slots.before.session,y=recomputed.slots.after.session;
 ok(x.attachment&&y.attachment,"Both exact provided AQ10 receipts required");
 const a=JSON.parse(x.attachment.raw),c=JSON.parse(y.attachment.raw),o=JSON.parse(raw);
 ok(plain(o)&&o.schema==="aq09.materials-policy-impact.v1"&&o.selected_id===null&&plain(o.pin)&&o.pin.commit==="16d5ed6d3beda42f0102a967256a468d4d9a1f4c"&&o.pin.profile_comparison_sha256==="26601e625c3af3a50f4c75596f7799250bcd16e186417fee4c42fc6d4d2d04d9","Wrong fixed audit contract");
 ok(o.before_receipt_sha256===sha256(asciiCanonical(a))&&o.after_receipt_sha256===sha256(asciiCanonical(c)),"Provided AQ10 receipt digest mismatch");
 const nominal=o.nominal_workbook;
 ok(plain(nominal)&&nominal.unchanged_exact_bytes===true&&nominal.literal_formula_cache_changes===0&&nominal.recalculation_executed===false&&nominal.source_and_cache_reconciled===true&&nominal.sha256===a.nominal_workbook_sha256&&nominal.sha256===c.nominal_workbook_sha256,"Provided nominal workbook claim differs");
 for(const k of Object.keys(s.result)){
  if(k==="profiles")continue;ok(eq(o[k],s.result[k]),"Provided impact differs: "+k);
 }
 ok(Array.isArray(o.profiles)&&o.profiles.length===s.result.profiles.length);
 const before=Object.fromEntries(a.profiles.map(p=>[p.id,p.profile_full_receipt_sha256])),after=Object.fromEntries(c.profiles.map(p=>[p.id,p.profile_full_receipt_sha256]));
 for(let i=0;i<o.profiles.length;i++){
  const got=o.profiles[i],expected=s.result.profiles[i],subset=Object.fromEntries(Object.keys(expected).map(k=>[k,got[k]]));
  ok(eq(subset,expected)&&got.before_profile_receipt_sha256===(before[expected.profile_id]??null)&&got.after_profile_receipt_sha256===(after[expected.profile_id]??null),"Provided profile impact differs");
 }
 const h=sha256(raw);return {...s,attachment:{raw,sha256:h},summary:{status:"provided_policy_impact_matches_local",raw_audit_sha256:h,reported_nominal_workbook_sha256:nominal.sha256,
  scope:"local_saved_session_arithmetic_and_provided_receipt_digest_parity_only_not_authentication_or_workbook_verification"}};
}
function clearAudit(s){return {...s,attachment:null,summary:null};}
function exportPair(s){
 ok(s.result,"Compare sessions first");const recomputed=compare(s);ok(eq(recomputed.result,s.result)&&recomputed.result_sha256===s.result_sha256,"Stale comparison");
 if(s.attachment!==null){const fresh=attachAudit(recomputed,s.attachment.raw);ok(fresh.attachment.sha256===s.attachment.sha256,"Audit byte digest mismatch");}
 const raw=canonical({schema:"aq15.profile-session-pair.v1",slots:Object.fromEntries(["before","after"].map(k=>[k,{raw:s.slots[k].raw,sha256:s.slots[k].sha256}])),result_sha256:s.result_sha256,attachment:s.attachment});
 ok(raw.length<=MAX,"Pair session bound");return raw;
}
function importPair(raw){
 ok(typeof raw==="string"&&raw.length<=MAX,"Pair session bound");const q=JSON.parse(raw);shape(q,["schema","slots","result_sha256","attachment"]);ok(q.schema==="aq15.profile-session-pair.v1"&&canonical(q)===raw,"Exact canonical pair required");
 shape(q.slots,["before","after"]);let s=empty();
 for(const side of ["before","after"]){const slot=q.slots[side];shape(slot,["raw","sha256"]);ok(sha256(slot.raw)===slot.sha256,"Saved slot bytes changed");s=importSlot(s,side,slot.raw);}
 s=compare(s);ok(s.result_sha256===q.result_sha256,"Pair comparison digest mismatch");
 if(q.attachment!==null){shape(q.attachment,["raw","sha256"]);ok(sha256(q.attachment.raw)===q.attachment.sha256,"Audit receipt bytes changed");s=attachAudit(s,q.attachment.raw);}return s;
}
const api=Object.freeze({empty,importSlot,clearSlot,compare,attachAudit,clearAudit,exportPair,importPair,canonical});globalThis.PocketSessionCompare=api;if(typeof module!=="undefined")module.exports=api;
})();