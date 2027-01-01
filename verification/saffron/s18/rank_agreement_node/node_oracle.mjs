import fs from 'node:fs';
const gcd=(a,b)=>b?gcd(b,a%b):a<0n?-a:a;
const fmt=(n,d=1n)=>{let g=gcd(n,d);return d/g===1n?String(n/g):String(n/g)+'/'+String(d/g)};
const parse=s=>{let [n,d='1']=s.split('/');return [BigInt(n),BigInt(d)]};
const compare=(a,b)=>{let z=a[0]*b[1]-b[0]*a[1];return z<0n?-1:z>0n?1:0};
function rank2(a){return a.map(v=>2n+2n*BigInt(a.filter(z=>compare(z,v)<0).length)+BigInt(a.filter(z=>compare(z,v)===0).length-1))}
function calc(pairs){
 let n=BigInt(pairs.length),x=rank2(pairs.map(p=>parse(p[0]))),y=rank2(pairs.map(p=>parse(p[1]))),c=0n,xx=0n,yy=0n;
 for(let i=0;i<x.length;i++){let a=x[i]-n-1n,b=y[i]-n-1n;c+=a*b;xx+=a*a;yy+=b*b}
 let sq=xx&&yy?fmt(c*c,xx*yy):null,sign=sq===null?null:c<0n?-1:c>0n?1:0;
 return {ranks:x.map((v,i)=>[fmt(v,2n),fmt(y[i],2n)]),summary:[n?fmt(c,4n):null,n?fmt(xx,4n):null,n?fmt(yy,4n):null,sign,sq]};
}
let cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(d=>[calc(d.pairs),calc(d.pairs.filter((p,i)=>d.mask[i]))])));
