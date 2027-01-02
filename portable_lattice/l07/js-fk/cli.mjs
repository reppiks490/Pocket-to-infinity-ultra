import {audit,decode,canonical,MAX_INPUT_BYTES} from './fk.mjs';
try{if(process.argv.length!==2)throw Error();let n=0;const chunks=[];for await(const c of process.stdin){n+=c.length;if(n>MAX_INPUT_BYTES)throw Error();chunks.push(c);}
process.stdout.write(canonical(audit(decode(Buffer.concat(chunks,n))),true)+'\n');
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L07 foreign-key audit request."}}\n');process.exitCode=2;}
