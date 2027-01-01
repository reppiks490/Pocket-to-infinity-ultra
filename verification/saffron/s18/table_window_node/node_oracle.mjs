import fs from 'node:fs';
const gcd=(a,b)=>b?gcd(b,a%b):a<0n?-a:a;
const Q=(n,d=1n)=>{let g=gcd(n,d);return [n/g,d/g]};
const parse=s=>{let [n,d='1']=s.split('/');return Q(BigInt(n),BigInt(d))};
const add=(a,b)=>Q(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const fmt=a=>a[1]===1n?String(a[0]):String(a[0])+'/'+String(a[1]);
let cases=JSON.parse(fs.readFileSync(0,'utf8'));
let out=cases.map(({table,states,windows})=>windows.map(([i,j,k,l])=>{
 let all=Q(0n),known=Q(0n),n=0,m=0,count=[0,0,0,0,0];
 for(let x=i;x<k;x++)for(let y=j;y<l;y++){
  let v=parse(table[x][y]);n++;all=add(all,v);let s=states[x][y];count[s]++;if(s===4){known=add(known,v);m++;}
 }
 return [fmt(all),fmt(Q(all[0],all[1]*BigInt(n))),count,m,fmt(Q(BigInt(m),BigInt(n))),m?fmt(known):null,m?fmt(Q(known[0],known[1]*BigInt(m))):null,m===n?fmt(known):null,m===n?fmt(Q(known[0],known[1]*BigInt(m))):null];
}));
console.log(JSON.stringify(out));
