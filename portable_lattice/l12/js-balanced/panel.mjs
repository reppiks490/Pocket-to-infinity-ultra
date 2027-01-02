/* Pure independent ECMAScript balanced panel arithmetic. */
export const MAX_BYTES=1048576; const MAX_RECORDS=8192;
function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded synthetic panel request.");
}
const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
const isObject = obj => obj !== null && typeof obj === "object" && !Array.isArray(obj);

/* JSON.parse loses duplicate keys. This limited grammar retains exact duplicate
 * checks. The permitted input has no numbers at any level. Standard JSON
 * strings still use JSON.parse on one string token after lexical scanning.
 */
export function decodeRequest(text) {
  requireValid(typeof text === "string" && text.length <= MAX_BYTES &&
               new TextEncoder().encode(text).length <= MAX_BYTES);
  let cursor = 0;
  function white() {
    while (cursor < text.length && " \t\r\n".includes(text[cursor])) cursor++;
  }
  function string() {
    requireValid(text[cursor] === '"');
    const start = cursor++;
    while (cursor < text.length) {
      const ch = text[cursor++];
      if (ch === '"') return JSON.parse(text.slice(start, cursor));
      if (ch === "\\") {
        requireValid(cursor < text.length);
        cursor++;
      }
    }
    requireValid(false);
  }
  function value(depth) {
    requireValid(depth <= 16);
    white();
    const ch = text[cursor];
    if (ch === '"') return string();
    if (ch === "{") {
      const obj = Object.create(null);
      cursor++;
      white();
      if (text[cursor] === "}") { cursor++; return obj; }
      while (true) {
        white();
        const key = string();
        requireValid(!own(obj, key));
        white();
        requireValid(text[cursor++] === ":");
        obj[key] = value(depth + 1);
        white();
        if (text[cursor] === "}") { cursor++; return obj; }
        requireValid(text[cursor++] === ",");
      }
    }
    if (ch === "[") {
      const arr = [];
      cursor++;
      white();
      if (text[cursor] === "]") { cursor++; return arr; }
      while (true) {
        requireValid(arr.length < MAX_RECORDS);
        arr.push(value(depth + 1));
        white();
        if (text[cursor] === "]") { cursor++; return arr; }
        requireValid(text[cursor++] === ",");
      }
    }
    for (const [token, parsed] of [["true", true], ["false", false], ["null", null]]) {
      if (text.startsWith(token, cursor)) { cursor += token.length; return parsed; }
    }
    requireValid(false); // disallow numeric JSON values, like reviewed Python L10
  }
  const req = value(0);
  white();
  requireValid(cursor === text.length && isObject(req) &&
               keys(req, ["roster","waves","selected_waves","records"]));
  return req;
}

function identifier(id) {
  requireValid(typeof id === "string" && id.length <= 128);
  // Exact Python str.strip whitespace set, not ECMAScript trim's different set.
  requireValid(!/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(id));
  for (const ch of id) {
    const cp = ch.codePointAt(0);
    requireValid(cp < 0xD800 || cp > 0xDFFF);
  }
  requireValid(new TextEncoder().encode(id).length <= 128);
  return id;
}

