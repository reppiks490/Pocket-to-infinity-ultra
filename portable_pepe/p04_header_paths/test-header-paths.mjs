import assert from 'node:assert/strict';
import fs from 'node:fs';
import {headerPaths,restoreHeaders} from './header-paths.mjs';
function fixtures(forward,restore){
 let seed=42;const rng=()=>seed=(Math.imul(seed,1664525)+1013904223)>>>0;const pos=[],negative=[];
 function oracle(headers,policy){return {policy,header_rows:headers.length,column_count:headers[0].length,columns:headers[0].map((_,i)=>({id:"col_"+String(i+1).padStart(3,"0"),raw:headers.map(r=>r[i]),effective:headers.map(r=>{if(r[i]!==null||policy==="literal")return r[i];for(let j=i-1;j>=0;j--)if(r[j]!==null)return r[j];return null})}))}}
 function add(headers,policy){const expected=oracle(headers,policy),result=forward({headers,policy});if(JSON.stringify(expected)!==JSON.stringify(result)||JSON.stringify(restore(result))!==JSON.stringify({headers,policy}))throw Error("roundtrip mismatch");pos.push({args:{headers,policy},expected})}
 for(const policy of ["literal","carry_horizontal_missing"]){add([["Group",null,"","Revenue",null,"Revenue"],["Q1","Q2","Q3","Q1","Q2","Q1"]],policy);add([[null,"α","東京","α"],["A","",null,"A"]],policy);add([Array(64).fill("Repeated")],policy)}
 const labels=[null,"","A","A","B","Café","東京","Ω","=literal","x/y","x|y","🙂"];
 for(let i=0;i<200;i++){const rows=1+rng()%4,cols=1+rng()%20;const headers=Array.from({length:rows},()=>Array.from({length:cols},()=>labels[rng()%labels.length]));add(headers,i%2?"literal":"carry_horizontal_missing")}
 const a={headers:[["A",null]],policy:"literal"};const out=forward(a);
 const bad=[null,{}, {...a,extra:true},{headers:[],policy:"literal"},{headers:[[]],policy:"literal"},{headers:[["A"],["B","C"]],policy:"literal"},{headers:[[true]],policy:"literal"},{headers:[["a"+String.fromCharCode(0)]],policy:"literal"},{headers:[["x".repeat(129)]],policy:"literal"},{headers:[Array(65).fill("x")],policy:"literal"},{headers:Array(5).fill(["x"]),policy:"literal"},{headers:a.headers,policy:"guess"}];
 for(const x of bad){let rejected=false;try{forward(x)}catch{rejected=true}if(!rejected)throw Error("expected forward refusal: "+JSON.stringify(x));negative.push({operation:"forward",args:x})}
 for(const x of [null,{}, {...out,extra:0},{...out,column_count:1},{...out,columns:[{...out.columns[0],id:"col_002"},out.columns[1]]},{...out,columns:[{...out.columns[0],effective:["forged"]},out.columns[1]]},{...out,columns:[{...out.columns[0],raw:[false]},out.columns[1]]}]){let rejected=false;try{restore(x)}catch{rejected=true}if(!rejected)throw Error("expected restore refusal");negative.push({operation:"restore",args:x})}
 return{positive:pos,negative};
}
const cases=fixtures(headerPaths,restoreHeaders);const frozen=JSON.parse(fs.readFileSync(new URL('./fixtures.json',import.meta.url),'utf8'));assert.deepEqual(cases,frozen);console.log(JSON.stringify({positive:cases.positive.length,refused:cases.negative.length}));
