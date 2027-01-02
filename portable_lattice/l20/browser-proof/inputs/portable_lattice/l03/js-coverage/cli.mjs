import {audit,MAX_BYTES} from "./grid.mjs";
// Strict JSON parser for the fixed envelope: duplicates and lexical floating numbers refused.
function strictParse(s){
  let p=0;
  function space(){while(p<s.length&&" \t\r\n".includes(s[p]))p++;}
  function bad(){throw new Error("invalid_json");}
  function string(){
    if(s[p]!=='"')bad();const start=p++;
    while(p<s.length){
      const c=s[p++];if(c==='"')return JSON.parse(s.slice(start,p));
      if(c==="\\"){if(p>=s.length)bad();p++;}
    }
    bad();
  }
  function value(depth){
    if(depth>64)bad();space();const c=s[p];
    if(c==='"')return string();
    if(c==="{"){
      p++;space();const o=Object.create(null);
      if(s[p]==="}"){p++;return o;}
      for(;;){
        space();const k=string();if(Object.hasOwn(o,k))bad();
        space();if(s[p++]!==":")bad();o[k]=value(depth+1);space();
        const sep=s[p++];if(sep==="}")return o;if(sep!==",")bad();
      }
    }
    if(c==="["){
      p++;space();const a=[];
      if(s[p]==="]"){p++;return a;}
      for(;;){a.push(value(depth+1));space();const sep=s[p++];if(sep==="]")return a;if(sep!==",")bad();}
    }
    for(const [literal,x] of [["true",true],["false",false],["null",null]]){
      if(s.startsWith(literal,p)){p+=literal.length;return x;}
    }
    const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(p,p+12));
    if(m&&m[0].length<=10){p+=m[0].length;return Number(m[0]);}
    bad();
  }
  const result=value(0);space();if(p!==s.length)bad();return result;
}
try{
  const chunks=[];let size=0;
  for await(const chunk of process.stdin){size+=chunk.length;if(size>MAX_BYTES)throw new Error("oversize");chunks.push(chunk);}
  const raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));
  const r=audit(strictParse(raw));process.stdout.write(JSON.stringify(r)+"\n");
}catch{
  process.stdout.write('{"error":"invalid_grid_request"}\n');process.exitCode=2;
}

