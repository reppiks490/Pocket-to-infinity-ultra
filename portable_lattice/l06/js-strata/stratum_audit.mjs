/* Independent pure ES module: exact BigInt reference-standardized rates.
 * No Node imports, external IO, dynamic execution, or Python runtime.
 */
export const MAX_BYTES = 2 * 1024 * 1024;
const MAX_ROWS = 1000, MAX_STRATA = 32, MAX_WEIGHT = 1000000n;
const MAX_SAFE = 9007199254740991n;
const STATES = ["absent", "null", "observed", "unobserved"];
const encoder = new TextEncoder();

function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded two-snapshot stratum request.");
}
const own = (obj, k) => Object.prototype.hasOwnProperty.call(obj, k);
const obj = value => value !== null && typeof value === "object" && !Array.isArray(value);
function exact(value, keys) {
  requireValid(obj(value) && Object.keys(value).length === keys.length && keys.every(k => own(value,k)));
  return value;
}

/* Retain lexical integer vs floating tokens; JSON.parse by itself loses both
 * that distinction and duplicate keys. BigInt integers are within portable
 * source range. Floating values affect presence only, not exact arithmetic.
 */
export function decodeRequest(text) {
  requireValid(typeof text === "string" && text.length <= MAX_BYTES && encoder.encode(text).length <= MAX_BYTES);
  let pos = 0;
  function white() {
    while (pos < text.length && " \t\r\n".includes(text[pos])) pos++;
  }
  function string() {
    requireValid(text[pos] === '"');
    const start = pos++;
    while (pos < text.length) {
      const ch = text[pos++];
      if (ch === '"') return JSON.parse(text.slice(start, pos));
      if (ch === "\\") { requireValid(pos < text.length); pos++; }
    }
    requireValid(false);
  }
  function value(depth) {
    requireValid(depth <= 16); white();
    const ch = text[pos];
    if (ch === '"') return string();
    if (ch === "{") {
      const out = Object.create(null);
      pos++; white();
      if (text[pos] === "}") { pos++; return out; }
      let count=0;
      while (true) {
        white();const key=string();
        requireValid(!own(out,key) && ++count<=128);
        white();requireValid(text[pos++]===":");
        out[key]=value(depth+1);white();
        if (text[pos]==="}") { pos++;return out; }
        requireValid(text[pos++]===",");
      }
    }
    if (ch === "[") {
      const out=[];pos++;white();
      if (text[pos]==="]") { pos++;return out; }
      while (true) {
        requireValid(out.length<MAX_ROWS);
        out.push(value(depth+1));white();
        if (text[pos]==="]") { pos++;return out; }
        requireValid(text[pos++]===",");
      }
    }
    for (const [token, v] of [["true",true],["false",false],["null",null]]) {
      if (text.startsWith(token,pos)) { pos+=token.length;return v; }
    }
    const number=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
    number.lastIndex=pos;
    const match=number.exec(text);
    requireValid(match!==null);
    const token=match[0];pos+=token.length;
    if (/[.eE]/.test(token)) {
      requireValid(token.length<=512);
      const n=Number(token);requireValid(Number.isFinite(n));return n;
    }
    requireValid(token.length<=17);
    const n=BigInt(token);requireValid(n>=-MAX_SAFE && n<=MAX_SAFE);return n;
  }
  const req=value(0);white();requireValid(pos===text.length);
  return exact(req,["columns","before","after","weights"]);
}

function text(value,limit,nonblank=false) {
  requireValid(typeof value==="string" && value.length<=limit);
  for (const ch of value) {
    const cp=ch.codePointAt(0);requireValid(cp<0xD800 || cp>0xDFFF);
  }
  requireValid(encoder.encode(value).length<=limit);
  if (nonblank) requireValid(!/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(value));
  return value;
}
function arr(v,max) {requireValid(Array.isArray(v) && v.length<=max);return v;}
// Python strings compare by Unicode scalar code point rather than UTF-16 units.
function cmp(a,b) {
  const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
  return x.length-y.length;
}
function sides(v) {
  const rows=new Map();let n=0;
  for(const r of arr(v,MAX_STRATA)) {
    exact(r,["stratum_id","rows"]);const id=text(r.stratum_id,128,true);
    requireValid(!rows.has(id));const data=arr(r.rows,MAX_ROWS);
    n+=data.length;requireValid(n<=MAX_ROWS);rows.set(id,data);
  }
  requireValid(rows.size>0);return [rows,n];
}
function weightMap(v) {
  const out=new Map();
  for(const r of arr(v,MAX_STRATA)) {
    exact(r,["stratum_id","weight"]);const id=text(r.stratum_id,128,true);
    requireValid(!out.has(id)&&typeof r.weight==="bigint"&&r.weight>=0n&&r.weight<=MAX_WEIGHT);
    out.set(id,r.weight);
  }
  requireValid([...out.values()].reduce((a,b)=>a+b,0n)>0n);return out;
}

