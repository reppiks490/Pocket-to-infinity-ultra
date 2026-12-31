import {readFileSync} from "node:fs";
import {impact,decode,InvalidGraph} from "./lineage.mjs";
try{const raw=readFileSync(0);const r=await impact(decode(raw));console.log(JSON.stringify({status:"ok",result:r}));}
catch(e){if(e instanceof InvalidGraph)console.log(JSON.stringify({status:"invalid_graph"}));else if(e instanceof TypeError)console.log(JSON.stringify({status:"invalid_input"}));else throw e;}
