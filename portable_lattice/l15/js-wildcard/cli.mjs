import {compareJSON,MAX_BYTES} from "./wildcard.mjs";
try{
  const chunks=[];let n=0;
  for await(const chunk of process.stdin){n+=chunk.length;if(n>MAX_BYTES)throw new Error("oversize");chunks.push(chunk);}
  const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(Buffer.concat(chunks));
  process.stdout.write(JSON.stringify(compareJSON(text))+"\n");
}catch{
  process.stdout.write('{"error":"invalid_shape_request"}\n');process.exitCode=2;
}

