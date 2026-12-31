import { rationalDot } from "./rational-dot.mjs";
let raw="";for await(const s of process.stdin)raw+=s;process.stdout.write(JSON.stringify(JSON.parse(raw).map(c=>{try{return rationalDot(c.args)}catch(e){return "refused"}})));
