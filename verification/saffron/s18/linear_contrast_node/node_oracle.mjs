import fs from 'node:fs';
const gcd=(a,b)=>b?gcd(b,a%b):a<0n?-a:a;
const f=(n,d=1n)=>{const g=gcd(n,d);return [n/g,d/g]};
const parse=s=>{const [n,d='1']=s.split('/');return f(BigInt(n),BigInt(d))};
const add=(a,b)=>f(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
const mult=(a,b)=>f(a[0]*b[0],a[1]*b[1]);
const fmt=a=>a===null?null:a[1]===1n?String(a[0]):a[0]+'/'+a[1];
function calc(d,mask){
 const ts=d.weights.map((w,i)=>parse(w)[0]===0n?f(0n):mask[i]?mult(parse(w),parse(d.values[i])):null);
 const known=ts.filter(t=>t!==null),full=known.length===ts.length;
 const total=known.length?known.reduce(add,f(0n)):null;
 const pos=known.filter(t=>t[0]>0n).reduce(add,f(0n)),neg=known.filter(t=>t[0]<0n).reduce(add,f(0n));
 const abs=add(pos,[-neg[0],neg[1]]);
 const cancel=full&&abs[0]!==0n?f(2n*(pos[0]*neg[1]<-neg[0]*pos[1]?pos[0]*abs[1]*neg[1]:-neg[0]*abs[1]*pos[1]),pos[1]*neg[1]*abs[0]):null;
 const ws=d.weights.map(parse).reduce(add,f(0n));const states=d.weights.map((w,i)=>parse(w)[0]===0n?'zero_weight':mask[i]?'observed':'undetermined');
 return {terms:ts.map(fmt),states,summary:[fmt(total),full?fmt(total):null,full?fmt(pos):null,full?fmt(neg):null,full?fmt(abs):null,fmt(ws),ws[0]===0n,fmt(cancel),full,known.length,states.filter(x=>x==='observed').length,states.filter(x=>x==='zero_weight').length]};
}
const cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(d=>[calc(d,d.values.map(()=>true)),calc(d,d.mask)])));
