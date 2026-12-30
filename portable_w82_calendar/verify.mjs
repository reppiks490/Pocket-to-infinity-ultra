import assert from 'node:assert/strict';
import fs from 'node:fs';
import {computeCalendar,toolNames} from './calendar.mjs';
const original=JSON.parse(fs.readFileSync(new URL('./w82_calendar/fixtures.json',import.meta.url),'utf8'));
const cases=JSON.parse(fs.readFileSync(0,'utf8')||'[]');
assert.equal(toolNames.length,14);
let exact=0,bad=0;
for(const c of [...original,...cases]){
 if(c.status==='EXECUTED'){assert.deepEqual(computeCalendar(c.route,c.arguments),c.result,c.route);exact++;}
 else{assert.throws(()=>computeCalendar(c.route,c.arguments),c.route);bad++;}
}
console.log(JSON.stringify({tools:toolNames.length,original:original.length,independent:cases.length,exact,refused:bad}));
