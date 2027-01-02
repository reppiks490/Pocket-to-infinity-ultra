/* Fixed stdin/stdout adapter for the pure exact ES module. */
import { readSync } from "node:fs";
import { MAX_BYTES, decodeRequest, audit, serialize } from "./stratum_audit.mjs";
try {
  const buf=Buffer.alloc(MAX_BYTES+1);let used=0;
  while(used<buf.length){const n=readSync(0,buf,used,buf.length-used,null);if(!n)break;used+=n;}
  if(used>MAX_BYTES)throw new RangeError("Input limit.");
  const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(buf.subarray(0,used));
  const req=decodeRequest(text);
  const result=serialize(audit(req.columns,req.before,req.after,req.weights));
  if(new TextEncoder().encode(result).length>4*1024*1024)throw new RangeError("Output limit.");
  process.stdout.write(result+"\n");
} catch {
  process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded two-snapshot stratum missingness request."}}\n');
  process.exitCode=2;
}
