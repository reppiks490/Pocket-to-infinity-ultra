import {readSync} from 'node:fs';
import {MAX_BYTES,audit,parseRequest} from './graph_audit.mjs';
try{const b=Buffer.alloc(MAX_BYTES+1);let len=0;while(len<b.length){const n=readSync(0,b,len,b.length-len,null);if(!n)break;len+=n}if(len>MAX_BYTES)throw Error();const result=await audit(parseRequest(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(b.subarray(0,len))));process.stdout.write(JSON.stringify(result)+'\n')}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L17 lineage audit request."}}\n');process.exitCode=2}