function scalar(v) {
  if(v===null||typeof v==="boolean")return;
  if(typeof v==="bigint") {requireValid(v>=-MAX_SAFE&&v<=MAX_SAFE);return;}
  if(typeof v==="number") {requireValid(Number.isFinite(v));return;}
  text(v,4096);
}
// Python-style compact floating spelling for byte budgeting. Rate arithmetic
// never depends on a floating row value. At very rare shortest-repr ties the
// runtime spelling can differ; cross-language acceptance is not claimed
// outside the tested mathematical projection and supported input fixtures.
function floatToken(v) {
  if(Object.is(v,-0))return "-0.0";
  if(v===0)return "0.0";
  const sign=v<0?"-":"";
  const raw=Math.abs(v).toString().toLowerCase();
  const [mant,expToken]=raw.split("e");
  const point=mant.indexOf(".");
  let exponent=(expToken?Number(expToken):0)+(point>=0?point:mant.length)-1;
  let digits=mant.replace(".","");
  while(digits.length>1&&digits[0]==="0"){digits=digits.slice(1);exponent--;}
  digits=digits.replace(/0+$/,"");
  if(exponent<-4||exponent>=16) {
    return sign+digits[0]+(digits.length>1?"."+digits.slice(1):"")+"e"+(exponent<0?"-":"+")+
      String(Math.abs(exponent)).padStart(2,"0");
  }
  if(exponent<0)return sign+"0."+"0".repeat(-exponent-1)+digits;
  const place=exponent+1;
  return sign+(digits.length<=place?digits+"0".repeat(place-digits.length)+".0":
    digits.slice(0,place)+"."+digits.slice(place));
}
function scalarToken(v) {
  return typeof v==="bigint"?String(v):typeof v==="number"?floatToken(v):JSON.stringify(v);
}
function profile(rows,columns) {
  const names=new Set(columns);let budget=1048576;
  const counts=columns.map(column=>({column,denominator:rows.length,absent:0,null:0,observed:0,unobserved:0}));
  for(const row of rows) {
    requireValid(obj(row)&&Object.keys(row).length<=128);
    const tokens=[];
    for(const key of Object.keys(row)) {
      text(key,128);names.add(key);requireValid(names.size<=128);scalar(row[key]);
      tokens.push(JSON.stringify(key)+":"+scalarToken(row[key]));
    }
    budget-=encoder.encode("{"+tokens.join(",")+"}").length;requireValid(budget>=0);
    for(const c of counts) {
      if(!own(row,c.column)){c.absent++;c.unobserved++;}
      else if(row[c.column]===null){c.null++;c.unobserved++;}
      else c.observed++;
    }
  }
  return {rows:rows.length,column_counts:counts};
}
function gcd(a,b){while(b){const t=a%b;a=b;b=t;}return a;}
function frac(n,d) {
  if(d===0n)return null;
  const g=gcd(n,d);return {numerator:n/g,denominator:d/g};
}
function add(a,b){return frac(a.numerator*b.denominator+b.numerator*a.denominator,a.denominator*b.denominator);}
const zero=()=>({numerator:0n,denominator:1n});
function direction(b,a) {
  if(b===null||a===null)return "unavailable";
  const d=a.numerator*b.denominator-b.numerator*a.denominator;
  return d>0n?"increased":d<0n?"decreased":"unchanged";
}
function same(a,b){return a.numerator*b.denominator===b.numerator*a.denominator;}
function pair(b,a){return {before:b,after:a,direction:direction(b,a)};}

