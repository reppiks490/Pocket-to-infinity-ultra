import fs from 'node:fs';
const abs=x=>x<0n?-x:x;
function gcd(a,b){a=abs(a);b=abs(b);while(b)[a,b]=[b,a%b];return a}
function R(n,d=1n){if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]}
const add=(a,b)=>R(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>add(a,[-b[0],b[1]]),cmp=(a,b)=>sub(a,b)[0],div=(a,b)=>R(a[0]*b[1],a[1]*b[0]),str=a=>a[1]===1n?String(a[0]):a.join('/');
function parse(s){if(s.includes('/'))return R(...s.split('/').map(BigInt));if(s.includes('.')){const [a,b]=s.split('.');return R(BigInt(a+b),10n**BigInt(b.length))}return R(BigInt(s))}
const zero=R(0n),min=(a,b)=>cmp(a,b)<0n?a:b,max=(a,b)=>cmp(a,b)>0n?a:b;
function evalCase(d){
 const [lo,hi]=d.domain.map(parse),a=d.left.map(x=>[parse(x.start),parse(x.end),x.label]),b=d.right.map(x=>[parse(x.start),parse(x.end),x.label]);
 const length=s=>s.reduce((n,[x,y])=>add(n,sub(y,x)),zero);
 let joint=zero,match=zero;
 for(const [x,y,k] of a)for(const [u,v,l] of b){const w=max(zero,sub(min(y,v),max(x,u)));joint=add(joint,w);if(k===l)match=add(match,w)}
 const al=length(a),bl=length(b),domain=sub(hi,lo);
 return {categories:[match,sub(joint,match),sub(al,joint),sub(bl,joint),add(sub(sub(domain,al),bl),joint)].map(str),joint:str(joint),fraction:joint[0]===0n?null:str(div(match,joint)),domain:str(domain)}
}
const data=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(data.map(evalCase)));
