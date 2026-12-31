export function meridianSensorCompute(route,a,need=(ok)=>{if(!ok)throw Error('Invalid bounded input')}){
 const num=(x,lo,hi)=>{need(typeof x==='number'&&Number.isFinite(x)&&x>=lo&&x<=hi);return x};
 const int=(x,lo,hi)=>{need(Number.isSafeInteger(x)&&x>=lo&&x<=hi);return x};
 const seq=(v,lo,hi)=>{need(Array.isArray(v)&&v.length>=2&&v.length<=1024);return v.map(x=>num(x,lo,hi))};
 const times=v=>{const t=seq(v,-1e9,1e9);need(t.every((x,i)=>!i||x-t[i-1]>=1e-6));return t};
  const sum=a=>a.reduce((s,v)=>s+v,0);
 const fields=route==='sensor.allan'?['sampleRate','values']:route==='sensor.triaxial'?['x','y','z']:[];need(fields.length>0&&a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).sort().join(',')===fields.join(','));
 if(route==='sensor.allan'){
  const x=seq(a.values,-1e6,1e6),rate=num(a.sampleRate,1e-6,1e8),levels=[];
  for(let m=1;m*2<=x.length;m*=2){
   const n=x.length-2*m+1,differences=[];
   for(let i=0;i<n;i++){
    let s=0,c=0;
    // Compensated signed sample summation avoids common-prefix cancellation.
    for(let j=0;j<m;j++)for(const v of [x[i+m+j],-x[i+j]]){const next=s+v;c+=Math.abs(s)>=Math.abs(v)?(s-next)+v:(v-next)+s;s=next;}
    differences.push((s+c)/m);
   }
   levels.push({blockSamples:m,tauSeconds:m/rate,pairs:n,deviation:Math.hypot(...differences)/Math.sqrt(2*n)});
  }
  return {levels};
 }
 if(route==='sensor.triaxial'){
  const axes=[a.x,a.y,a.z].map(v=>seq(v,-1e6,1e6)),n=axes[0].length;need(axes.every(v=>v.length===n));
  const squares=axes[0].map((_,i)=>sum(axes.map(t=>t[i]*t[i]))),means=axes.map(v=>v[0]+sum(v.map(t=>t-v[0]))/n),peak=Math.max(...squares);
  return {values:squares.map(Math.sqrt),peak:Math.sqrt(peak),peakIndex:squares.indexOf(peak),vectorRms:Math.sqrt(sum(squares)/n),dynamicRms:Math.sqrt(sum(axes.map((v,j)=>sum(v.map(t=>(t-means[j])**2))))/n),axisMeans:means};
 }
 need(false);
}
