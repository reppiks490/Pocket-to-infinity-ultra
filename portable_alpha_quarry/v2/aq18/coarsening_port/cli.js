"use strict";
const fs=require("node:fs"),a=require("./coarsening.js");
try{
 const chunks=[];let n=0;
 while(true){const b=Buffer.alloc(Math.min(16384,a.MAX_BYTES+1-n));const read=fs.readSync(0,b,0,b.length,null);if(read===0)break;n+=read;if(n>a.MAX_BYTES)throw new Error("input_limit");chunks.push(b.subarray(0,read));}
 let raw;try{raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));}catch{throw new Error("invalid_request");}
 process.stdout.write(a.canonical(a.aggregateJSON(raw))+"\n");
}catch(e){process.stdout.write(a.canonical({error:e instanceof Error?e.message:"invalid_request"})+"\n");process.exitCode=2;}
