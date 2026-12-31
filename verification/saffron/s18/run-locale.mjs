import {compute} from "./locale.mjs";
let input="";for await(const c of process.stdin)input+=c;let requests=JSON.parse(input);process.stdout.write(JSON.stringify(requests.map(r=>r.routes.map(([route,args])=>{try{return compute(route,args)}catch(e){return {error:e.message}}}))));
