"use strict";
const fs=require("node:fs");
function input(){
 let chunks=[],total=0;
 for(;;){const b=Buffer.alloc(16384),n=fs.readSync(0,b,0,b.length,null);if(!n)break;
 total+=n;if(total>1048576)throw Error("input_limit");chunks.push(b.subarray(0,n));}
 return new TextDecoder("utf-8",{fatal:true}).decode(Buffer.concat(chunks));
}
// Reject duplicate members rather than relying on JSON.parse's last-member behavior.
function parsed(s){
 const out=JSON.parse(s);let i=0;
 function skip(){while(/[ \t\r\n]/.test(s[i]??"x"))i++;}
 function str(){const start=i++;while(i<s.length){const c=s[i++];if(c==="\\")i++;else if(c==='"')return JSON.parse(s.slice(start,i));}throw Error("json");}
 function visit(depth){
  if(depth>32)throw Error("depth");skip();const c=s[i];
  if(c==='"'){str();return;}
  if(c==="{"){i++;skip();const keys=new Set();if(s[i]==="}"){i++;return;}
   for(;;){skip();const k=str();if(keys.has(k))throw Error("duplicate");keys.add(k);skip();i++;visit(depth+1);skip();if(s[i++]==="}")return;}}
  if(c==="["){i++;skip();if(s[i]==="]"){i++;return;}for(;;){visit(depth+1);skip();if(s[i++]==="]")return;}}
  while(i<s.length&& !/[\s,\]\}]/.test(s[i]))i++;
 }
 visit(0);return out;
}
try{
 const {compare,toCSV}=require("./compare.js");
 if(process.argv.length>3||process.argv.length===3&&process.argv[2]!=="--csv")throw Error("args");
 const r=compare(parsed(input()));
 process.stdout.write(process.argv[2]==="--csv"?toCSV(r):JSON.stringify(r)+"\n");
}catch(e){process.stdout.write(JSON.stringify({error:e.message==="input_limit"?"input_limit":"invalid_request"})+"\n");process.exitCode=2;}
