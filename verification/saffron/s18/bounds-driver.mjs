import {audit} from "./closed_bounds.mjs";
import {readFileSync} from "node:fs";
const qs=JSON.parse(readFileSync("requests.json","utf8"));
console.log(JSON.stringify(qs.map(q=>{try{return {result:audit(q)}}catch(e){if(e.message==="invalid_closed_bounds_request")return {refused:true};throw e}})));
