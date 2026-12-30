function astralCaptionWebCompute(route,a,need){
 const bound=360000000, len=s=>Array.from(s).length;
 const trim=s=>s.replace(/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/gu,'');
 const int=(v,lo,hi)=>{need(Number.isSafeInteger(v)&&v>=lo&&v<=hi);return v};
 const real=(v,lo,hi)=>{need(typeof v==='number'&&Number.isFinite(v)&&v>=lo&&v<=hi);return v};
 const text=(v,cap)=>{need(typeof v==='string'&&len(v)>=1&&len(v)<=cap&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029\ufffe\uffff]/u.test(v)&&Array.from(v).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff}));return v};
 const plain=s=>trim(s.replace(/\r\n?/g,'\n'));
 const rows=v=>{need(Array.isArray(v)&&v.length>=1&&v.length<=128);let count=0,last=-1;return v.map(c=>{need(Array.isArray(c)&&c.length===3);let [s,e,t]=c;int(s,0,bound-1);int(e,1,bound-1);need(s<e&&s>=last);last=s;count+=len(text(t,512));need(count<=24000);t=plain(t);need(t&&t.split('\n').every(x=>trim(x))&&!t.includes('-->'));return [s,e,t]})};
 const time=(ms,sep=',')=>{let h=Math.floor(ms/3600000),m=Math.floor(ms/60000)%60,s=Math.floor(ms/1000)%60;return [h,m,s].map(x=>String(x).padStart(2,'0')).join(':')+sep+String(ms%1000).padStart(3,'0')};
 const readTime=v=>{let m=/^([0-9]{2}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})$/.exec(trim(v));need(m);return ((Number(m[1])*60+Number(m[2]))*60+Number(m[3]))*1000+Number(m[4])};
 const read=v=>{let s=plain(text(v,40000).replace(/^\ufeff+/u,'')),blocks=s.split(/\n(?:[ \t]*\n)+/);need(blocks.length<=128);return rows(blocks.map(b=>{let l=b.split('\n');need(l.length>=3&&/^[0-9]{1,6}$/.test(trim(l[0])));let times=l[1].split('-->');need(times.length===2);return [readTime(times[0]),readTime(times[1]),l.slice(2).join('\n')]}))};
 const art=(name,mime,data,meta)=>{let raw=new TextEncoder().encode(data);need(raw.length>0&&raw.length<=85000);let buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));return {...meta,file:{name,mime,base64:btoa(buf)},bytes:raw.length}};
 const srt=v=>{let r=rows(v);need(r.every(x=>!/[<>]/.test(x[2])));return art('subtitles.srt','application/x-subrip',r.map(([s,e,t],i)=>(i+1)+'\n'+time(s)+' --> '+time(e)+'\n'+t+'\n').join('\n'),{count:r.length,lastEndMs:r.at(-1)[1]})};
 if(route==='caption.srt_create')return srt(a.cues);
 if(route==='caption.srt_read'){let r=read(a.text);return {count:r.length,cues:r,durationMs:Math.max(...r.map(x=>x[1]))-r[0][0]}}
 if(route==='caption.webvtt'){need(['start','end','center','left','right'].includes(a.align));let r=rows(a.cues);let esc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));return art('track.vtt','text/vtt','WEBVTT\n\n'+r.map(([s,e,t])=>time(s,'.')+' --> '+time(e,'.')+' align:'+a.align+'\n'+esc(t)+'\n').join('\n'),{count:r.length,firstTime:time(r[0][0],'.')})}
 if(route==='caption.retime'){let offset=int(a.offsetMs,-bound,bound),scale=real(a.scale,0.01,100),round=x=>{let lo=Math.floor(x),rem=x-lo;return rem>0.5||(rem===0.5&&lo%2===1)?lo+1:lo};let r=read(a.text).map(([s,e,t])=>[round(s*scale)+offset,round(e*scale)+offset,t]);return {...srt(r),firstStartMs:r[0][0]}}
 if(route==='caption.audit'){let maxCps=real(a.maxCps,0.1,1000),maxWidth=int(a.maxWidth,1,512),minMs=int(a.minMs,1,bound),r=rows(a.cues),end=0,out={overlap:[],brief:[],longLine:[],fast:[]};r.forEach(([s,e,t],i)=>{if(s<end)out.overlap.push(i+1);if(e-s<minMs)out.brief.push(i+1);if(len(t.replace(/\n/g,' '))*1000>(e-s)*maxCps)out.fast.push(i+1);if(t.split('\n').some(x=>len(x)>maxWidth))out.longLine.push(i+1);end=Math.max(end,e)});return {...out,flagged:[...new Set(Object.values(out).flat())].sort((x,y)=>x-y)}}
 need(false);
}

const fields={
'caption.srt_create':['cues'],'caption.srt_read':['text'],'caption.webvtt':['cues','align'],'caption.retime':['text','offsetMs','scale'],'caption.audit':['cues','maxCps','maxWidth','minMs']};
export async function execute(route,a){
 const need=x=>{if(!x)throw Error('Invalid bounded caption input')};
 need(Object.hasOwn(fields,route)&&a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).length===fields[route].length&&fields[route].every(k=>Object.hasOwn(a,k)));
 const r=astralCaptionWebCompute(route,a,need);
 if(!r.file)return r;
 const raw=Uint8Array.from(atob(r.file.base64),c=>c.charCodeAt(0));
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
 return {...r,sha256:Array.from(digest,c=>c.toString(16).padStart(2,'0')).join('')};
}
