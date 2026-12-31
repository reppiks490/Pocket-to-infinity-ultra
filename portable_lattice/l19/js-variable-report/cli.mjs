import {report} from './report.mjs';import {parseRequest,canonical,hashBytes} from '../../l09/js-variable-capacity/variable.mjs';
try{
 if(process.argv.length!==2)throw Error();const chunks=[];let n=0;for await(const c of process.stdin){n+=c.length;if(n>1048576)throw Error();chunks.push(c);}
 const raw=Buffer.concat(chunks,n),result=await report(parseRequest(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw)));result.transport_sha256=await hashBytes(raw);
 const out=canonical(result);if(Buffer.byteLength(out)>16777216)throw Error();process.stdout.write(out+'\n');
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');process.exitCode=2;}
