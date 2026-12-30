function astralPrintWebCompute(route,a,need){
 const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'}[c]));
 const art=(name,mime,raw,meta)=>{need(raw.length>0&&raw.length<=85000);let buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));return {...meta,file:{name,mime,base64:btoa(buf)},bytes:raw.length}};
 if(route==='print.month'){
  const {year:y,month:m,events:e}=a;need(Number.isInteger(y)&&y>=1&&y<=9999&&Number.isInteger(m)&&m>=1&&m<=12&&e&&typeof e==='object'&&!Array.isArray(e));
  let days=[31,(y%4===0&&(y%100!==0||y%400===0))?29:28,31,30,31,30,31,31,30,31,30,31][m-1];
  for(let [k,v] of Object.entries(e)){need(/^[1-9][0-9]?$/.test(k)&&Number(k)<=days&&typeof v==='string'&&Array.from(v).length<=60&&Array.from(v).every(c=>{let n=c.codePointAt(0);return n>=32&&n!==127&&!(n>=0xd800&&n<=0xdfff)&&n!==0xfffe&&n!==0xffff}))}
  const d=new Date(0);d.setUTCFullYear(y,m-1,1);const first=(d.getUTCDay()+6)%7,weeks=Math.ceil((first+days)/7);
  const title='January February March April May June July August September October November December'.split(' ')[m-1]+' '+String(y).padStart(4,'0');
  const head='Mon Tue Wed Thu Fri Sat Sun'.split(' ').map(d=>'<th scope="col">'+d+'</th>').join('');
  let body='';for(let w=0;w<weeks;w++){body+='<tr>';for(let j=0;j<7;j++){let i=w*7+j-first+1;body+=i<1||i>days?'<td></td>':'<td><b>'+i+'</b><div>'+esc(e[String(i)]??'')+'</div></td>'}body+='</tr>'}
  const data='<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>'+title+'</title><style>@page{size:landscape}body{font:16px system-ui;color:#173b46}table{width:100%;table-layout:fixed;border-collapse:collapse}td,th{border:1px solid #acc2c5;vertical-align:top;padding:8px;overflow-wrap:anywhere}td{height:5.8em}td div{font-size:12px}th{background:#e9f1f0}</style><h1>'+title+'</h1><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></html>';
  return art('calendar.html','text/html;charset=utf-8',new TextEncoder().encode(data),{days,weeks});
 }
 if(route==='doc.pdf_create'){
  const {title:t,paragraphs:p}=a;
  const special='€\u0081‚ƒ„…†‡ˆ‰Š‹Œ\u008dŽ\u008f\u0090‘’“”•–—˜™š›œ\u009džŸ';
  const hex=s=>Array.from(s,c=>{let n=c.codePointAt(0);if(n>=128&&n<160)need(false);if(n>255){let j=special.indexOf(c);need(j>=0);n=j+128}return n.toString(16).padStart(2,'0')}).join('');
  const literal=(s,cap,multiline=false)=>{need(typeof s==='string'&&Array.from(s).length>=1&&Array.from(s).length<=cap&&s.replace(/^[ \n]+|[ \n]+$/g,'')&&!/[\x00-\x09\x0b-\x1f\x7f-\x9f]/u.test(s)&&(multiline||!s.includes('\n')));return hex(s)};
  literal(t,42);need(Array.isArray(p)&&p.length>=1&&p.length<=128&&p.every(v=>typeof v==='string')&&p.reduce((n,v)=>n+Array.from(v).length,0)<=16000);
  let lines=[];
  for(let v of p){literal(v,2000,true);if(lines.length)lines.push('');for(let raw of v.split('\n')){let line='';for(let word of raw.replace(/^ +| +$/g,'').split(/ +/)){if(!word)continue;if(line&&line.length+1+word.length>78){lines.push(line);line=''}while(word.length>78){lines.push(word.slice(0,78));word=word.slice(78)}if(word)line+=(line?' ':'')+word}lines.push(line)}}
  const pages=[];for(let i=0;i<lines.length;i+=43)pages.push(lines.slice(i,i+43));need(pages.length>=1&&pages.length<=24);
  const kids=pages.map((_,i)=>(4+i*2)+' 0 R').join(' '),objs=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids ['+kids+'] /Count '+pages.length+' >>','<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>'];
  pages.forEach((page,i)=>{objs.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F 3 0 R >> >> /Contents '+(5+i*2)+' 0 R >>');const data='BT /F 18 Tf 0.06 0.24 0.32 rg 46 735 Td <'+hex(t)+'> Tj\n0.12 g /F 11 Tf 0 -34 Td 15 TL\n'+page.map(line=>'<'+hex(line)+'> Tj T*\n').join('')+'ET BT /F 9 Tf 46 35 Td (Page '+(i+1)+' of '+pages.length+') Tj ET\n';objs.push('<< /Length '+data.length+' >>\nstream\n'+data+'endstream')});
  let out='%PDF-1.4\n%\xe2\xe3\xcf\xd3\n',xref=['0000000000 65535 f \n'];objs.forEach((obj,i)=>{xref.push(String(out.length).padStart(10,'0')+' 00000 n \n');out+=(i+1)+' 0 obj\n'+obj+'\nendobj\n'});let start=out.length;out+='xref\n0 '+xref.length+'\n'+xref.join('')+'trailer\n<< /Size '+xref.length+' /Root 1 0 R >>\nstartxref\n'+start+'\n%%EOF\n';
  return art('report.pdf','application/pdf',Uint8Array.from(out,c=>c.charCodeAt(0)),{pages:pages.length,lines:lines.length});
 }
 need(false)
}
export async function run(route,a){
 if(!['print.month','doc.pdf_create'].includes(route)||!a||typeof a!=='object'||Array.isArray(a))throw Error('Invalid route or input');
 const keys=route==='print.month'?['year','month','events']:['title','paragraphs'];
 if(Object.keys(a).length!==keys.length||keys.some(k=>!Object.hasOwn(a,k)))throw Error('Incorrect fields');
 const r=astralPrintWebCompute(route,a,x=>{if(!x)throw Error('Invalid bounded print input')});
 const raw=Uint8Array.from(atob(r.file.base64),c=>c.charCodeAt(0));
 return {...r,sha256:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('')};
}
