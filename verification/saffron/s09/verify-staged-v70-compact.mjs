// Exact staged source slice: no registry, UI, deployment or provider invocation.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {mkdtempSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const [patchPath,pyPath]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');
const patch=readFileSync(patchPath);
assert.equal(sha(patch),'d932cd32ee79db009df63ce4c8073833a943a35a7367a6e9276d51a3569c3175');
assert.equal(sha(readFileSync(pyPath)),'52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a');
const txt=patch.toString('utf8'),a=txt.indexOf('+const enc=new TextEncoder();'),b=txt.indexOf('+function ascii(b,offset,s)',a);
assert.ok(a>=0&&b>a);
const lines=txt.slice(a,b).trimEnd().split('\n');assert.ok(lines.every(x=>x.startsWith('+')));
const source=lines.map(x=>x.slice(1)).join('\n')+'\nexport {literal,compact};\n';
const temp=join(mkdtempSync(join(tmpdir(),'saffron-v70-compact-')),'slice.mjs');writeFileSync(temp,source);
const {literal,compact}=await import(pathToFileURL(temp));
const conv="start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption";
function make(seq){let segments=[],covered=0,overlap=0;const start=Date.UTC(2024,0,1);const day=i=>new Date(start+i*864e5).toISOString().slice(0,10);for(let i=0;i<seq.length;i++){const ids=seq[i];segments.push({start:day(i),end:day(i+1),days:1,ids});covered+=ids.length>0;overlap+=ids.length>1}return {schema:"saffron-date-coverage-v1",input_sha256:"a".repeat(64),days:seq.length,covered_days:covered,overlap_days:overlap,uncovered_days:seq.length-covered,segments,convention:conv}}
const max=make(Array.from({length:129},(_,i)=>i%2?[(`A${i},é🙂e\u0301\r\n"`+'x'.repeat(128)).slice(0,126)]:[]));
const small=make([[],["a","𐀀"],["𐀀"],[]]);const raw=JSON.stringify(small);
const padded=raw+' '.repeat(524288-Buffer.byteLength(raw));
const cases=[['max129',JSON.stringify(max),true,true],['scalar-order',raw,true,true],['zero-coverage',JSON.stringify(make([[]])),true,true],['exact-browser-input-limit',padded,true,true],['one-byte-over-browser-limit',padded+' ',false,true],['reappearing-id',JSON.stringify(make([["a"],[],["a"]])),false,false],['65-ids',JSON.stringify(make(Array.from({length:65},(_,i)=>['x'+i]))),false,false],['boolean-days',raw.replace('"days":4','"days":true'),false,false],['duplicate-key',raw.replace('"days":4','"days":4,"days":4'),false,false]];
const rows=[];for(const [id,input,expectedJS,expectedPy] of cases){
 let j=null,err=null;try{j=await compact(literal(input,524288))}catch(e){err=String(e.message)}
 const p=spawnSync('python3',['-B',pyPath],{input,encoding:'utf8',maxBuffer:2**20});
 assert.equal(j!==null,expectedJS,id);assert.equal(p.status===0,expectedPy,id);
 if(j){assert.equal(j.compact_json,p.stdout,id);assert.equal(j.sha256,sha(p.stdout));assert.equal(j.bytes,Buffer.byteLength(p.stdout))}
 rows.push({id,input_bytes:Buffer.byteLength(input),input_sha256:sha(input),staged_source_accept:!!j,native_source_accept:p.status===0,exact_output_equal:j?true:null,output_sha256:j?.sha256??null,staged_refusal:err});
}
console.log(JSON.stringify({grade:"actual local Node execution of exact reviewed staged browser function slice, and Python direct source; no actual browser, installed host or deployment",patch_sha256:sha(patch),slice_sha256:sha(source),native_sha256:sha(readFileSync(pyPath)),node:process.version,rows},null,2));
