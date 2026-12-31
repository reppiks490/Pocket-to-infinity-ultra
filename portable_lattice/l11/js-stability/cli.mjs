/** Fixed local Node stdin CLI. The reusable ES module has no Node-specific imports. */
import {audit,decode,canonical,MAX_INPUT_BYTES} from './stability.mjs';
try{
 if(process.argv.length!==2)throw new Error('No arguments accepted');
 let size=0;const chunks=[];
 for await(const chunk of process.stdin){size+=chunk.length;if(size>MAX_INPUT_BYTES)throw new Error('Input bound');chunks.push(chunk);}
 const bytes=Buffer.concat(chunks,size);
 const result=await audit(decode(bytes));
 process.stdout.write(canonical(result,true)+'\n');
}catch{
 process.stderr.write('{"error":"INVALID_STABILITY_REQUEST"}\n');process.exitCode=2;
}
