import fs from 'node:fs';
import assert from 'node:assert/strict';
import {run} from './print.mjs';
const cases=JSON.parse(fs.readFileSync(process.argv[2]??'print-cases.json','utf8'));
let p=0,n=0;for(const c of cases){if(c.status==='EXECUTED'){assert.deepEqual(await run(c.route,c.arguments),c.result);p++}else{await assert.rejects(run(c.route,c.arguments));n++}}
console.log({positive:p,refused:n});
