// Verify original synthetic silent WAV bytes and per-frame cue counts.
import fs from "node:fs";
import crypto from "node:crypto";
const vectors=JSON.parse(fs.readFileSync(0,"utf8")),out=[];
const gcd=(a,b)=>b?gcd(b,a%b):a;
function q(n,d){const g=gcd(n,d);return d/g===1?String(n/g):String(n/g)+"/"+String(d/g)}
for(const v of vectors){
  const b=Buffer.from(v.wav_base64,"base64"),m=v.metadata,c=v.cues;
  const dataSize=m.frames*m.channels*m.sample_width,pad=dataSize%2;
  if(b.toString("ascii",0,4)!=="RIFF"||b.readUInt32LE(4)!==b.length-8||b.toString("ascii",8,16)!=="WAVEfmt "||
     b.readUInt32LE(16)!==16||b.readUInt16LE(20)!==1||b.readUInt16LE(22)!==m.channels||
     b.readUInt32LE(24)!==m.sample_rate||b.readUInt32LE(28)!==m.sample_rate*m.channels*m.sample_width||
     b.readUInt16LE(32)!==m.channels*m.sample_width||b.readUInt16LE(34)!==8*m.sample_width||
     b.toString("ascii",36,40)!=="data"||b.readUInt32LE(40)!==dataSize||b.length!==44+dataSize+pad)throw Error("header");
  const raw=b.subarray(44,44+dataSize);
  if(!raw.every(x=>x===(m.sample_width===1?128:0)) || (pad&&b[b.length-1]!==0))throw Error("silent bytes");
  const counts=Array.from({length:m.frames},(_,f)=>c.filter(x=>x.start_frame<=f&&f<x.end_frame).length);
  const covered=counts.filter(x=>x>0).length,overlap=counts.filter(x=>x>1).length;
  out.push({id:v.id,wav_sha256:crypto.createHash("sha256").update(b).digest("hex"),frames:m.frames,
    duration_seconds:q(m.frames,m.sample_rate),covered_frames:covered,overlap_frames:overlap,uncovered_frames:m.frames-covered});
}
console.log(JSON.stringify(out));
