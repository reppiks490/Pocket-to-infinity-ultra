function astralTranscriptWebCompute(route,a,need){
 const bound=360000000,len=s=>Array.from(s).length;
 const ws='[\\u0009-\\u000d\\u001c-\\u0020\\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]';
 const trim=s=>s.replace(new RegExp('^'+ws+'+|'+ws+'+$','gu'),'');
 const normalize=s=>trim(s).split(new RegExp(ws+'+','u')).join(' ');
 const int=(v,lo,hi)=>{need(Number.isSafeInteger(v)&&v>=lo&&v<=hi);return v};
 const txt=(v,cap)=>{need(typeof v==='string'&&len(v)>=1&&len(v)<=cap&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029\ufffe\uffff]/u.test(v)&&Array.from(v).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff}));return v};
 const rows=v=>{need(Array.isArray(v)&&v.length>=1&&v.length<=128);let count=0,last=-1;return v.map(c=>{need(Array.isArray(c)&&c.length===3);let [s,e,t]=c;int(s,0,bound-1);int(e,1,bound-1);need(s<e&&s>=last);last=s;count+=len(txt(t,512));need(count<=24000);t=trim(t.replace(/\r\n?/g,'\n'));need(t&&t.split('\n').every(x=>trim(x))&&!t.includes('-->'));return [s,e,t]})};
 if(route==='caption.transcript'){
  let pause=int(a.pauseMs,0,bound),paragraphs=[],startsMs=[],end=0;
  for(const [s,e,t] of rows(a.cues)){let p=normalize(t);if(!paragraphs.length||s-end>=pause){paragraphs.push(p);startsMs.push(s)}else paragraphs[paragraphs.length-1]+=' '+p;end=Math.max(end,e)}
  return {paragraphs,startsMs,text:paragraphs.join('\n\n')};
 }
 if(route==='caption.segment'){
  const width=int(a.width,8,120),lines=int(a.lines,1,4),duration=int(a.durationMs,1,bound-1),t=normalize(txt(a.text,12000));need(t);
  // Python TextWrapper without hyphen-specific splitting; Unicode code points.
  const chunks=t.split(/( )/),wrapped=[];
  let i=0;
  while(i<chunks.length){
   const current=[];let size=0;
   if(wrapped.length&&chunks[i]===' ')i++;
   while(i<chunks.length&&size+len(chunks[i])<=width){current.push(chunks[i]);size+=len(chunks[i]);i++}
   if(i<chunks.length&&len(chunks[i])>width&&size<width){
    let word=Array.from(chunks[i]),take=width-size;current.push(word.slice(0,take).join(''));chunks[i]=word.slice(take).join('');if(!chunks[i])i++;
   }
   if(current.at(-1)===' ')current.pop();
   if(current.length)wrapped.push(trim(current.join('')));
   need(wrapped.length<=128*lines);
  }
  const parts=[];for(let k=0;k<wrapped.length;k+=lines)parts.push(wrapped.slice(k,k+lines).join('\n'));
  need(parts.length>=1&&parts.length<=128);
  const total=parts.reduce((n,s)=>n+len(s),0),near=(n,d)=>{let x=BigInt(n),den=BigInt(d),q=x/den,r=x%den;if(2n*r>den||2n*r===den&&q%2n===1n)q++;return Number(q)};
  let used=0,start=0,cues=[];
  for(const s of parts){used+=len(s);let end=near(duration*used,total);cues.push([start,end,s]);start=end}
  return {cues:rows(cues),count:cues.length};
 }
 need(false);
}
const fields={'caption.transcript':['cues','pauseMs'],'caption.segment':['text','durationMs','width','lines']};
export async function execute(route,a){
 const need=x=>{if(!x)throw Error('Invalid bounded caption input')};
 need(Object.hasOwn(fields,route)&&a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).length===fields[route].length&&fields[route].every(k=>Object.hasOwn(a,k)));
 return astralTranscriptWebCompute(route,a,need);
}
