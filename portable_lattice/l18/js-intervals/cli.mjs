import {audit,MAX_BYTES} from "./closed_bounds.mjs";
function strictParse(s){
 let p=0;const bad=()=>{throw new Error("invalid_json");};
 const ws=()=>{while(p<s.length&&" \t\r\n".includes(s[p]))p++;};
 function str(){if(s[p]!=='"')bad();const start=p++;while(p<s.length){const c=s[p++];if(c==='"')return JSON.parse(s.slice(start,p));if(c==="\\"){if(p>=s.length)bad();p++;}}bad();}
 function value(depth){
  if(depth>16)bad();ws();const c=s[p];
  if(c==='"')return str();
  if(c==="{"){p++;ws();const o=Object.create(null);if(s[p]==="}"){p++;return o;}for(;;){ws();const k=str();if(Object.hasOwn(o,k)||Object.keys(o).length>=16)bad();ws();if(s[p++]!==":")bad();o[k]=value(depth+1);ws();const x=s[p++];if(x==="}")return o;if(x!==",")bad();}}
  if(c==="["){p++;ws();const a=[];if(s[p]==="]"){p++;return a;}for(;;){if(a.length>=2000)bad();a.push(value(depth+1));ws();const x=s[p++];if(x==="]")return a;if(x!==",")bad();}}
  // Only supplied strings are semantically allowed; retain booleans/null for schema refusal.
  for(const [t,v] of [["true",true],["false",false],["null",null]])if(s.startsWith(t,p)){p+=t.length;return v;}
  bad();
 }
 const r=value(0);ws();if(p!==s.length)bad();return r;
}
try{
 const chunks=[];let n=0;for await(const chunk of process.stdin){n+=chunk.length;if(n>MAX_BYTES)throw Error("oversize");chunks.push(chunk);}
 const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));
 process.stdout.write(JSON.stringify(audit(strictParse(text)))+"\n");
}catch{
 process.stdout.write('{"error":"invalid_closed_bounds_request"}\n');process.exitCode=2;
}

