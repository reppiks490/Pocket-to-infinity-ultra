import {balanced,decodeRequest} from "./panel.mjs";
import {readFileSync} from "node:fs";
const reqs=JSON.parse(readFileSync("requests.json","utf8"));
const out=reqs.map(r=>{try{return {result:balanced(decodeRequest(JSON.stringify(r)))}}catch(e){if(e instanceof RangeError)return {refused:true};throw e}});
console.log(JSON.stringify(out));
