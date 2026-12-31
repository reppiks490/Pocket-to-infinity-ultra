"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),model=require("./model.js");
const cases=JSON.parse(fs.readFileSync(__dirname+"/parity.json","utf8")).cases;
for(const c of cases){
 let result;
 try{result=model.model(c.input);}catch{result={error:"invalid_request"};}
 assert.deepEqual(result,c.expected,c.input.title);
}
console.log("Python parity cases",cases.length);
const q={title:"Bound",quantities:Array.from({length:10},(_,i)=>i+1),unit_cost_cents:Array.from({length:10},(_,i)=>i),batches:[1,2,3,4,5],fixed_cost_cents:0};
const result=model.model(q);assert.equal(result.rows.length,500);assert.equal(result.rows[499].total_cost_cents,450);
q.batches.push(6);assert.throws(()=>model.model(q));
const fields={title:"Fixture",quantities:"10,20",costs:"12,23",batches:"1,3",fixed:"100"};
assert.equal(model.model(model.parseInput(fields)).rows.length,8);
for(const v of ["1e2","1.5","1,,2","-1","1,","0x11"])assert.throws(()=>model.parseInput({...fields,quantities:v}));
const rows=model.toCSV(model.model(model.parseInput({...fields,title:"=formula"}))).trim().split("\r\n");
assert.equal(rows.length,9);assert(rows.slice(1).every(row=>/^\d+(,\d+){7}$/.test(row)));
console.log("500-bound + 501+ refusal, 6 input format refusals, numeric CSV passed");
const page=fs.readFileSync(__dirname+"/index.html","utf8");
const ids=["title","quantities","costs","batches","fixed"];
for(const id of ids){assert(page.includes('for="'+id+'"'));assert(page.includes('id="'+id+'"'));}
assert(!/<script\s+src|<link\s|<iframe|<img\s/i.test(page));assert(page.includes("connect-src 'none'"));
assert(page.includes('aria-live="polite"'));assert(page.includes("min-height:44px"));
console.log("DOM static inspection: 5 labels, no external resource tags, CSP, live status, 44px controls");
