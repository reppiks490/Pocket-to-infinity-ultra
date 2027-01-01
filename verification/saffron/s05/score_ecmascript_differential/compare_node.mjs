import {readFileSync} from 'node:fs';
import {auditScoreCoverage} from './score_coverage.mjs';
const inputs=JSON.parse(readFileSync(0,'utf8'));
const result=inputs.map(input=>{
 try{return {accepted:true,report:auditScoreCoverage(input)}}
 catch(e){if(!(e instanceof RangeError))throw e;return {accepted:false}}
});
process.stdout.write(JSON.stringify(result));
