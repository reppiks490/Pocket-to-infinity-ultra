import {readSync} from 'node:fs';
import {MAX_BYTES,compare,parseRequest} from './nested_shape.mjs';
try{const b=Buffer.alloc(MAX_BYTES+1);let len=0;while(len<b.length){const n=readSync(0,b,len,b.length-len,null);if(!n)break;len+=n}if(len>MAX_BYTES)throw Error();process.stdout.write(JSON.stringify(compare(parseRequest(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(b.subarray(0,len)))))+'\n')}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact typed-path JSON snapshots."}}\n');process.exitCode=2}
