import {readSync} from 'node:fs';
import {MAX_INPUT_BYTES,parseRequest,timeline} from './timeline.mjs';
try {
 const buf=Buffer.alloc(MAX_INPUT_BYTES+1);let length=0;
 while(length<buf.length){const n=readSync(0,buf,length,buf.length-length,null);if(!n)break;length+=n}
 if(length>MAX_INPUT_BYTES)throw new Error('INVALID_INPUT');
 const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(buf.subarray(0,length));
 const output=JSON.stringify(timeline(parseRequest(text)))+'\n';
 if(Buffer.byteLength(output)>8*1024*1024)throw new Error('INVALID_INPUT');
 process.stdout.write(output);
} catch {
 process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L04-C timeline projection request."}}\n');
 process.exitCode=2;
}
