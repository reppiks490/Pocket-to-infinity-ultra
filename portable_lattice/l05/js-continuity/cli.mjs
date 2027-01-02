import {readSync} from 'node:fs';
import {MAX_BYTES,MAX_OUTPUT,parseRequest,continuity} from './continuity.mjs';
try{
 const b=Buffer.alloc(MAX_BYTES+1);let len=0;
 while(len<b.length){const n=readSync(0,b,len,b.length-len,null);if(!n)break;len+=n}
 if(len>MAX_BYTES)throw Error();
 const result=JSON.stringify(continuity(parseRequest(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(b.subarray(0,len)))))+'\n';
 if(Buffer.byteLength(result)>MAX_OUTPUT)throw Error();
 process.stdout.write(result);
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L05 continuity request."}}\n');process.exitCode=2}
