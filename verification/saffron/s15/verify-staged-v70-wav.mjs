// Compare exact reviewed staged silence-only source with exact native Python bytes.
import {readFileSync,writeFileSync,mkdtempSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const [patchPath,pyPath]=process.argv.slice(2),sha=b=>createHash('sha256').update(b).digest('hex');
const patch=readFileSync(patchPath);assert.equal(sha(patch),'d932cd32ee79db009df63ce4c8073833a943a35a7367a6e9276d51a3569c3175');
assert.equal(sha(readFileSync(pyPath)),'80360105b4b966d639e127b25331c065cfd605f3ea5e51e898bae09591b34424');
const txt=patch.toString('utf8'),a=txt.indexOf('+const enc=new TextEncoder();'),b=txt.indexOf('+const convention=',a),c=txt.indexOf('+function ascii(',b),d=txt.indexOf('+function concat(',c);
assert.ok(a>=0&&b>a&&c>b&&d>c);
const strip=s=>s.trimEnd().split('\n').map(x=>{assert.ok(x.startsWith('+'));return x.slice(1)}).join('\n')+'\n';
const source=strip(txt.slice(a,b))+strip(txt.slice(c,d))+'export {literal,silentWav};\n';
const temp=join(mkdtempSync(join(tmpdir(),'saffron-v70-wav-')),'slice.mjs');writeFileSync(temp,source);const {literal,silentWav}=await import(pathToFileURL(temp));
const rows=[];
function exact(b,a){const {sample_rate:r,channels:c,sample_width:w,frames:f}=a,n=c*w*f;
 assert.equal(b.subarray(0,4).toString(),'RIFF');assert.equal(b.readUInt32LE(4),36+n+n%2);
 assert.equal(b.subarray(8,16).toString(),'WAVEfmt ');assert.equal(b.readUInt32LE(16),16);assert.equal(b.readUInt16LE(20),1);assert.equal(b.readUInt16LE(22),c);assert.equal(b.readUInt32LE(24),r);assert.equal(b.readUInt32LE(28),r*c*w);assert.equal(b.readUInt16LE(32),c*w);assert.equal(b.readUInt16LE(34),w*8);assert.equal(b.subarray(36,40).toString(),'data');assert.equal(b.readUInt32LE(40),n);assert.equal(b.length,44+n+n%2);
 assert.ok(b.subarray(44,44+n).every(v=>v===(w===1?128:0)));if(n%2)assert.equal(b.at(-1),0)
}
const cases=[[1,1,1,1],[8000,1,1,47999],[48000,2,1,48000],[44100,1,2,47999],[48000,2,2,48000],[44100,2,2,1]].map(([sample_rate,channels,sample_width,frames])=>({sample_rate,channels,sample_width,frames}));
for(const a of cases){const raw=JSON.stringify(a),j=await silentWav(literal(raw,4096)),jb=Buffer.from(j.base64,'base64'),p=spawnSync('python3',['-B',pyPath],{input:raw,maxBuffer:2**20});assert.equal(p.status,0);assert.deepEqual(jb,p.stdout);assert.equal(j.bytes,jb.length);assert.equal(j.sha256,sha(jb));exact(jb,a);
 const wrong=Buffer.from(jb);wrong[44]^=255;assert.throws(()=>exact(wrong,a));
 rows.push({input:a,input_sha256:sha(raw),wav_sha256:sha(jb),bytes:jb.length,exact_native_bytes:true,all_samples_silent:true});
}
const raw=JSON.stringify(cases[0]),max=raw+' '.repeat(4096-Buffer.byteLength(raw));const jp=await silentWav(literal(max,4096)),pp=spawnSync('python3',['-B',pyPath],{input:max});assert.equal(pp.status,0);assert.equal(jp.sha256,sha(pp.stdout));
const bad=[max+' ',JSON.stringify({...cases[0],sample_rate:0}),JSON.stringify({...cases[0],sample_rate:48001}),JSON.stringify({...cases[0],frames:48001}),JSON.stringify({...cases[0],channels:3}),JSON.stringify({...cases[0],sample_width:true}),raw.replace('"frames":1','"frames":1,"frames":1')];
const refusals=[];for(const raw of bad){let err=null;try{await silentWav(literal(raw,4096))}catch(e){err=e.message};let p=spawnSync('python3',['-B',pyPath],{input:raw});assert.ok(err&&p.status===2);refusals.push({input_sha256:sha(raw),input_bytes:Buffer.byteLength(raw),both_refuse:true,staged_reason:err})}
console.log(JSON.stringify({grade:'actual Node execution of exact staged silence-only function and Python direct source, no audio playback or browser deployment',patch_sha256:sha(patch),slice_sha256:sha(source),node:process.version,rows,exact_4096_byte_boundary:true,refusals,wrong_sample_falsifier:true},null,2));
