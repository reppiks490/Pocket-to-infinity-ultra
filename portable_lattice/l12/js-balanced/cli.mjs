import {readSync} from "node:fs";
import {MAX_BYTES,decodeRequest,balanced} from "./panel.mjs";
try{
  const bytes=Buffer.alloc(MAX_BYTES+1);let used=0;
  while(used<bytes.length){const n=readSync(0,bytes,used,bytes.length-used,null);if(!n)break;used+=n;}
  if(used>MAX_BYTES)throw Error("size");
  const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes.subarray(0,used));
  process.stdout.write(JSON.stringify(balanced(decodeRequest(text)))+"\n");
}catch{
  process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected valid bounded synthetic panel request."}}\n');
  process.exitCode=2;
}
