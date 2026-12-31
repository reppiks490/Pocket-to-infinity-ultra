import {audit,canonical,parseRequest,hashBytes,MAX_BYTES} from './variable.mjs';
try{
 if(process.argv.length!==2)throw Error();let n=0;const chunks=[];
 for await(const c of process.stdin){n+=c.length;if(n>MAX_BYTES)throw Error();chunks.push(c);}
 const raw=Buffer.concat(chunks,n),r=await audit(parseRequest(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw)));
 r.request_sha256=await hashBytes(raw);const out=canonical(r);if(Buffer.byteLength(out)>16*1024*1024)throw Error();process.stdout.write(out+'\n');
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected valid variable capacity request."}}\n');process.exitCode=2;}
