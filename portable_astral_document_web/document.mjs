function astralDocumentCompute(route,a,need){
 const ws='[\\u0009-\\u000d\\u001c-\\u0020\\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]';
 const trim=s=>s.replace(new RegExp('^'+ws+'+|'+ws+'+$','gu'),'');
 const len=s=>Array.from(s).length;
 const txt=(s,cap,empty=false,single=false)=>{need(typeof s==='string'&&len(s)<=cap&&(empty||trim(s))&&Array.from(s).every(c=>{let n=c.codePointAt(0);return !((n<32&&![9,10,13].includes(n))||n===127||(n>=0xd800&&n<=0xdfff)||n===0xfffe||n===0xffff)})&&(!single||!/[\r\n\t]/.test(s)));return s};
 const seq=(v,n)=>{need(Array.isArray(v)&&v.length>=1&&v.length<=n);return v};
 const py=s=>s===true?'True':s===false?'False':String(s);
 const esc=s=>py(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'}[c]));
 const art=(name,mime,data,meta)=>{let raw=new TextEncoder().encode(data);need(raw.length>0&&raw.length<=85000);let buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));return {...meta,file:{name,mime,base64:btoa(buf)},bytes:raw.length}};
 const table=()=>{let h=seq(a.headers,24).map(s=>txt(s,80,false,true)),r=seq(a.rows,256);need(new Set(h).size===h.length&&h.length*r.length<=2048);let count=0;for(let row of r){need(Array.isArray(row)&&row.length===h.length);for(let v of row){need(v===null||typeof v==='boolean'||Number.isSafeInteger(v)&&Math.abs(v)<=1e12||typeof v==='string');if(typeof v==='string'){txt(v,512,true);count+=len(v)}}}need(count<=24000);return [h,r]};
 const css="*{box-sizing:border-box}body{font:16px/1.5 system-ui;color:#1f3449;margin:5% auto;\n    max-width:900px;padding:1em}h1,h2{line-height:1.15}h2,th,summary{color:#146b62}\n    td,th{padding:.6em;text-align:left;border-bottom:1px solid #bfcfd2;vertical-align:top}\n    table{width:100%;border-collapse:collapse}tr:nth-child(even){background:#f2f6f8}\n    tr,li,details{break-inside:avoid}main{overflow-wrap:anywhere}summary{cursor:pointer;font-weight:bold}\n    @media print{body{margin:0;padding:0}h2{break-after:avoid}}";
 const page=(name,title,body,extra,meta)=>art(name+'.html','text/html;charset=utf-8',`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>${esc(title)}</title><style>${css}${extra}</style><body><main><h1>${esc(title)}</h1>${body}</main></body></html>`,meta);
 if(route==='doc.opml_create'){
  const title=txt(a.title,120,false,true);let depth=0,levels=0,roots=0,body='';
  for(const row of seq(a.topics,128)){need(Array.isArray(row)&&row.length===2);const [d,t]=row;need(Number.isSafeInteger(d)&&d>=0&&d<=Math.min(depth,12));txt(t,120,false,true);roots+=Number(d===0);body+='</outline>'.repeat(depth-d)+'<outline text="'+esc(t)+'">';depth=d+1;levels=Math.max(levels,depth)}
  return art('outline.opml','text/x-opml','<?xml version="1.0" encoding="UTF-8"?><opml version="2.0"><head><title>'+esc(title)+'</title></head><body>'+body+'</outline>'.repeat(depth)+'</body></opml>',{levels,roots,topics:a.topics.length});
 }
 if(route==='doc.rtf_create'){
  const recipient=txt(a.recipient,120,false,true),sender=txt(a.sender,120,false,true),address=txt(a.address,500,true),body=seq(a.body,64).map(s=>txt(s,1000));need(body.reduce((s,t)=>s+len(t),0)<=12000);
  const rtf=s=>{let out='';s=s.replace(/\r\n/g,'\n');for(let i=0;i<s.length;i++){let n=s.charCodeAt(i);if(n>=32&&n<127){let c=s[i];out+=('{}\\'.includes(c)?'\\':'')+c}else if(n===10||n===13)out+='\\line ';else out+='\\u'+(n>=32768?n-65536:n)+'?'}return out};
  const lines=[...(address?[address]:[]),'Dear '+recipient+',',...body,'Sincerely,\n'+sender],data='{\\rtf1\\ansi\\uc1{\\fonttbl{\\f0 Arial;}}\\f0\\fs24\\sa220 '+lines.map(rtf).join('\\par ')+'}';
  return art('letter.rtf','application/rtf',data,{paragraphs:body.length,recipient});
 }
 if(route==='doc.slide_deck'){
  const title=txt(a.title,60,false,true),slides=seq(a.slides,40);let count=0;const body=slides.map((slide,i)=>{need(Array.isArray(slide)&&slide.length>=2&&slide.length<=6);slide.forEach(s=>txt(s,60,false,true));count+=slide.length-1;return '<section><small>'+String(i+1).padStart(2,'0')+' / '+String(slides.length).padStart(2,'0')+'</small><h2>'+esc(slide[0])+'</h2><ul>'+slide.slice(1).map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul></section>'}).join('');
  const extra='@page{size:landscape}section,h1{padding:6%;border-top:6px solid #146b62;\n    min-height:60vh;break-before:page;margin:0}h1{font-size:3em;break-before:auto}li{font-size:1.2em;margin:.45em 0}\n    @media screen{section,h1{box-shadow:0 1px 15px #0002;margin-bottom:2em}}';
  return page('slides',title,body,extra,{slides:slides.length+1,bullets:count});
 }
 if(route==='doc.web_table'){
  const title=txt(a.title,100,false,true),[h,r]=table(),head=h.map(k=>'<th scope="col">'+esc(k)+'</th>').join(''),data=r.map(row=>'<tr>'+row.map(v=>'<td>'+(v===null?'':esc(v))+'</td>').join('')+'</tr>').join('');
  return page('table',title,'<table><thead><tr>'+head+'</tr></thead><tbody>'+data+'</tbody></table>','',{cells:r.length*h.length});
 }
 if(route==='doc.delimited_file'){
  const [h,r]=table();need(['comma','semicolon','tab'].includes(a.delimiter)&&typeof a.bom==='boolean');
  let protectedCount=0;const sep={comma:',',semicolon:';',tab:'\t'}[a.delimiter],cell=v=>{if(typeof v==='string'){let s=v.normalize('NFKC').replace(new RegExp('^'+ws+'+','u'),'');while(s&&/^\p{Cf}/u.test(s)){s=Array.from(s).slice(1).join('').replace(new RegExp('^'+ws+'+','u'),'')}if(/^[\t\r\n]/.test(v)||/^[=+@-]/.test(s)){v="'"+v;protectedCount++}}return '"'+(v===null?'':py(v)).replace(/"/g,'""')+'"'};
  const data=(a.bom?'\ufeff':'')+[h,...r].map(row=>row.map(cell).join(sep)).join('\r\n')+'\r\n',tab=a.delimiter==='tab';
  return art(tab?'table.tsv':'table.csv',tab?'text/tab-separated-values':'text/csv',data,{rows:r.length,columns:h.length,delimiter:a.delimiter,protected:protectedCount,bom:a.bom});
 }
 need(false);
}
async function astralDocumentWithHash(value){
 const raw=Uint8Array.from(atob(value.file.base64),c=>c.charCodeAt(0));
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
 return {...value,sha256:Array.from(digest,c=>c.toString(16).padStart(2,'0')).join('')};
}
export async function execute(route,a){const keys={"doc.opml_create":["topics","title"],"doc.rtf_create":["recipient","body","sender","address"],"doc.slide_deck":["title","slides"],"doc.web_table":["title","headers","rows"],"doc.delimited_file":["headers","rows","delimiter","bom"]}[route];const need=x=>{if(!x)throw Error("Invalid bounded document input")};need(keys&&a&&typeof a==="object"&&!Array.isArray(a)&&Object.keys(a).length===keys.length&&keys.every(k=>Object.hasOwn(a,k)));return astralDocumentWithHash(astralDocumentCompute(route,a,need))}
