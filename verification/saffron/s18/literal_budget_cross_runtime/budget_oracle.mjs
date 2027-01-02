// Independent prefix-sum/binary-search reference on bounded parsed integer costs.
import {readFileSync} from "node:fs";
function plan(d){
 const keys=["header_units","row_limit","row_units","unit_limit"];
 if(!d||typeof d!=="object"||Array.isArray(d)||Object.keys(d).sort().join()!==keys.join())throw Error("schema");
 const {header_units:h,row_units:r,row_limit:L,unit_limit:U}=d;
 const ok=(v,a,b)=>Number.isSafeInteger(v)&&v>=a&&v<=b;
 if(!ok(h,0,131072)||!ok(L,1,127)||!ok(U,Math.max(1,h),250000)||!Array.isArray(r)||!ok(r.length,1,512)||r.some(v=>!ok(v,0,131072)||v+h>U))throw Error("bounds");
 const sums=[0];for(const x of r)sums.push(sums.at(-1)+x);
 const parts=[];
 let start=0;
 while(start<r.length){
   let lo=start+1,hi=Math.min(start+L,r.length);
   while(lo<hi){let m=Math.floor((lo+hi+1)/2);if(sums[m]-sums[start]+h<=U)lo=m;else hi=m-1;}
   const end=lo,n=end-start,du=sums[end]-sums[start],u=du+h;
   const why=end===r.length?"end":[...(n===L?["rows"]:[]),...(u+r[end]>U?["units"]:[])].join("+");
   parts.push({part:parts.length+1,start,end_exclusive:end,data_rows:n,literal_units:u,data_units:du,row_slack:L-n,unit_slack:U-u,reason:why});start=end;
 }
 const total=sums.at(-1),head=h*parts.length;
 return {header_units:h,row_limit:L,unit_limit:U,declared_rows:r.length,total_data_units:total,part_count:parts.length,repeated_header_units:head,total_literal_units:total+head,parts};
}
const cases=JSON.parse(readFileSync(0,"utf8"));
if(!Array.isArray(cases)||cases.length>512)throw Error("bounded comparison cases");
console.log(JSON.stringify(cases.map(x=>{try{return plan(x)}catch{return null}})));
