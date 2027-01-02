/** Independent exact closed-bound agreement projection; no Node imports. */
export const MAX_BYTES=2097152;
const SCALE=10n**32n,MAX_CLAIMS=2000,enc=new TextEncoder();
const CLAIM=["source_id","revision_id","measurement_id","window_start","window_end","unit","lower","upper"];
function fail(){throw new Error("invalid_closed_bounds_request");}
function keys(o,names){
 if(o===null||typeof o!=="object"||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();
 if(Object.keys(o).length!==names.length||names.some(k=>!Object.hasOwn(o,k)))fail();
}
function cmp(a,b){
 const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
 for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
 return x.length-y.length;
}
function tuple(a,b){for(let i=0;i<Math.min(a.length,b.length);i++){const c=cmp(a[i],b[i]);if(c)return c;}return a.length-b.length;}
function label(v){
 if(typeof v!=="string"||!v.length||v.length>128||/^[\s\u001c-\u001f\u0085]*$/u.test(v.replace(/\uFEFF/g,"X")))fail();
 for(const c of v){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)fail();}
 if(enc.encode(v).length>128)fail();return v;
}
function timestamp(v){
 if(typeof v!=="string"||v.length!==20)fail();
 const m=/^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z$/.exec(v);if(!m)fail();
 const [y,mo,d,h,mi,s]=m.slice(1).map(Number);
 if(y<1||mo<1||mo>12||d<1||d>31||h>23||mi>59||s>59)fail();
 const t=new Date(0);t.setUTCFullYear(y,mo-1,d);t.setUTCHours(h,mi,s,0);
 if(t.getUTCFullYear()!==y||t.getUTCMonth()!==mo-1||t.getUTCDate()!==d||t.getUTCHours()!==h||t.getUTCMinutes()!==mi||t.getUTCSeconds()!==s)fail();
 return v;
}
function decimal(v){
 if(typeof v!=="string"||v.length>66)fail();
 const m=/^([+-]?)([0-9]{1,32})(?:\.([0-9]{1,32}))?$/.exec(v);if(!m)fail();
 const n=BigInt(m[2])*SCALE+BigInt((m[3]||"").padEnd(32,"0"));
 return m[1]==="-"?-n:n;
}
function text(v){
 if(v===0n)return "0";
 const neg=v<0n;let n=(neg?-v:v).toString().padStart(33,"0");
 const a=n.slice(0,-32),b=n.slice(-32).replace(/0+$/,"");
 return (neg?"-":"")+a+(b?"."+b:"");
}
const numcmp=(a,b)=>a<b?-1:a>b?1:0;
const context=g=>({measurement_id:g[0],window_start:g[1],window_end:g[2],unit:g[3]});
const identity=i=>({measurement_id:i[0],source_id:i[1],revision_id:i[2]});
const variantCmp=(a,b)=>tuple(a.g,b.g)||numcmp(a.lo,b.lo)||numcmp(a.hi,b.hi);
const rowCmp=(a,b)=>tuple(a.i,b.i)||numcmp(a.lo,b.lo)||numcmp(a.hi,b.hi);
export function audit(spec){
 keys(spec,["claims"]);
 const claims=spec.claims;if(!Array.isArray(claims)||claims.length>MAX_CLAIMS)fail();
 const identities=new Map(),groups=new Map();
 for(const r of claims){
  keys(r,CLAIM);
  const g=[label(r.measurement_id),timestamp(r.window_start),timestamp(r.window_end),label(r.unit)];
  if(g[1]>=g[2])fail();
  const i=[g[0],label(r.source_id),label(r.revision_id)],lo=decimal(r.lower),hi=decimal(r.upper);
  if(lo>hi)fail();
  const ik=JSON.stringify(i),gk=JSON.stringify(g),vk=JSON.stringify([g,text(lo),text(hi)]);
  if(!identities.has(ik))identities.set(ik,{i,variants:new Map()});
  const variants=identities.get(ik).variants;
  if(!variants.has(vk))variants.set(vk,{g,lo,hi,count:0});
  variants.get(vk).count++;
  if(!groups.has(gk))groups.set(gk,{g,items:new Map()});
  const rk=JSON.stringify([i,text(lo),text(hi)]);
  groups.get(gk).items.set(rk,{i,lo,hi,ik});
 }
 const repeats=[],conflicts=[],conflictIds=new Set();let unique=0,duplicateExtra=0;
 for(const [ik,{i,variants}] of [...identities.entries()].sort((a,b)=>tuple(a[1].i,b[1].i))){
  unique+=variants.size;const listed=[];
  for(const v of [...variants.values()].sort(variantCmp)){
   const detail={...context(v.g),lower:text(v.lo),upper:text(v.hi),count:v.count};listed.push(detail);
   if(v.count>1){duplicateExtra+=v.count-1;repeats.push({...identity(i),...detail});}
  }
  if(listed.length>1){conflictIds.add(ik);conflicts.push({...identity(i),variants:listed});}
 }
 const out=[];
 for(const {g,items} of [...groups.values()].sort((a,b)=>tuple(a.g,b.g))){
  const bySource=new Map();let conflict=false;
  for(const row of [...items.values()].sort(rowCmp)){
   const s=row.i[1];if(!bySource.has(s))bySource.set(s,[]);
   bySource.get(s).push(row);if(conflictIds.has(row.ik))conflict=true;
  }
  const names=[...bySource.keys()].sort(cmp),ambiguous=names.filter(s=>bySource.get(s).length>1);
  const reasons=[];if(names.length<2)reasons.push("INSUFFICIENT_DISTINCT_SOURCES");
  if(ambiguous.length)reasons.push("AMBIGUOUS_SOURCE");if(conflict)reasons.push("REVISION_CONFLICT");
  const qualified=!reasons.length;
  let intersection=null,gap=null,maxLowerValue=null,minUpperValue=null,lowerSources=null,upperSources=null,pairCounts=null;
  if(qualified){
   const rows=names.map(s=>[s,bySource.get(s)[0]]);
   let lo=rows[0][1].lo,hi=rows[0][1].hi;
   for(const [,r] of rows){if(r.lo>lo)lo=r.lo;if(r.hi<hi)hi=r.hi;}
   maxLowerValue=text(lo);minUpperValue=text(hi);
   lowerSources=rows.filter(([,r])=>r.lo===lo).map(([s])=>s);
   upperSources=rows.filter(([,r])=>r.hi===hi).map(([s])=>s);
   intersection=lo<=hi?{lower:text(lo),upper:text(hi)}:null;gap=text(lo>hi?lo-hi:0n);
   pairCounts={total:0,overlap:0,touching:0,disjoint:0};
   for(let a=0;a<rows.length;a++)for(let b=a+1;b<rows.length;b++){
    const x=rows[a][1],y=rows[b][1],l=x.lo>y.lo?x.lo:y.lo,h=x.hi<y.hi?x.hi:y.hi;
    pairCounts.total++;pairCounts[l<h?"overlap":l===h?"touching":"disjoint"]++;
   }
  }
  out.push({...context(g),qualified,blocker_codes:reasons,source_count:names.length,ambiguous_sources:ambiguous,revision_conflict:conflict,
   sources:names.map(source_id=>({source_id,claims:bySource.get(source_id).map(r=>({revision_id:r.i[2],lower:text(r.lo),upper:text(r.hi)}))})),
   intersection,gap,max_lower:maxLowerValue,min_upper:minUpperValue,max_lower_sources:lowerSources,min_upper_sources:upperSources,pair_counts:pairCounts});
 }
 const result={schema:"pocket-lattice-l18-js-closed-bounds-math-v1",scope:"Supplied closed interval compatibility only; no probabilistic or truth inference.",
  counts:{input_claims:claims.length,unique_claims:unique,duplicate_extra_rows:duplicateExtra,conflicting_revision_ids:conflicts.length,groups:out.length,qualified_groups:out.filter(x=>x.qualified).length},
  groups:out,repeated_intervals:repeats,conflicting_revisions:conflicts};
 const json=JSON.stringify(result);let asciiBytes=0;for(let i=0;i<json.length;i++)asciiBytes+=json.charCodeAt(i)>127?6:1;
 if(asciiBytes>16*1024*1024-1024)fail();return result;
}

