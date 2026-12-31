/* Pure bounded exact static dictionary renderer. */
export const MAX_BYTES=262144;
function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded synthetic dictionary request.");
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
        requireValid(arr.length < 128);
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
    requireValid(match!==null && match[0].length<=11);
    const n=Number(match[0]);requireValid(Number.isSafeInteger(n)&&n>=0&&n<=1000000000);
    cursor+=match[0].length;return n===0?0:n; // decimal and exponent suffix fail grammar
  }
  const req = value(0);
  white();
  requireValid(cursor === text.length && isObject(req) &&
               keys(req, ["fields","column_counts"]));
  return req;
}

const keys=(x,ks)=>isObject(x)&&Object.keys(x).length===ks.length&&ks.every(k=>own(x,k));
const encoder=new TextEncoder();
const HEADERS=["Field name","Declared type","Description","Unit","Contract required","Observed required","Observed non-null","Absent","Null","Observed"];
const EXPLANATION="Contract required is a supplied declaration. Observed required means the key was present in every supplied row, including explicit null. Observed non-null means a non-null value was present in every supplied row. Neither observation proves a contract, future completeness, or declared type validity.";
function text(v,max,nonempty=false){
 requireValid(typeof v==="string"&&encoder.encode(v).length<=max&&!/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(v));
 requireValid(!nonempty||!/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(v));return v;
}
function count(v){requireValid(typeof v==="number"&&Number.isInteger(v)&&v>=0&&v<=1000000000);return v;}
function optional(o,required,extra){
 requireValid(isObject(o)&&required.every(k=>own(o,k))&&Object.keys(o).every(k=>required.includes(k)||k===extra));
}
const escape=v=>v.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#x27;");
const label=v=>v===null?"Not observed (no rows)":v?"Yes":"No";
const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),x=>x.toString(16).padStart(2,"0")).join("");
export async function render(raw){
 requireValid(raw instanceof Uint8Array&&raw.byteLength<=MAX_BYTES);
 const req=decodeRequest(new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(raw)),f=req.fields,c=req.column_counts;
 requireValid(Array.isArray(f)&&f.length>=1&&f.length<=128&&Array.isArray(c)&&c.length===f.length);
 const data=new Map();let denominator=null;
 for(const row of c){
  optional(row,["column","denominator","absent","null","observed"],"unobserved");const name=text(row.column,128,true);
  const n=count(row.denominator),a=count(row.absent),z=count(row.null),o=count(row.observed);
  requireValid(!data.has(name)&&n===a+z+o&&(!own(row,"unobserved")||count(row.unobserved)===a+z)&&(denominator===null||denominator===n));
  denominator=n;data.set(name,{n,a,z,o});
 }
 const seen=new Set(),rows=[];
 for(const field of f){
  optional(field,["name","type","description","required"],"unit");const name=text(field.name,128,true);
  requireValid(!seen.has(name)&&data.has(name)&&typeof field.required==="boolean");seen.add(name);const {n,a,z,o}=data.get(name);
  rows.push({name,type:text(field.type,128,true),description:text(field.description,4096,true),unit:text(own(field,"unit")?field.unit:"",128),
   contract_required:field.required,observed_required:n?a===0:null,observed_nonnull:n?o===n:null,denominator:n,absent:a,null:z,observed:o});
 }
 const caption="Declared fields and observed availability ("+denominator+" supplied rows)",tableRows=[],plainRows=[];
 for(const r of rows){
  const cells=[r.name,r.type,r.description,r.unit||"Not specified",label(r.contract_required),label(r.observed_required),label(r.observed_nonnull),...["absent","null","observed"].map(k=>r[k]+" / "+r.denominator)];
  const e=cells.map(escape);tableRows.push('<tr><th scope="row">'+e[0]+'</th>'+e.slice(1).map(v=>"<td>"+v+"</td>").join("")+"</tr>");
  plainRows.push(cells.join("\t"));
 }
 const html='<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Data dictionary</title></head><body><main><h1>Data dictionary</h1><p>'+escape(EXPLANATION)+'</p><table><caption>'+escape(caption)+'</caption><thead><tr>'+HEADERS.map(h=>'<th scope="col">'+escape(h)+'</th>').join("")+'</tr></thead><tbody>'+tableRows.join("")+'</tbody></table></main></body></html>\n';
 const plain=["Data dictionary",caption,EXPLANATION,HEADERS.join("\t"),...plainRows].join("\n")+"\n";
 return {schema:"pocket.lattice.l13.data_dictionary.v1",scope:"supplied_contract_and_column_counts_only",field_count:rows.length,denominator,count_conservation_verified:true,rows,html,html_sha256:await sha(encoder.encode(html)),text:plain,text_sha256:await sha(encoder.encode(plain)),request_sha256:await sha(raw)};
}
