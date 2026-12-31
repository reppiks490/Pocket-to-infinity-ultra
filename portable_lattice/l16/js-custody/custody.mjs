/* Fixed exact-byte custody verifier. No Node imports. */
import {quarantine} from "../js-quarantine/quarantine.mjs";
export const MAX_BYTES=16777216;const MAX_SOURCE=2097152;
function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded synthetic custody request.");
}
const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
const isObject = obj => obj !== null && typeof obj === "object" && !Array.isArray(obj);

/* JSON.parse loses duplicate keys. This limited grammar retains exact duplicate
 * checks. Numbers permitted only as safe signed integer tokens; no decimal/exponent/-0. Standard JSON
 * strings still use JSON.parse on one string token after lexical scanning.
 */
function parse(text) {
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
    requireValid(match!==null && match[0]!=="-0" && match[0].length<=17);
    const n=Number(match[0]);requireValid(Number.isSafeInteger(n));
    cursor+=match[0].length;return n; // decimal and exponent suffix fail grammar
  }
  const req = value(0);
  white();
  requireValid(cursor === text.length && isObject(req));
  return req;
}

const keys=(x,ks)=>isObject(x)&&Object.keys(x).length===ks.length&&ks.every(k=>own(x,k));
const decoder=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),x=>x.toString(16).padStart(2,"0")).join("");
const digest=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x)&&x.length===64;
function encode(b){let s="";for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(s);}
function decode(s,n){
  requireValid(typeof s==="string"&&s.length===4*Math.ceil(n/3));
  const str=atob(s);requireValid(str.length===n&&btoa(str)===s);
  return Uint8Array.from(str,x=>x.charCodeAt(0));
}
function same(a,b){
  if(a===null||b===null||typeof a!=="object"||typeof b!=="object")return typeof a===typeof b&&Object.is(a,b);
  if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>same(x,b[i]));
  return Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>own(b,k)&&same(a[k],b[k]));
}
export async function restore(text){
  const req=parse(text);requireValid(keys(req,["operation","inventory"])&&req.operation==="restore");
  const i=req.inventory;
  requireValid(keys(i,["schema","reviewed_parent_sha256","parent_zip_sha256","source_sha256","source_length","receipt","lines"]));
  requireValid(i.schema==="pocket-lattice-l16-custody-v1"&&i.reviewed_parent_sha256==="7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"&&i.parent_zip_sha256==="db58707b06e4d0edb7833baae53409119d89a1f1e0c4098beffbdb782d371a64");
  requireValid(digest(i.source_sha256)&&Number.isSafeInteger(i.source_length)&&i.source_length>=0&&i.source_length<=MAX_SOURCE&&Array.isArray(i.lines)&&i.lines.length<=10000);
  const raw=new Uint8Array(i.source_length),parts=[];let total=0;
  for(let j=0;j<i.lines.length;j++){
    const l=i.lines[j];requireValid(keys(l,["ordinal","length","sha256","classification","base64"]));
    requireValid(l.ordinal===j+1&&Number.isSafeInteger(l.length)&&l.length>=1&&l.length<=raw.length-total&&digest(l.sha256)&&["accepted","rejected"].includes(l.classification));
    const b=decode(l.base64,l.length);
    requireValid(await hash(b)===l.sha256&&!b.subarray(0,-1).includes(10)&&(j===i.lines.length-1||b[b.length-1]===10));
    raw.set(b,total);total+=b.length;parts.push(b);
  }
  requireValid(total===raw.length&&await hash(raw)===i.source_sha256);
  const q=await quarantine(raw);requireValid(!q.error&&q.input_sha256===i.source_sha256&&q.counts.lines===i.lines.length);
  const supplied=i.receipt;requireValid(keys(supplied,["input_sha256","counts","accepted","rejected"])&&Array.isArray(supplied.accepted)&&Array.isArray(supplied.rejected));
  requireValid(supplied.input_sha256===q.input_sha256&&same(supplied.counts,q.counts)&&same(supplied.rejected,q.rejected)&&supplied.accepted.length===q.accepted.length);
  for(let j=0;j<q.accepted.length;j++){
    const a=q.accepted[j],b=supplied.accepted[j];requireValid(keys(b,["line","sha256","record"])&&a.line===b.line&&a.sha256===b.sha256&&i.lines[a.line-1].classification==="accepted");
    // Validate actual accepted values, not merely projected hashes. Supported
    // scalar domain excludes float, exponent, signed zero and unsafe int tokens.
    const record=parse(decoder.decode(parts[a.line-1]));requireValid(same(record,b.record));
  }
  for(const a of q.rejected)requireValid(i.lines[a.line-1].classification==="rejected");
  return {source_base64:encode(raw),source_sha256:i.source_sha256,source_length:raw.length};
}
