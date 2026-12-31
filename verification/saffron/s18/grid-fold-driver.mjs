import {readFileSync} from "node:fs";
import {audit} from "./grid.mjs";
const req=JSON.parse(readFileSync(0,"utf8"));
try{const {observations,...rest}=req;const r=audit({...rest,sources:[{source_id:"folds",observations}]});console.log(JSON.stringify({status:"ok",receipt:r.sources[0].receipt,union:r.counts}));}
catch(e){if(e.message==="invalid_grid_request")console.log(JSON.stringify({status:"invalid_input"}));else throw e;}
