import fs from 'node:fs';
const gcd=(a,b)=>b?gcd(b,a%b):a<0n?-a:a;
const frac=(n,d)=>{let g=gcd(n,d);return d/g===1n?String(n/g):String(n/g)+'/'+String(d/g)};
let cases=JSON.parse(fs.readFileSync(0,'utf8'));
let out=cases.map(({a,b,m,den})=>{
  a=a.map(BigInt);b=b.map(BigInt);m=m.map(BigInt);den=BigInt(den);
  let cuts=[...new Set([...a,...b])].sort((x,y)=>x<y?-1:x>y?1:0);
  let supports=a.slice(1).map(()=>new Set());
  for(let k=1;k<cuts.length;k++){let mid=cuts[k-1]+cuts[k];let i=a.findIndex((v,j)=>j<a.length-1&&2n*v<=mid&&mid<2n*a[j+1]);let j=b.findIndex((v,j)=>j<b.length-1&&2n*v<=mid&&mid<2n*b[j+1]);supports[i].add(j);}
  return b.slice(1).map((_,j)=>{let p=[],f=[],lo=0n,hi=0n;supports.forEach((s,i)=>{if(s.has(j)){p.push(i);hi+=m[i];if(s.size===1){f.push(i);lo+=m[i]}}});return [frac(lo,den),frac(hi,den),p,f];});
});
console.log(JSON.stringify(out));
