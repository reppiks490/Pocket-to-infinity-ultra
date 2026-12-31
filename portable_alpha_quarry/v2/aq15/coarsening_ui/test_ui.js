"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), cp=require("node:child_process");
const ui=require("./workbench.js");
const raw=fs.readFileSync("example.json","utf8"), baseline=fs.readFileSync("example-output.json","utf8");
const r=ui.calculate(raw);assert.equal(r.json,baseline);assert.equal(r.preview.length,r.result.bins.length);
console.log("UI baseline exact");
function actual(raw){return cp.spawnSync(process.execPath,["cli.js"],{input:raw,encoding:"utf8",maxBuffer:10*1024*1024});}
function check(raw){const a=actual(raw);assert.equal(a.status,0,a.stdout);const x=ui.calculate(raw);assert.equal(x.json,a.stdout);return x;}
assert.equal(r.result.summary.output_sum,"3/10");assert.equal(r.result.summary.missing_count,2);assert.equal(r.result.bins[1].mean,null);
let count=1;
for(let i=0;i<12;i++){
 const q={start:"1970-01-01T00:00:00Z",end:"1970-01-01T00:02:00Z",source_seconds:10,target_seconds:30,null_policy:"skip",missing_policy:"count",observations:[]};
 let cents=0,valid=0,nulls=0;for(let j=0;j<12;j++){if((j+i)%4===0)continue;const val=(i+j)%5===0?null:(j-i);const timestamp=new Date(j*10000).toISOString().replace(".000Z","Z");q.observations.push({timestamp,value:val});if(val===null)nulls++;else {cents+=val;valid++;}}
 const x=check(JSON.stringify(q)).result;count++;assert.equal(x.summary.input_sum,String(cents));assert.equal(x.summary.count,valid);assert.equal(x.summary.null_count,nulls);assert.equal(x.summary.missing_count,12-valid-nulls);assert.ok(Object.values(x.summary.checks).every(Boolean));
}
const q={start:"1970-01-01T00:00:00Z",end:new Date(10000*1000).toISOString().replace(".000Z","Z"),source_seconds:1,target_seconds:1,null_policy:"skip",missing_policy:"count",observations:[]};
const bound=check(JSON.stringify(q));count++;assert.equal(bound.result.bins.length,10000);assert.equal(bound.preview.length,200);assert.equal(JSON.parse(bound.json).bins.length,10000);assert.equal(bound.result.summary.missing_count,10000);
const invalid=["{}",raw.replace('"target_seconds":60','"target_seconds":10'),raw.replace('"missing_policy":"count"','"missing_policy":"reject"'),raw.replace('"value":0.1','"value":true'),raw.replace('"source_seconds":30','"source_seconds":30,"source_seconds":30'),JSON.stringify({...q,end:new Date(10001*1000).toISOString().replace(".000Z","Z")})];
for(const x of invalid){const a=actual(x);assert.equal(a.status,2);const reason=JSON.parse(a.stdout).error;assert.throws(()=>ui.calculate(x),e=>e.message===reason);}
const html=fs.readFileSync("index.html","utf8"), script=html.match(/<script>([\s\S]*)<\/script>/)[1], hash=require("node:crypto").createHash("sha256").update(script).digest("base64");assert.ok(html.includes(`script-src 'sha256-${hash}'`));assert.ok(html.includes('connect-src \'none\''));assert.ok(html.includes('for="request"'));assert.ok(html.includes('role="status"'));assert.ok(html.includes('min-height:44px'));assert.ok(html.includes('tabindex="0"'));assert.ok(!/<(?:script|link)[^>]*\bsrc=|\bfetch\s*\(/.test(html));
console.log(`Passed: ${count} actual pinned Node CLI parity cases (12 independent integer oracles, 10000-bin boundary), ${invalid.length} refusals, full JSON despite bounded preview, static CSP/labels/keyboard checks.`);
