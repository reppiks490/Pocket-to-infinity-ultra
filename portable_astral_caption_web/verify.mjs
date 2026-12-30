import assert from 'node:assert/strict';
import fs from 'node:fs';
import {execute} from './caption.mjs';
const cases=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let positive=0,refused=0;
for(const c of cases){
 if(c.status==='EXECUTED'){assert.deepEqual(await execute(c.route,c.arguments),c.result);positive++}
 else{await assert.rejects(()=>execute(c.route,c.arguments));refused++}
}
console.log(JSON.stringify({positive,refused}));
