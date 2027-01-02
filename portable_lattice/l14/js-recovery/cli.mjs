import {readSync} from 'node:fs';
import {MAX_WIRE,parseRequest,recover} from './recovery.mjs';
try {
 const buf=Buffer.alloc(MAX_WIRE+1);let length=0;
 while(length<buf.length){const n=readSync(0,buf,length,buf.length-length,null);if(!n)break;length+=n}
 if(length>MAX_WIRE)throw new Error('INVALID_INPUT');
 const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(buf.subarray(0,length));
 const req=parseRequest(text);
 if(!req||typeof req!=='object'||Object.keys(req).length!==1||!Object.hasOwn(req,'bundle'))throw new Error('INVALID_INPUT');
 const output=JSON.stringify(await recover(req.bundle))+'\n';
 if(Buffer.byteLength(output)>MAX_WIRE)throw new Error('INVALID_INPUT');
 process.stdout.write(output);
} catch {
 process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid supported L14-C inert chunk bundle."}}\n');
 process.exitCode=2;
}
