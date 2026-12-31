import {readSync} from 'node:fs';
import {capacityAudit,parseRequest,MAX_BYTES} from './capacity.mjs';
try {
  const buf=Buffer.alloc(MAX_BYTES+1);
  let length=0;
  while(length<buf.length){
    const n=readSync(0,buf,length,buf.length-length,null);
    if(!n)break;length+=n;
  }
  if(length>MAX_BYTES)throw new Error('INVALID_INPUT');
  const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(buf.subarray(0,length));
  const output=JSON.stringify(capacityAudit(parseRequest(text)))+'\n';
  if(Buffer.byteLength(output)>16*1024*1024)throw new Error('INVALID_INPUT');
  process.stdout.write(output);
} catch {
  process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L09-C capacity projection request."}}\n');
  process.exitCode=2;
}
