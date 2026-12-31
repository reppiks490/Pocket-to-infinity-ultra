import fs from "node:fs";import crypto from "node:crypto";import assert from "node:assert/strict";
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const raw=fs.readFileSync(process.argv[2]);assert.equal(sha(raw),"7d7a45cf63a52b8957877913641f0296e3cdd48c94bae722fa1c8e54518708fa");
const r=JSON.parse(raw);
function gcd(a,b){a=a<0n?-a:a;while(b){[a,b]=[b,a%b]}return a}
function fmt(a,b){const g=gcd(a,b);a/=g;b/=g;return b===1n?String(a):a+"/"+b}
// Rates in 1/18 m/s and durations in 1/2 s, independently specified.
const v=[5n,9n,-5n],w=[2n,4n,1n];const sum=x=>x.reduce((a,b)=>a+b,0n);
const t=sum(w),n=sum(v.map((x,i)=>x*w[i]));
assert.equal(fmt(n,36n),r.total);assert.equal(fmt(t,2n),r.duration);
assert.equal(fmt(n,18n*t),r.mean);assert.equal(fmt(t*t,sum(w.map(x=>x*x))),r.ess);
const lines=["segment,rate_m_per_s,seconds,net_m,leave_one_out_m_per_s"];
for(let i=0;i<v.length;i++){const loo=fmt(n-v[i]*w[i],18n*(t-w[i]));lines.push([i+1,fmt(v[i],18n),fmt(w[i],2n),fmt(v[i]*w[i],36n),loo].join(","))}
const csv=Buffer.from(lines.join("\r\n")+"\r\n");assert.equal(sha(csv),r.worksheet_sha256);
const wrong=fmt(sum(v),18n*3n);assert.equal(wrong,r.wrong_unweighted);assert.notEqual(wrong,r.mean);
console.log(JSON.stringify({schema:"saffron-rational-rate-node-oracle-v1",node:process.version,source_receipt_sha256:sha(raw),mean:r.mean,net:r.total,duration:r.duration,ess:r.ess,wrong_unweighted:wrong,worksheet_sha256:sha(csv),grade:"actual independent Node integer arithmetic reference; not installed host"},null,2));
