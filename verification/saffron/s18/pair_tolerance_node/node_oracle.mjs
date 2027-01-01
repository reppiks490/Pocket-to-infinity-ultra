import fs from 'node:fs';
const abs=x=>x<0n?-x:x;
function le(x,y){return x[0]*y[1]<=y[0]*x[1]}
function mul(x,y){return [x[0]*y[0],x[1]*y[1]]}
function sub(x,y){return [x[0]*y[1]-y[0]*x[1],x[1]*y[1]]}
function cmp(x,y,a,r){const delta=sub(y,x),e=[abs(delta[0]),delta[1]],l=mul(r,[abs(x[0]),x[1]]),limit=le(a,l)?l:a;return {within:le(e,a)||le(e,l),abs_pass:le(e,a),rel_pass:le(e,l),margin:sub(limit,e).map(String)}}
function round(x,p,m){let [n,d]=x,s=10n**BigInt(p),v=abs(n)*s,q=v/d,lo=v-q*d,hi=d-lo;
 if(hi<lo||(hi===lo&&(m==='half_up'||q%2n===1n)))q++;
 return [n<0n?-q:q,s]}
let cases=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(cases.map(v=>{let [x,y,a,r]=v.map(q=>q.map(BigInt)),e=cmp(x,y,a,r);return [e,[0,1,2,12,40].flatMap(p=>['half_even','half_up'].map(m=>cmp(round(x,p,m),round(y,p,m),a,r)))]})))
