import {readSync} from "node:fs";
import {MAX_INPUT,encode} from "./encode.mjs";
try{
 const b=Buffer.alloc(MAX_INPUT+1);let used=0;
 while(used<b.length){const n=readSync(0,b,used,b.length-used,null);if(!n)break;used+=n;}
 if(used>MAX_INPUT)throw Error("size");
 const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(b.subarray(0,used));
 process.stdout.write(JSON.stringify(await encode(text))+"\n");
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded typed table encode request."}}\n');process.exitCode=2;}
