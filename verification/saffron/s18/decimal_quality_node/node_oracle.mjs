import fs from 'node:fs';
function calc(n,d,p,mode){
 n=BigInt(n);d=BigInt(d);let s=n<0n?-1n:1n,a=n*s;let k=null;
 for(let j=0;j<=40;j++)if(a*10n**BigInt(j)%d===0n){k=j;break}
 let scale=10n**BigInt(p),v=a*scale,lo=v/d,hi=lo+1n;
 const dl=v-lo*d,dh=hi*d-v;
 let q=dl<dh?lo:dl>dh?hi:mode==='half_even'&&lo%2n===0n?lo:hi;
 q*=s;let digits=(q<0n?-q:q).toString().padStart(p+1,'0'),display=(q<0n?'-':'')+(p?digits.slice(0,-p)+'.'+digits.slice(-p):digits);
 return {k,display,tie:dl===dh,errorN:(q*d-n*scale).toString(),errorD:(d*scale).toString()};
}
const a=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(a.map(x=>[0,1,2,12,39,40].flatMap(p=>['half_even','half_up'].map(m=>calc(x[0],x[1],p,m))))));
