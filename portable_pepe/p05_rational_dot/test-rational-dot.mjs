import assert from 'node:assert/strict';
import fs from 'node:fs';
import {rationalDot} from './rational-dot.mjs';
function rationalDotFixtures(fn){
 let seed=195733;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed};const out=[];
 const gcd=(x,y)=>{if(x<0n)x=-x;return y===0n?x:gcd(y,x%y)};
 function oracle(a,b){const terms=a.map((p,i)=>({n:BigInt(p[0])*BigInt(b[i][0]),d:BigInt(p[1])*BigInt(b[i][1])}));const den=terms.reduce((p,q)=>p*q.d,1n),num=terms.reduce((p,q)=>p+q.n*(den/q.d),0n),g=gcd(num,den);return{numerator:String(num/g),denominator:String(den/g),terms:a.length,scope:"EXACT_RATIONAL_DOT_PRODUCT"};}
 function pos(left,right){const actual=fn({left,right}),expected=oracle(left,right);if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error("Exact dot mismatch");out.push({args:{left,right},expected});}
 pos([["1","3"],["2","7"]],[["3","5"],["7","2"]]);pos([["1","3"],["-1","3"]],[["7","11"],["7","11"]]);pos([["0","17"]],[["-1000000000","1000000000"]]);pos(Array.from({length:32},(_,i)=>[i%2?"-1000000000":"1000000000",String(999999937-i)]),Array.from({length:32},()=>["1000000000","999999929"]));
 for(let i=0;i<200;i++){const n=1+rnd()%16;const v=()=>Array.from({length:n},()=>[String((rnd()%201)-100),String(rnd()%101+1)]);pos(v(),v())}
 const a={left:[["1","2"]],right:[["1","2"]]};const invalid=[{},null,{...a,extra:0},{left:[],right:[]},{left:[["1","2"]],right:[["1","2"],["1","2"]]},{left:[["1","0"]],right:a.right},{left:[["1","-2"]],right:a.right},{left:[["1","01"]],right:a.right},{left:[["-0","2"]],right:a.right},{left:[["01","2"]],right:a.right},{left:[["1000000001","2"]],right:a.right},{left:[["1","1000000001"]],right:a.right},{left:[[1,"2"]],right:a.right},{left:[["1.0","2"]],right:a.right},{left:Array(33).fill(["1","2"]),right:Array(33).fill(["1","2"])}];
 for(const args of invalid){let refused=false;try{fn(args)}catch{refused=true}if(!refused)throw Error("Expected refusal");out.push({args,expected:null})}
 return out
}
const cases=rationalDotFixtures(rationalDot);const frozen=JSON.parse(fs.readFileSync(new URL('./fixtures.json',import.meta.url),'utf8'));assert.deepEqual(cases,frozen);console.log(JSON.stringify({positive:cases.filter(x=>x.expected!==null).length,refused:cases.filter(x=>x.expected===null).length}));
