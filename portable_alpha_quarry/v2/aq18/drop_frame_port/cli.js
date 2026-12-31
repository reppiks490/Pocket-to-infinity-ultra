"use strict";
const fs=require('node:fs'),m=require('./drop_frame.js');
try{const chunks=[];let n=0;for(;;){const b=Buffer.alloc(Math.min(16384,m.MAX_BYTES+1-n));const len=fs.readSync(0,b,0,b.length,null);if(!len)break;chunks.push(b.subarray(0,len));n+=len;if(n>m.MAX_BYTES)throw Error();}const raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));process.stdout.write(JSON.stringify(m.convertJSON(raw))+'\n');}catch{process.stdout.write('{"error":"invalid_request"}\n');process.exitCode=2;}
