import {readSync} from "node:fs";
import {MAX_INPUT,quarantine} from "./quarantine.mjs";
try{
  const maxEncoded=4*Math.ceil((MAX_INPUT+1)/3)+1;
  const buffer=Buffer.alloc(maxEncoded+1);let used=0;
  while(used<buffer.length){const n=readSync(0,buffer,used,buffer.length-used,null);if(!n)break;used+=n;}
  if(used>maxEncoded)throw Error("transport limit");
  let s=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(buffer.subarray(0,used));
  if(s.endsWith("\n"))s=s.slice(0,-1);
  if(!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s)||s.length%4!==0)throw Error("base64");
  const raw=Buffer.from(s,"base64");if(raw.toString("base64")!==s)throw Error("noncanonical base64");
  const r=await quarantine(raw);
  process.stdout.write(JSON.stringify(r)+"\n"); if(r.error)process.exitCode=2;
}catch{process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded canonical base64 raw bytes."}}\n');process.exitCode=2;}
