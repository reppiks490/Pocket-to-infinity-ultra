import fs from 'node:fs';
import assert from 'node:assert/strict';
function gcd(a,b){a=a<0n?-a:a;while(b){[a,b]=[b,a%b]}return a}
function rat(n,d){let g=gcd(n,d);n/=g;d/=g;return d===1n?String(n):String(n)+'/'+String(d)}
const abs=x=>x<0n?-x:x;
let cases=JSON.parse(fs.readFileSync(0,'utf8')),checks=0,loss=0;
for(const {input,expected} of cases){
 const rows=input.items.map(r=>[BigInt(r.point),BigInt(r.a),BigInt(r.b)]),a=rows.reduce((s,x)=>s+x[1],0n),b=rows.reduce((s,x)=>s+x[2],0n);
 if(!a||!b){assert.equal(expected.cdf_area,null);assert.equal(expected.max_cdf_difference,null);checks+=2;continue}
 const l=a*b/gcd(a,b),left=[],right=[];
 for(const [x,u,v] of rows){for(let i=0n;i<u*l/a;i++)left.push(x);for(let i=0n;i<v*l/b;i++)right.push(x)}
 const cmp=(x,y)=>x<y?-1:x>y?1:0;left.sort(cmp);right.sort(cmp);
 let area=left.reduce((s,x,i)=>s+abs(x-right[i]),0n),max=0n;
 for(const [x] of rows){let d=abs(BigInt(left.filter(v=>v<=x).length-right.filter(v=>v<=x).length));if(d>max)max=d}
 assert.equal(expected.cdf_area,rat(area,l));assert.equal(expected.max_cdf_difference,rat(max,l));checks+=2;
 if(rows.length===2&&rows[0][0]!==rows[1][0]&&Number(rows[0][0])===Number(rows[1][0]))loss++;
}
console.log(JSON.stringify({cases:cases.length,checks,naive_number_collapses:loss,mismatches:0,node:process.version}))
