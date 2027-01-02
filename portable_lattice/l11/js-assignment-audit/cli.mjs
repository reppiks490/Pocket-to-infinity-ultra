import {readSync} from "node:fs";
import {MAX_INPUT_BYTES,assignmentAudit} from "./assignment.mjs";
try{
 const b=Buffer.alloc(MAX_INPUT_BYTES+1);let used=0;
 while(used<b.length){const n=readSync(0,b,used,b.length-used,null);if(!n)break;used+=n;}
 if(used>MAX_INPUT_BYTES)throw Error("size");
 process.stdout.write(JSON.stringify(await assignmentAudit(b.subarray(0,used)))+"\n");
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded synthetic assignment request."}}\n');process.exitCode=2;}
