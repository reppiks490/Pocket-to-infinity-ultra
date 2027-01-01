import fs from 'node:fs';
const abs=x=>x<0n?-x:x;
function gcd(a,b){a=abs(a);b=abs(b);while(b)[a,b]=[b,a%b];return a}
function R(n,d=1n){if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]}
const add=(a,b)=>R(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>add(a,[-b[0],b[1]]),mul=(a,b)=>R(a[0]*b[0],a[1]*b[1]),div=(a,b)=>R(a[0]*b[1],a[1]*b[0]),str=a=>a[1]===1n?String(a[0]):a.join('/');
function parse(s){if(s.includes('/'))return R(...s.split('/').map(BigInt));if(s.includes('.')){const [a,b]=s.split('.');return R(BigInt(a+b),10n**BigInt(b.length))}return R(BigInt(s))}
const zero=R(0n),pow=(x,i)=>R(x[0]**BigInt(i),x[1]**BigInt(i));
function calc(d){const c=d.coefficients.map(parse),[a,b]=d.bounds.map(parse);
 const value=x=>c.reduce((n,v,i)=>add(n,mul(v,pow(x,i))),zero);
 const derivative=x=>c.reduce((n,v,i)=>i?add(n,mul(mul(R(BigInt(i)),v),pow(x,i-1))):n,zero);
 const integral=c.reduce((n,v,i)=>add(n,div(mul(v,sub(pow(b,i+1),pow(a,i+1))),R(BigInt(i+1)))),zero);
 return {derivative:(c.length===1?[zero]:c.slice(1).map((v,i)=>mul(v,R(BigInt(i+1))))).map(str),primitive_zero_constant:[zero,...c.map((v,i)=>div(v,R(BigInt(i+1))))].map(str),value_at_start:str(value(a)),value_at_end:str(value(b)),derivative_at_start:str(derivative(a)),derivative_at_end:str(derivative(b)),signed_integral:str(integral)}
}
const d=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(d.map(calc)));
