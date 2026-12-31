import {readSync} from "node:fs";
import {MAX_BYTES,render} from "./renderer.mjs";
try{
 const b=Buffer.alloc(MAX_BYTES+1);let used=0;
 while(used<b.length){const n=readSync(0,b,used,b.length-used,null);if(!n)break;used+=n;}
 if(used>MAX_BYTES)throw Error("size");
 process.stdout.write(JSON.stringify(await render(b.subarray(0,used)))+"\n");
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded dictionary and conserving column counts."}}\n');process.exitCode=2;}
