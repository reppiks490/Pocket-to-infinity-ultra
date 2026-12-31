/* AQ15 V3-B finite-profile local workbench; fixed AQ15 V3-A model only. */
(function(){
"use strict";
const base=globalThis.PocketMaterials||(typeof require==="function"?require("./model_pinned.js"):null);
const ok=(v,m="Invalid input")=>{if(!v)throw Error(m);};
const plain=x=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&[Object.prototype,null].includes(Object.getPrototypeOf(x));
const shape=(x,keys)=>ok(plain(x)&&Object.keys(x).sort().join("|")===keys.slice().sort().join("|"));
const MAX=1048576,canonical=base.canonical;
const copy=x=>{const raw=canonical(x);ok(raw.length<=MAX,"JSON bound");return JSON.parse(raw);};
const hex=x=>typeof x==="string"&&/^[0-9a-f]{64}$/.test(x);
const cmp=(a,b)=>a<b?-1:a>b?1:0;
/* Portable fixed SHA-256 for canonical UTF-8 session bytes and supplied raw receipt bytes. */
function sha256(text){
 ok(typeof text==="string"&&text.length<=MAX,"Hash input bound");
 const a=new TextEncoder().encode(text);
 const n=((a.length+9+63)>>>6)<<6,buf=new Uint8Array(n);buf.set(a);buf[a.length]=128;
 const view=new DataView(buf.buffer);view.setUint32(n-8,Math.floor(a.length*8/4294967296));view.setUint32(n-4,(a.length*8)>>>0);
 const k=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
 const h=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19],w=new Uint32Array(64),ro=(x,r)=>(x>>>r)|(x<<(32-r));
 for(let off=0;off<n;off+=64){
  for(let i=0;i<16;i++)w[i]=view.getUint32(off+4*i);
  for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2],s=(ro(x,7)^ro(x,18)^(x>>>3)),z=(ro(y,17)^ro(y,19)^(y>>>10));w[i]=(w[i-16]+s+w[i-7]+z)>>>0;}
  let [a,b,c,d,e,f,g,j]=h;
  for(let i=0;i<64;i++){const s=ro(e,6)^ro(e,11)^ro(e,25),ch=(e&f)^(~e&g),t=(j+s+ch+k[i]+w[i])>>>0,m=ro(a,2)^ro(a,13)^ro(a,22),maj=(a&b)^(a&c)^(b&c),t2=(m+maj)>>>0;j=g;g=f;f=e;e=(d+t)>>>0;d=c;c=b;b=a;a=(t+t2)>>>0;}
  [a,b,c,d,e,f,g,j].forEach((v,i)=>{h[i]=(h[i]+v)>>>0;});
 }
 return h.map(v=>v.toString(16).padStart(8,"0")).join("");
}
function validate(q){
 shape(q,["assumptions","profiles"]);ok(Array.isArray(q.profiles)&&q.profiles.length>=2&&q.profiles.length<=8,"2–8 explicit profiles");
 const seen=new Set(),profiles=[];
 for(const p of q.profiles){shape(p,["id","constraints","uncertainty"]);ok(typeof p.id==="string"&&/^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$/.test(p.id)&&!seen.has(p.id));seen.add(p.id);
  const validated=base.edit(base.empty(),{assumptions:q.assumptions,constraints:p.constraints,uncertainty:p.uncertainty,objective:"min_worst_case_cost_cents"}).plan;
  profiles.push({id:p.id,constraints:validated.constraints,uncertainty:validated.uncertainty});
 }
 return copy({assumptions:q.assumptions,profiles:profiles.sort((a,b)=>cmp(a.id,b.id))});
}
function calculate(plan){
 const p=validate(plan);let identities=null;const reports=[];
 for(const profile of p.profiles){
  const s=base.run(base.edit(base.empty(),{assumptions:p.assumptions,constraints:profile.constraints,uncertainty:profile.uncertainty,objective:"min_worst_case_cost_cents"}));
  const current=s.result.scenarios.map(r=>({scenario:r.scenario,quantity_per_batch:r.quantity_per_batch,unit_cost_cents:r.unit_cost_cents,batches:r.batches,total_units:r.total_units,nominal_cost_cents:r.nominal_cost_cents}));
  if(identities===null)identities=current;else ok(canonical(current)===canonical(identities));
  const rows=s.result.scenarios.map(r=>({scenario:r.scenario,worst_case_cost_cents:r.worst_case_cost_cents,reserve_per_unit_total_cents:r.reserve_per_unit_total_cents,fixed_reserve_cents:r.fixed_reserve_cents,feasible:r.feasible,reasons:r.reasons}));
  const feasible=rows.filter(r=>r.feasible),best=feasible.length?Math.min(...feasible.map(r=>r.worst_case_cost_cents)):null;
  reports.push({id:profile.id,constraints:profile.constraints,uncertainty:profile.uncertainty,scenario_results:rows,feasible_ids:feasible.map(r=>r.scenario),profile_best_worst_cost_cents:best,profile_best_ids:feasible.filter(r=>r.worst_case_cost_cents===best).map(r=>r.scenario)});
 }
 const common=identities.filter(r=>reports.every(p=>p.feasible_ids.includes(r.scenario))).map(r=>r.scenario);
 const rows=common.map(i=>{
  const values=reports.map(p=>{const r=p.scenario_results[i-1],regret=r.worst_case_cost_cents-p.profile_best_worst_cost_cents;ok(r.feasible&&regret>=0);return {profile_id:p.id,worst_case_cost_cents:r.worst_case_cost_cents,regret_to_profile_feasible_best_cents:regret};});
  const worst=Math.max(...values.map(v=>v.worst_case_cost_cents)),regret=Math.max(...values.map(v=>v.regret_to_profile_feasible_best_cents));
  return {scenario:i,max_worst_cost_cents:worst,max_regret_cents:regret,profile_costs_and_regrets:values,max_worst_cost_profile_ids:values.filter(v=>v.worst_case_cost_cents===worst).map(v=>v.profile_id),max_regret_profile_ids:values.filter(v=>v.regret_to_profile_feasible_best_cents===regret).map(v=>v.profile_id)};
 });
 const mc=rows.length?Math.min(...rows.map(r=>r.max_worst_cost_cents)):null,mr=rows.length?Math.min(...rows.map(r=>r.max_regret_cents)):null;
 return {scenario_identities:identities,profiles:reports,empty_profile_ids:reports.filter(r=>r.feasible_ids.length===0).map(r=>r.id),comparison:{status:rows.length?"common_feasible":"no_common_feasible",common_feasible_ids:common,common_scenarios:rows,least_max_cost_cents:mc,least_max_regret_cents:mr,least_max_cost_ids:rows.filter(r=>r.max_worst_cost_cents===mc).map(r=>r.scenario),least_max_regret_ids:rows.filter(r=>r.max_regret_cents===mr).map(r=>r.scenario),selected_id:null}};
}
function empty(){return {plan:null,result:null,plan_sha256:null,result_sha256:null,attachment:null,summary:null};}
function edit(state,q){const plan=validate(q);return {...empty(),plan,plan_sha256:sha256(canonical(plan))};}
function run(state){ok(state.plan);const plan=validate(state.plan),result=calculate(plan);return {...empty(),plan,result,plan_sha256:sha256(canonical(plan)),result_sha256:sha256(canonical(result))};}
function attach(state,raw){
 ok(state.plan&&state.result,"Run local profiles first");ok(typeof raw==="string"&&raw.length<=MAX,"Receipt bound");
 const o=JSON.parse(raw);ok(plain(o)&&o.schema==="aq10.materials-profile-comparison.v1"&&o.same_nominal_workbook_verified===true&&hex(o.nominal_workbook_sha256));
 ok(plain(o.pin)&&o.pin.commit==="ffa2f7274003eaacfc5dcffbd2713203ce5e5a11"&&o.pin.decision_sha256==="3422a6296da38e936bdb25de9d0a00e5c35ac372faad025a417542329d630bf7","Provided receipt pin mismatch");
 ok(canonical(o.assumptions)===canonical(state.plan.assumptions)&&canonical(o.scenario_identities)===canonical(state.result.scenario_identities)&&canonical(o.comparison)===canonical(state.result.comparison),"Provided profile comparison differs");
 ok(Array.isArray(o.profiles)&&o.profiles.length===state.result.profiles.length);
 const n=state.result.scenario_identities.length;
 for(let i=0;i<o.profiles.length;i++){
  const p=o.profiles[i],expected=state.result.profiles[i];
  const subset=Object.fromEntries(Object.keys(expected).map(k=>[k,p[k]]));ok(canonical(subset)===canonical(expected),"Provided profile rows differ");
  const w=p.workbook_reconciliation,g=p.dependency_summary,c=p.control_summary;
  ok(hex(p.profile_full_receipt_sha256)&&hex(p.profile_input_sha256)&&plain(w)&&w.status==="matched_generated_template"&&w.workbook_sha256===o.nominal_workbook_sha256&&w.scenario_count===n&&w.formula_cells_checked===7*n&&w.cached_cells_checked===7*n&&w.recalculation_executed===false&&w.source_assumptions_exact===true);
  ok(plain(g)&&g.verdict==="clear"&&g.formulas===7*n&&g.edges===10*n&&plain(c)&&c.status==="pass"&&c.failed_groups===0);
 }
 const h=sha256(raw);
 return {...state,attachment:{raw,sha256:h},summary:{status:"provided_profile_arithmetic_matches",raw_receipt_sha256:h,reported_nominal_workbook_sha256:o.nominal_workbook_sha256,profile_count:o.profiles.length,scenario_count:n,scope:"local_arithmetic_only_provided_receipt_not_authenticated_or_workbook_opened"}};
}
function clearReceipt(s){return {...s,attachment:null,summary:null};}
function exportSession(s){ok(s.plan&&s.result,"Run local profiles first");const raw=canonical({schema:"aq15.materials-profile-session.v1",plan:s.plan,plan_sha256:s.plan_sha256,result_sha256:s.result_sha256,attachment:s.attachment});ok(raw.length<=MAX,"Session bound");return raw;}
function importSession(raw){
 ok(typeof raw==="string"&&raw.length<=MAX,"Session bound");const q=JSON.parse(raw);shape(q,["schema","plan","plan_sha256","result_sha256","attachment"]);ok(q.schema==="aq15.materials-profile-session.v1"&&canonical(q)===raw,"Exact canonical session required");
 let s=run(edit(empty(),q.plan));ok(s.plan_sha256===q.plan_sha256&&s.result_sha256===q.result_sha256,"Session digest mismatch");
 if(q.attachment!==null){shape(q.attachment,["raw","sha256"]);ok(sha256(q.attachment.raw)===q.attachment.sha256,"Receipt bytes mismatch");s=attach(s,q.attachment.raw);}
 return s;
}
const api=Object.freeze({empty,edit,run,attach,exportSession,importSession,clearReceipt,canonical,sha256});globalThis.PocketProfiles=api;if(typeof module!=="undefined")module.exports=api;
})();