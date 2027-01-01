// Independent integer-input BigInt control for exact abstract projection.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
function rat(n,d){if(d<0n){n=-n;d=-d}let a=n<0n?-n:n,b=d;while(b){[a,b]=[b,a%b]}n/=a;d/=a;return d===1n?String(n):String(n)+'/'+String(d)}
let checks=0,loss=0;
for(const {input,expected} of cases){
 const v=input.vector.map(BigInt),a=input.axis.map(BigInt),q=a.reduce((s,x)=>s+x*x,0n),d=v.reduce((s,x,i)=>s+x*a[i],0n);
 if(q===0n){assert.equal(expected.status,'undefined_zero_axis');assert.equal(expected.projection,null);checks++;continue}
 assert.equal(expected.coefficient,rat(d,q));checks++;
 for(let i=0;i<v.length;i++){assert.equal(expected.projection[i],rat(d*a[i],q));assert.equal(expected.residual[i],rat(v[i]*q-d*a[i],q));checks+=2}
 if(v.length===2&&v[0]!==v[1]&&Number(v[0])===Number(v[1]))loss++;
}
console.log(JSON.stringify({cases:cases.length,checks,naive_number_collapses:loss,mismatches:0,node:process.version}))
