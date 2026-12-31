import {readSync} from 'node:fs';
import {MAX_BYTES,MAX_OUTPUT,chain} from './chain.mjs';
import {decode} from '../js-replay/replay.mjs';
try{const b=Buffer.alloc(MAX_BYTES+1);let len=0;while(len<b.length){const n=readSync(0,b,len,b.length-len,null);if(!n)break;len+=n}if(len>MAX_BYTES)throw Error();const result=JSON.stringify(await chain(decode(b.subarray(0,len))))+'\n';if(Buffer.byteLength(result)>MAX_OUTPUT)throw Error();process.stdout.write(result)}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded ordered supplied snapshots and portable key fields."}}\n');process.exitCode=2}
