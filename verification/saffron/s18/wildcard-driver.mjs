import {readFileSync} from 'node:fs';
import {compareJSON} from './wildcard.mjs';
try{console.log(JSON.stringify({ok:true,value:compareJSON(readFileSync(0,'utf8'))}));}
catch(e){console.log(JSON.stringify({ok:false,reason:"refused"}));}
