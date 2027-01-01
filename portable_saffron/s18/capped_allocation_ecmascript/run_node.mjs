import {readFileSync} from 'node:fs';
import {allocate} from './capped_allocate.mjs';
const x=JSON.parse(readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(x.map(a=>{try{return {ok:true,result:allocate(a)}}catch(e){if(!(e instanceof RangeError))throw e;return {ok:false}}})));
