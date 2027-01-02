import {readSync} from "node:fs";
import {MAX_BYTES,decodeRequest,impact} from "./impact.mjs";
try {
  const b=Buffer.alloc(MAX_BYTES+1);let used=0;
  while(used<b.length){const n=readSync(0,b,used,b.length-used,null);if(!n)break;used+=n;}
  if(used>MAX_BYTES)throw Error("size");
  const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(b.subarray(0,used));
  process.stdout.write(JSON.stringify(impact(decodeRequest(text)))+"\n");
} catch {process.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');process.exitCode=2;}