export function audit(columns,before,after,weights) {
  arr(columns,32);requireValid(columns.length>0);columns.forEach(c=>text(c,128));
  requireValid(new Set(columns).size===columns.length);
  const [b,bn]=sides(before),[a,an]=sides(after),w=weightMap(weights);
  requireValid(b.size===a.size&&b.size===w.size&&[...b.keys()].every(k=>a.has(k)&&w.has(k)));
  const total=[...w.values()].reduce((a,b)=>a+b,0n);
  const unavailable=[],zeroWeight=[],strata=[];
  for(const id of [...w.keys()].sort(cmp)) {
    const left=profile(b.get(id),columns),right=profile(a.get(id),columns),weight=w.get(id);
    if(weight===0n)zeroWeight.push(id);
    else if(!left.rows||!right.rows)unavailable.push({stratum_id:id,before_empty:!left.rows,after_empty:!right.rows});
    strata.push({stratum_id:id,weight:Number(weight),before:left,after:right});
  }
  const available=unavailable.length===0, reports=[];
  let pooledOK=true,stdOK=true;
  for(let idx=0;idx<columns.length;idx++){
    const totals={},rates={},standardized={};
    for(const [label,n] of [["before",bn],["after",an]]) {
      totals[label]={};rates[label]={};standardized[label]={};
      for(const k of STATES) {
        const count=strata.reduce((sum,s)=>sum+s[label].column_counts[idx][k],0);
        totals[label][k]=count;rates[label][k]=frac(BigInt(count),BigInt(n));
        standardized[label][k]=available?strata.filter(s=>s.weight>0).reduce((sum,s)=>add(sum,
          frac(BigInt(s.weight)*BigInt(s[label].column_counts[idx][k]),total*BigInt(s[label].rows))),zero()):null;
      }
      const t=totals[label];
      pooledOK=pooledOK&&t.absent+t.null+t.observed===n&&t.unobserved===t.absent+t.null;
      if(available){const z=standardized[label];stdOK=stdOK&&same(add(add(z.absent,z.null),z.observed),frac(1n,1n))
        &&same(z.unobserved,add(z.absent,z.null));}
    }
    const metrics={};
    for(const k of STATES) {
      const crude=pair(rates.before[k],rates.after[k]),std=pair(standardized.before[k],standardized.after[k]);
      const unavailableDir=crude.direction==="unavailable"||std.direction==="unavailable";
      const reversal=unavailableDir?null:((crude.direction==="increased"&&std.direction==="decreased")||
        (crude.direction==="decreased"&&std.direction==="increased"));
      metrics[k]={pooled:crude,standardized:std,true_reversal:reversal};
    }
    reports.push({column:columns[idx],pooled_counts:{before:{denominator:bn,...totals.before},
      after:{denominator:an,...totals.after}},metrics});
  }
  const conservation={pooled_column_counts:pooledOK,stratum_rows:strata.reduce((n,s)=>n+s.before.rows,0)===bn&&
    strata.reduce((n,s)=>n+s.after.rows,0)===an,reference_weight_total:strata.reduce((n,s)=>n+BigInt(s.weight),0n)===total};
  if(available)conservation.standardized_rate_partition=stdOK;
  requireValid(Object.values(conservation).every(Boolean));
  return {schema:"pocket.lattice.l06-b.stratum_standardized_missingness.v1",scope:"supplied_synthetic_snapshots_only",
    observation_only:true,causal_effect_verified:false,source_completeness_verified:false,statistical_significance_verified:false,
    rows_before:bn,rows_after:an,reference_total_weight:Number(total),standardization_available:available,
    unavailable_positive_weight_strata:unavailable,zero_weight_strata:zeroWeight,strata,columns:reports,conservation};
}

// Output exact BigInt JSON integer tokens; JSON.stringify alone cannot handle
// BigInt, Number coercion would lose precision. This serializer sees only the
// internally produced bounded result, never an executable input object.
export function serialize(v) {
  if(typeof v==="bigint")return v.toString();
  if(Array.isArray(v))return "["+v.map(serialize).join(",")+"]";
  if(obj(v))return "{"+Object.keys(v).sort(cmp).map(k=>JSON.stringify(k)+":"+serialize(v[k])).join(",")+"}";
  return JSON.stringify(v);
}
