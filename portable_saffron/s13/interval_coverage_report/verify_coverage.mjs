import {readFileSync} from "node:fs";
import {renderCoverage} from "./render_coverage.mjs";
function verify(render,receipt){
 const assert=(v,m)=>{if(!v)throw Error(m)};
 const actual=render(receipt);
 assert(actual.includes("5/12")&&actual.includes("1/6"),"exact fractions missing");
 assert(actual.includes("127/40")&&actual.includes("Observed zero"),"literal facts missing");
 assert((actual.match(/<tr class=/g)||[]).length===6,"six timeline rows required");
 assert(!/<(?:script|iframe|object|embed|form)\b/i.test(actual),"active content not allowed");
 let malformed=JSON.parse(JSON.stringify(receipt));malformed.segments[0].end=2;let refused=false;try{render(malformed)}catch{refused=true}assert(refused,"broken timeline must refuse");return 5;
}
const receipt=JSON.parse(readFileSync(new URL("./example.receipt.json",import.meta.url),"utf8"));
if(verify(renderCoverage,receipt)!==5)throw Error("failed");
const actual=renderCoverage(receipt);
if(actual!==readFileSync(new URL("./example.html",import.meta.url),"utf8"))throw Error("readback mismatch");
for(const mutate of [r=>r.segments[1].status="reported_null",r=>r.coverage.observed="1/2",r=>r.ledger.series="<script>",r=>r.segments.pop(),r=>r.ledger.known_depth_mm="<img>"]){const r=JSON.parse(JSON.stringify(receipt));mutate(r);let refused=false;try{renderCoverage(r)}catch{refused=true}if(!refused)throw Error("negative case accepted")}
console.log("five assertions, five additional refusals, exact HTML");