const keys=(x,ks)=>isObject(x)&&Object.keys(x).length===ks.length&&ks.every(k=>own(x,k));
const O="eligible_observed",M="eligible_missing",I="ineligible",U="unknown";
const STATES=[O,M,I,U], CLASSES=["balanced_observed","known_eligible_missing","unknown_eligibility","ineligible"];
const tally=ks=>Object.fromEntries(ks.map(k=>[k,0]));
const known=s=>s===O||s===M;
const cpSort=(a,b)=>{
  const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
  return x.length-y.length;
};
function ratio(n,d){
  let a=n,b=d;while(b){const t=a%b;a=b;b=t;}
  return {numerator:n,denominator:d,ratio:d?(d/a===1?String(n/a):String(n/a)+"/"+String(d/a)):null};
}
// Python ensure_ascii JSON length: escape each non-ASCII UTF-16 code unit.
function asciiLength(v){
  return JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0")).length;
}
function list(v,lo,hi){
  requireValid(Array.isArray(v)&&v.length>=lo&&v.length<=hi);
  const a=v.map(identifier);requireValid(new Set(a).size===a.length);return a;
}
export function balanced(req){
  requireValid(keys(req,["roster","waves","selected_waves","records"]));
  const ids=list(req.roster,0,512).sort(cpSort),declared=list(req.waves,1,64),selected=list(req.selected_waves,1,16);
  const order=new Map(declared.map((w,i)=>[w,i]));
  requireValid(selected.every((w,i)=>order.has(w)&&(i===0||order.get(w)>order.get(selected[i-1]))));
  requireValid(Array.isArray(req.records)&&req.records.length<=MAX_RECORDS);
  const maps=new Map(ids.map(id=>[id,new Map()])),reported=new Set();
  for(const r of req.records){
    requireValid(keys(r,["id","wave","eligible","observed"]));
    const id=identifier(r.id), w=identifier(r.wave);
    requireValid(maps.has(id)&&order.has(w)&&typeof r.eligible==="boolean"&&typeof r.observed==="boolean"&&(!r.observed||r.eligible));
    const states=maps.get(id);requireValid(!states.has(w));
    states.set(w,r.observed?O:r.eligible?M:I);reported.add(id);
  }
  requireValid(asciiLength(req)<=MAX_BYTES);
  const never=ids.filter(id=>!reported.has(id)), classes=tally(CLASSES), n=ids.length;
  const rows=[],excluded=[],allEligible=[],allObserved=[];
  for(const id of ids){
    const states=selected.map(w=>maps.get(id).get(w)??U);
    const flags={any_ineligible:states.includes(I),any_unknown:states.includes(U),any_eligible_missing:states.includes(M)};
    const all_eligible=states.every(known),all_observed=states.every(s=>s===O);
    const classification=flags.any_ineligible?"ineligible":flags.any_unknown?"unknown_eligibility":flags.any_eligible_missing?"known_eligible_missing":"balanced_observed";
    classes[classification]++;
    if(all_eligible)allEligible.push(id);
    if(all_observed)allObserved.push(id);
    else excluded.push({id,classification,nonobserved_waves:selected.flatMap((wave,j)=>states[j]===O?[]:[{wave,state:states[j]}])});
    rows.push({id,states,classification,all_eligible,all_observed,flags,never_reported:!reported.has(id)});
  }
  const waveAudits=selected.map((wave,j)=>{
    const counts=tally(STATES),l12_reported_counts=tally(STATES);
    for(const row of rows){counts[row.states[j]]++;if(!row.never_reported)l12_reported_counts[row.states[j]]++;}
    const eligible_denominator=counts[O]+counts[M];
    return {wave,counts,l12_reported_counts,never_reported_unknown_addition:never.length,eligible_denominator,observed_fraction:ratio(counts[O],eligible_denominator)};
  });
  const pairs=[];
  for(let i=0;i<selected.length;i++)for(let j=i+1;j<selected.length;j++){
    const eligible_both_ids=rows.filter(r=>known(r.states[i])&&known(r.states[j])).map(r=>r.id);
    const observed_both_ids=rows.filter(r=>r.states[i]===O&&r.states[j]===O).map(r=>r.id);
    pairs.push({left_wave:selected[i],right_wave:selected[j],eligible_both_ids,observed_both_ids,
      eligible_both_count:eligible_both_ids.length,observed_both_count:observed_both_ids.length,
      observed_both_of_eligible_both:ratio(observed_both_ids.length,eligible_both_ids.length),observed_both_of_roster:ratio(observed_both_ids.length,n)});
  }
  const r={schema:"pocket.lattice.l12b.balanced_panel.v1",roster_scope:"declared_roster_complete_as_supplied",
    observation_only:true,source_completeness_verified:false,declared_waves:declared,selected_waves:selected,
    counts:{roster:n,reported_ids:reported.size,never_reported_ids:never.length,reported_records:req.records.length,all_eligible:allEligible.length,all_observed:allObserved.length,excluded:excluded.length},
    classification_counts:classes,id_states:rows,excluded_witnesses:excluded,
    cohorts:{all_eligible_ids:allEligible,balanced_observed_ids:allObserved,never_reported_ids:never},
    selected_wave_audits:waveAudits,pairs,fractions:{all_eligible_of_roster:ratio(allEligible.length,n),balanced_of_roster:ratio(allObserved.length,n),balanced_of_all_eligible:ratio(allObserved.length,allEligible.length)}};
  // Match Python's source-hash fields for byte-limit accounting only, not output.
  requireValid(asciiLength({...r,l12_source_sha256:"0".repeat(64),l12_full_audit_sha256:"0".repeat(64)})<=4194304);
  return r;
}
