import fs from 'node:fs';import assert from 'node:assert/strict';import {calculate} from './annuity.mjs';
const cases=[...JSON.parse(fs.readFileSync(new URL('./fixtures.json',import.meta.url))),...JSON.parse(fs.readFileSync(process.argv[2]))];let positive=0,refusals=0;
for(const c of cases){let out,st;try{out=calculate(c.route,c.arguments);st='EXECUTED'}catch{st='REFUSED'}assert.equal(st,c.status,c.route);if(st==='EXECUTED'){assert.equal(out.formula,c.result.formula);assert(Math.abs(out.value-c.result.value)<=1e-12+1e-9*Math.max(Math.abs(out.value),Math.abs(c.result.value)),JSON.stringify([c,out]));positive++}else refusals++}
console.log(JSON.stringify({javascript_numeric:positive,javascript_refusals:refusals}));
