import fs from 'node:fs';
const gcd=(a,b)=>b?gcd(b,a%b):a<0n?-a:a;
function canonical(s){
 let n,d;
 if(s.includes('/'))[n,d]=s.split('/').map(BigInt);
 else {let sign=s.startsWith('-')?-1n:1n;let [a,b='']=s.replace(/^[+-]/,'').split('.');n=sign*BigInt(a+b);d=10n**BigInt(b.length)}
 const g=gcd(n,d);return d/g===1n?String(n/g):n/g+'/'+d/g;
}
function calc(values,mask){
 const a=values.map((v,i)=>mask[i]?canonical(v):null);
 // independently identify all starts/ends via neighbor boundaries
 const starts=a.flatMap((v,i)=>v!==null&&(i===0||a[i-1]!==v)?[i]:[]);
 const ends=a.flatMap((v,i)=>v!==null&&(i===a.length-1||a[i+1]!==v)?[i+1]:[]);
 const runs=starts.map((s,i)=>({start:s,end:ends[i],length:ends[i]-s,value:a[s]}));
 let k=0,t=0;for(let i=1;i<a.length;i++)if(a[i]!==null&&a[i-1]!==null){k++;if(a[i]!==a[i-1])t++}
 return {runs,known:k,trans:k?t:null,full:a.every(x=>x!==null)?t:null};
}
const cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(d=>[calc(d.values,d.values.map(()=>true)),calc(d.values,d.mask)])));
