/** Fixed local Node stdin JSON CLI, no operation dispatch. */
import {impact,decode,canonical,InvalidGraph,MAX_INPUT_BYTES} from './lineage.mjs';
try{
 if(process.argv.length!==2)throw new TypeError('No arguments accepted');
 const chunks=[];let size=0;
 for await(const chunk of process.stdin){size+=chunk.length;if(size>MAX_INPUT_BYTES)throw new TypeError('Input byte bound');chunks.push(chunk);}
 const value=await impact(decode(Buffer.concat(chunks,size)));
 process.stdout.write(canonical(value,true)+'\n');
}catch(err){
 const error=err instanceof InvalidGraph?{code:'INVALID_GRAPH',message:'Declared graph failed integrity audit; no reachability result.'}:
 {code:'INVALID_INPUT',message:'Expected valid bounded graph and change declarations.'};
 process.stderr.write(canonical({error},true)+'\n');process.exitCode=2;
}
