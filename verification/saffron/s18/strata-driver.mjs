import {readFileSync} from 'node:fs';
import {decodeRequest,audit,serialize} from './stratum_audit.mjs';
try {const q=decodeRequest(readFileSync(0,'utf8')); console.log(serialize({ok:true,value:audit(q.columns,q.before,q.after,q.weights)}));}
catch(e){console.log(JSON.stringify({ok:false,reason:"refusal"}));}
