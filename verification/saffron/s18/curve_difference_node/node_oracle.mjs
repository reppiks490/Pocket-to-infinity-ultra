import fs from 'node:fs';
const abs=x=>x<0n?-x:x;
function gcd(a,b){a=abs(a);b=abs(b);while(b){[a,b]=[b,a%b]}return a}
function R(n,d=1n){if(!d)throw Error('den');if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]}
const add=(a,b)=>R(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),neg=a=>[-a[0],a[1]],sub=(a,b)=>add(a,neg(b)),mul=(a,b)=>R(a[0]*b[0],a[1]*b[1]),div=(a,b)=>R(a[0]*b[1],a[1]*b[0]),mag=a=>[abs(a[0]),a[1]],cmp=(a,b)=>sub(a,b)[0],str=a=>a[1]===1n?String(a[0]):a.join('/');
function parse(s){if(s.includes('/'))return R(...s.split('/').map(BigInt));if(s.includes('.')){const [a,b]=s.split('.');return R(BigInt(a+b),10n**BigInt(b.length))}return R(BigInt(s))}
const two=R(2n),zero=R(0n);
function evalCase(d){
 const a=d.left.map(pair=>pair.map(parse)),b=d.right.map(pair=>pair.map(parse));
 const lo=cmp(a[0][0],b[0][0])>0n?a[0][0]:b[0][0],hi=cmp(a.at(-1)[0],b.at(-1)[0])<0n?a.at(-1)[0]:b.at(-1)[0];
 if(cmp(lo,hi)>=0n)return {length:"0",signed:null,absolute:null,rows:[]};
 const grid=[lo,hi,...a.concat(b).map(p=>p[0]).filter(x=>cmp(x,lo)>0n&&cmp(x,hi)<0n)].sort((x,y)=>Number(cmp(x,y)>0n)-Number(cmp(x,y)<0n)).filter((x,i,z)=>!i||cmp(x,z[i-1])!==0n);
 function interp(ns,x){const j=ns.findIndex((p,i)=>i<ns.length-1&&cmp(p[0],x)<=0n&&cmp(ns[i+1][0],x)>=0n);const [u,v]=ns.slice(j,j+2);return div(add(mul(u[1],sub(v[0],x)),mul(v[1],sub(x,u[0]))),sub(v[0],u[0]))}
 let signed=zero,absolute=zero;const rows=[];
 for(let i=0;i<grid.length-1;i++){const x=grid[i],z=grid[i+1],w=sub(z,x),p=sub(interp(a,x),interp(b,x)),q=sub(interp(a,z),interp(b,z)),s=div(mul(w,add(p,q)),two);const crossing=p[0]*q[0]<0n;const t=crossing?div(mul(w,add(mul(p,p),mul(q,q))),mul(two,add(mag(p),mag(q)))):div(mul(w,add(mag(p),mag(q))),two);const root=crossing?sub(x,div(mul(w,p),sub(q,p))):null;rows.push([x,z,p,q,s,t,root].map(v=>v===null?null:str(v)));signed=add(signed,s);absolute=add(absolute,t)}
 return {length:str(sub(hi,lo)),signed:str(signed),absolute:str(absolute),rows}
}
const data=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(data.map(evalCase)));
