"use strict";
const fs=require("node:fs"),a=require("./assignment.js");
try{
  const chunks=[];let n=0;
  while(true){const b=Buffer.alloc(Math.min(8192,a.MAX_BYTES+1-n));const read=fs.readSync(0,b,0,b.length,null);if(read===0)break;n+=read;if(n>a.MAX_BYTES)throw new Error("invalid_request");chunks.push(b.subarray(0,read));}
  const raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));
  const result=a.solveJSON(raw);process.stdout.write(JSON.stringify(result)+"\n");
}catch(e){process.stdout.write('{"error":"invalid_request"}\n');process.exitCode=2;}
