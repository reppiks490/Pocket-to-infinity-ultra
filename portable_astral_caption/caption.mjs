function astralCaptionCompute(route,a,need){
 const bound=360000000;
 const int=(x,min,max)=>{need(Number.isSafeInteger(x)&&x>=min&&x<=max);return x};
 const pyWS=/[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/u;
 const trim=s=>s.replace(/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/gu,'');
 let count=0,last=-1;need(Array.isArray(a.cues)&&a.cues.length>=1&&a.cues.length<=128);
 const rows=a.cues.map(c=>{need(Array.isArray(c)&&c.length===3);let [s,e,t]=c;int(s,0,bound-1);int(e,1,bound-1);need(s<e&&s>=last);last=s;need(typeof t==='string'&&Array.from(t).length>=1&&Array.from(t).length<=512&&Array.from(t).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff})&&!/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(t));count+=Array.from(t).length;need(count<=24000);t=trim(t.replace(/\r\n?/g,'\n'));need(t&&t.split('\n').every(x=>trim(x))&&!t.includes('-->'));return [s,e,t]});
 if(route==='caption.coverage'){
  let end=Math.max(...rows.map(r=>r[1])),d=int(a.duration_ms,0,bound);need(d===0||d>=end);d=d||end;let mg=int(a.minimum_gap,0,bound),events=new Map([[0,0],[d,0]]);
  for(const [s,e] of rows){events.set(s,(events.get(s)||0)+1);events.set(e,(events.get(e)||0)-1)}
  let active=0,peak=0,prev=0,busy=0,overlap=0,gaps=[];
  for(const [at,delta] of [...events.entries()].sort((a,b)=>a[0]-b[0])){let span=at-prev;if(active)busy+=span;else if(span&&span>=mg)gaps.push([prev,at]);if(active>1)overlap+=span;active+=delta;peak=Math.max(peak,active);prev=at}
  const words=rows.reduce((n,r)=>n+trim(r[2]).split(new RegExp(pyWS.source+'+','u')).length,0);
  const rounded=(n,d,p)=>{let x=BigInt(n)*10n**BigInt(p),den=BigInt(d),q=x/den,r=x%den;if(2n*r>den||(2n*r===den&&q%2n===1n))q++;return Number(q)/10**p};
  return {occupied_ms:busy,overlap_ms:overlap,silence_ms:d-busy,peak,duration_ms:d,coverage_percent:rounded(100*busy,d,3),words,words_per_covered_minute:rounded(60000*words,busy,2),gaps};
 }
 if(route==='caption.cut'){
  const s=int(a.start_ms,0,bound),e=int(a.end_ms,0,bound);need(s<e&&typeof a.rebase==='boolean');const o=a.rebase?s:0,cues=[],kept=[];
  rows.forEach(([x,y,t],i)=>{if(x<e&&y>s){cues.push([Math.max(x,s)-o,Math.min(y,e)-o,t]);kept.push(i+1)}});need(cues.length>0);return {cues,kept,duration_ms:e-s};
 }
 if(route==='caption.clear_overlaps'){
  const g=int(a.gap_ms,0,2000),m=int(a.min_duration_ms,1,60000),out=[],changed=[];let lost=0;
  rows.forEach(([s,e,t],i)=>{let end=i+1<rows.length?Math.min(e,rows[i+1][0]-g):e;if(end!==e){need(end-s>=m);changed.push(i+1);lost+=e-end}out.push([s,end,t])});
  return {cues:out,changed,removed_ms:lost};
 }
 if(route==='caption.frames'){
  const den=int(a.denominator,1,10000),num=int(a.numerator,den,240*den),near=(n,d)=>Number((2n*BigInt(n)+BigInt(d))/(2n*BigInt(d)));let worst=0,frames=[],cues=[];
  for(const [s,e,t] of rows){let i=near(s*num,1000*den),j=near(e*num,1000*den);need(i<j);let x=near(i*1000*den,num),y=near(j*1000*den,num);need(y<bound);worst=Math.max(worst,Math.abs(x-s),Math.abs(y-e));frames.push([i,j]);cues.push([x,y,t])}
  return {cues,frames,max_error_ms:worst,numerator:num,denominator:den};
 }
 need(false);
}
export function execute(route,a){const keys={"caption.coverage":["cues","duration_ms","minimum_gap"],"caption.cut":["cues","start_ms","end_ms","rebase"],"caption.clear_overlaps":["cues","gap_ms","min_duration_ms"],"caption.frames":["cues","numerator","denominator"]}[route];const need=x=>{if(!x)throw Error("Invalid bounded timed text")};need(keys&&a&&typeof a==="object"&&!Array.isArray(a)&&Object.keys(a).length===keys.length&&keys.every(k=>Object.hasOwn(a,k)));return astralCaptionCompute(route,a,need)}
