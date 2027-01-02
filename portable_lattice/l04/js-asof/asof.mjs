/* Independent pure ECMAScript complete point-in-time retrieval. */
export const MAX_BYTES=4194304;
function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded synthetic retrieval request.");
}
const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
const isObject = obj => obj !== null && typeof obj === "object" && !Array.isArray(obj);

/* JSON.parse loses duplicate keys. This limited grammar retains exact duplicate
 * checks. Numbers permitted only as safe signed integer tokens; no decimal/exponent. Standard JSON
 * strings still use JSON.parse on one string token after lexical scanning.
 */
export function decodeRequest(text) {
  requireValid(typeof text === "string" && text.length <= MAX_BYTES &&
               new TextEncoder().encode(text).length <= MAX_BYTES);
  let cursor = 0; const number=/-?(?:0|[1-9][0-9]*)/y;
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
        requireValid(arr.length < 10000);
        arr.push(value(depth + 1));
        white();
        if (text[cursor] === "]") { cursor++; return arr; }
        requireValid(text[cursor++] === ",");
      }
    }
    for (const [token, parsed] of [["true", true], ["false", false], ["null", null]]) {
      if (text.startsWith(token, cursor)) { cursor += token.length; return parsed; }
    }
    number.lastIndex=cursor;const match=number.exec(text);
    requireValid(match!==null && match[0].length<=17);
    const n=Number(match[0]);requireValid(Number.isSafeInteger(n));
    cursor+=match[0].length;return n===0?0:n; // decimal and exponent suffix fail grammar
  }
  const req = value(0);
  white();
  requireValid(cursor === text.length && isObject(req) &&
               keys(req, ["revisions","effective_at","known_at"]));
  return req;
}

const keys=(x,ks)=>isObject(x)&&Object.keys(x).length===ks.length&&ks.every(k=>own(x,k));
function timestamp(s){
  requireValid(typeof s==="string"&&s.length===20);
  const m=/^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z$/.exec(s);
  requireValid(m!==null);
  const [y,mo,d,h,mi,sec]=m.slice(1).map(Number);
  const leap=y%4===0&&(y%100!==0||y%400===0),days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];
  requireValid(y>=1&&mo>=1&&mo<=12&&d>=1&&d<=days[mo-1]&&h<=23&&mi<=59&&sec<=59);return s;
}
function str(v,n,nonblank=false){
  requireValid(typeof v==="string"&&Array.from(v).length<=n);
  for(const c of v){const cp=c.codePointAt(0);requireValid(cp<0xd800||cp>0xdfff);}
  requireValid(!nonblank||!/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(v));return v;
}
function scalar(v){
  if(v===null||typeof v==="boolean")return v;
  if(typeof v==="number"){requireValid(Number.isSafeInteger(v));return v;}
  return str(v,4096);
}
function cpSort(a,b){
  const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;
}
// Text-only public boundary preserves strict lexical number validation.
export function retrieve(text){
  const req=decodeRequest(text);
  const effective_at=timestamp(req.effective_at),known_at=timestamp(req.known_at);
  requireValid(Array.isArray(req.revisions)&&req.revisions.length<=10000);
  const counts={input:req.revisions.length,selected:0,rejected:0,excluded:0,excluded_effective:0,excluded_recorded:0,excluded_both:0,superseded:0};
  const seen=new Set(),coords=new Set(),best=new Map();
  for(const row of req.revisions){
    requireValid(keys(row,["entity_id","revision_id","effective_at","recorded_at","payload"]));
    const id=str(row.entity_id,256,true),rev=str(row.revision_id,256,true),eff=timestamp(row.effective_at),rec=timestamp(row.recorded_at);
    const p=row.payload;requireValid(isObject(p)&&Object.keys(p).length<=64);
    for(const [k,v] of Object.entries(p)){str(k,256);scalar(v);}
    const coord=JSON.stringify([id,eff,rec]);requireValid(!seen.has(rev)&&!coords.has(coord));seen.add(rev);coords.add(coord);
    const ef=eff>effective_at,rf=rec>known_at;
    if(ef||rf){counts.excluded++;counts[ef&&rf?"excluded_both":ef?"excluded_effective":"excluded_recorded"]++;continue;}
    const prior=best.get(id);if(prior)counts.superseded++;
    if(!prior||eff>prior.effective_at||(eff===prior.effective_at&&rec>prior.recorded_at))best.set(id,row);
  }
  const selected=Array.from(best.keys()).sort(cpSort).map(k=>best.get(k));counts.selected=selected.length;
  requireValid(counts.selected+counts.superseded+counts.excluded===counts.input&&counts.excluded_effective+counts.excluded_recorded+counts.excluded_both===counts.excluded);
  return {effective_at,known_at,selected,counts};
}
