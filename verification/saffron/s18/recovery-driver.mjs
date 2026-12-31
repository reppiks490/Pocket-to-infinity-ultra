import {readFileSync} from 'node:fs';
import {recover,parseRequest} from './recovery.mjs';
const input=readFileSync(0,'utf8');
try {const v=await recover(parseRequest(input));console.log(JSON.stringify({ok:true,value:v}));}
catch(e){console.log(JSON.stringify({ok:false,error:e.message}));}
