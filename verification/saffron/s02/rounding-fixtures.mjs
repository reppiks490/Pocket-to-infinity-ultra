import assert from 'node:assert/strict';
import {OPERATIONS as ops} from './transform_ops.mjs';
const q=2**-80;
function exactDyadicSum(xs){const n=xs.reduce((acc,x)=>{const k=x/q;assert.ok(Number.isInteger(k));return acc+BigInt(k)},0n);return Number(n)*q;}
const half=2**-53,tiny=2**-80;
const vectors=[
 [1,half],[1,3*half],[-1,-half],[-1,-3*half],
 [1,half,tiny],[1,half,-tiny],[-1,-half,-tiny],[-1,-half,tiny],
 [tiny,half,1],[-tiny,-half,-1],
 [1e11,0.25,-1e11],[1e11,tiny,-1e11],
 [1,half,-1],[-1,-half,1],
 [0,-0,0],[2**-40,-(2**-40),tiny],[1e11,2**-17,2**-18,-1e11]
];
const cases=[];
for(let i=0;i<vectors.length;i++){
 const v=vectors[i],common={table:{headers:['g','x'],rows:v.map(x=>['A',x])},group_by:['g'],measure:'x',output:'out',missing:'skip'};
 for(const mode of ['sum','mean']){
 const route=mode==='sum'?'table.group_running_sum':'table.group_rolling_summary',args=mode==='sum'?common:{...common,window:3,min_periods:1,statistic:'mean'};
 const expected=v.map((_,j)=>{const a=v.slice(mode==='sum'?0:Math.max(0,j-2),j+1);const x=exactDyadicSum(a);return mode==='sum'?x:x/a.length;});
 const result=ops[route](args).table.rows.map(r=>r.at(-1));
 const match=result.length===expected.length&&result.every((x,k)=>x===expected[k]);
 cases.push({caseId:'S02-'+i+'-'+mode,route,inputs:v,expected,actual:result,result:match?'PASS':'FAIL',signedZeroPolicy:'numeric zero equivalence per source'});
 }
}
const cancellation=[1e11,tiny,-1e11],naive=cancellation.reduce((a,b)=>a+b,0),oracle=exactDyadicSum(cancellation);assert.notEqual(naive,oracle);
console.log(JSON.stringify({targetCommit:'c82e38d9b5b976b38fca0665f783cb708780a651',targetBlob:'4864fb288f6e99c8bd9609c85c42ba9108af8c00',node:process.version,caseCount:cases.length,pass:cases.filter(c=>c.result==='PASS').length,fail:cases.filter(c=>c.result==='FAIL').length,negativeControl:{naive,oracle,detected:naive!==oracle},cases},null,2));
if(cases.some(c=>c.result==='FAIL'))process.exitCode=1;
