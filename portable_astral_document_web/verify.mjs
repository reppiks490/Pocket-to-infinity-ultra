import assert from 'node:assert/strict';
import fs from 'node:fs';
import {execute} from './document.mjs';
const cases=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));let positive=0,refused=0;
const canonical=x=>JSON.stringify(x,(k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
for(const c of cases){if(c.status==='REFUSED'){await assert.rejects(()=>execute(c.route,c.arguments));refused++;}else{assert.equal(canonical(await execute(c.route,c.arguments)),canonical(c.result),c.route);positive++}}
console.log(JSON.stringify({positive,refused}));
