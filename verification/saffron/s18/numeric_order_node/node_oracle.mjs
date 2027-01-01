import fs from 'node:fs';
function parse(s){
 if(s.includes('/'))return s.split('/').map(BigInt);
 let sign=s.startsWith('-')?-1n:1n;let [a,b='']=s.replace(/^[+-]/,'').split('.');return [sign*BigInt(a+b),10n**BigInt(b.length)];
}
function cmp(a,b){const x=a[0]*b[1]-b[0]*a[1];return x<0n?-1:x>0n?1:0}
function calc(values,mask){
 const a=values.map((v,i)=>mask[i]?{v:parse(v),i}:null);const b=a.filter(x=>x!==null);
 let l=0,e=0,g=0;const rows=[];
 for(let i=0;i<a.length;i++){
  if(a[i]===null){rows.push([null,null,null]);continue}
  let less=0,equal=0,greater=0;
  for(let j=0;j<i;j++)if(a[j]!==null){let c=cmp(a[j].v,a[i].v);if(c<0)less++;else if(c>0)greater++;else equal++}
  l+=less;e+=equal;g+=greater;rows.push([less,equal,greater])
 }
 return {rows,summary:[l,e,g,l+e+g],sorted:b.sort((a,b)=>cmp(a.v,b.v)||a.i-b.i).map(x=>x.i)}
}
const cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(d=>[calc(d.values,d.values.map(()=>true)),calc(d.values,d.mask)])));
