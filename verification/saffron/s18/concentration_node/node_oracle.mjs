import fs from 'node:fs';
import assert from 'node:assert/strict';
function rat(n,d){let a=n<0n?-n:n,b=d;while(b){[a,b]=[b,a%b]}n/=a;d/=a;return d===1n?String(n):String(n)+'/'+String(d)}
let cases=JSON.parse(fs.readFileSync(0,'utf8')),checks=0,loss=0;
for(const {input,expected} of cases){
 const v=input.values.map(BigInt),n=BigInt(v.length),total=v.reduce((s,x)=>s+x,0n);
 let pair=0n;for(let i=0;i<v.length;i++)for(let j=i+1;j<v.length;j++){let d=v[i]-v[j];pair+=d<0n?-d:d}
 assert.equal(expected.gini,total===0n?null:rat(pair,n*total));checks++;
 assert.equal(expected.total,String(total));checks++;
 if(v.length===2&&v[0]!==v[1]&&Number(v[0])===Number(v[1]))loss++;
}
console.log(JSON.stringify({cases:cases.length,checks,naive_number_collapses:loss,mismatches:0,node:process.version}))
