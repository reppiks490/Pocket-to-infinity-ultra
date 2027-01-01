import fs from 'node:fs';
function parse(s){if(s.includes('/'))return s.split('/').map(BigInt);let sign=s.startsWith('-')?-1n:1n;let [a,b='']=s.replace(/^[+-]/,'').split('.');return [sign*BigInt(a+b),10n**BigInt(b.length)]}
function eq(x,y){return x[0]*y[1]===y[0]*x[1]}
function audit(d,mask){let a=d.values.map((v,i)=>mask[i]?parse(v):null),n=a.length,obs=a.filter(Boolean).length;
 return d.periods.map(k=>{let known=0,diffs=[],bad=new Set(),res=new Set();
 for(let i=0;i<n;i++)if(a[i]!==null){res.add(i%k);for(let j=i+1;j<n;j++)if(a[j]!==null&&(j-i)%k===0){let different=!eq(a[i],a[j]);if(j-i===k){known++;if(different)diffs.push(j)}if(different)bad.add(i%k)}}
 let conflict=[...bad].sort((a,b)=>a-b),full=bad.size?false:obs===n?true:null;
 return {known,diffs,conflict,residues:res.size,full,whole:full===null?null:full&&n%k===0,blocks:Math.floor(n/k),rem:n%k,status:bad.size?'disproven':obs===n?'verified':obs?'compatible_with_observations':'unobserved'}});
}
const cases=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(cases.map(d=>[audit(d,d.values.map(()=>true)),audit(d,d.mask)])));
