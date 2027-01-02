import {replay,decode,canonical,MAX_INPUT_BYTES} from './replay.mjs';
try{
 if(process.argv.length!==2)throw Error();
 let n=0;const chunks=[];for await(const c of process.stdin){n+=c.length;if(n>MAX_INPUT_BYTES)throw Error();chunks.push(c);}
 const raw=Buffer.concat(chunks,n),r=await replay(decode(raw));
 const hash=await globalThis.crypto.subtle.digest('SHA-256',raw);r.request_sha256=[...new Uint8Array(hash)].map(x=>x.toString(16).padStart(2,'0')).join('');
 const out=canonical(r,false);if(Buffer.byteLength(out)>MAX_INPUT_BYTES)throw Error();process.stdout.write(out+'\n');
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid exact L02 replay request."}}\n');process.exitCode=2;}
