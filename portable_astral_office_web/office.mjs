function astralOfficeWebCompute(route,a,need){
 const XML='<?xml version="1.0" encoding="UTF-8"?>',WORD='http://schemas.openxmlformats.org/wordprocessingml/2006/main',OO='application/vnd.openxmlformats-officedocument.',OD='application/vnd.oasis.opendocument.',NS='urn:oasis:names:tc:opendocument:xmlns:';
 const len=s=>Array.from(s).length,esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'}[c]));
 const checked=(s,n,empty=false,single=false)=>{need(typeof s==='string'&&len(s)<=n&&(empty||s.replace(/^[ \t\r\n]+|[ \t\r\n]+$/g,''))&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufffe\uffff]/u.test(s)&&Array.from(s).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff})&&(!single||!/[\r\n\t]/.test(s)));return s.replace(/\r\n?/g,'\n')};
 const enc=new TextEncoder();
 const crc32=bytes=>{let crc=-1;for(let x of bytes){crc^=x;for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}return (crc^-1)>>>0};
 const pack=(...args)=>{const size=args.reduce((s,[w])=>s+w,0),b=new Uint8Array(size),v=new DataView(b.buffer);let o=0;for(let [w,x] of args){if(w===2)v.setUint16(o,x,true);else v.setUint32(o,x,true);o+=w}return b};
 const concat=arr=>{let n=arr.reduce((s,v)=>s+v.length,0),out=new Uint8Array(n),i=0;for(let v of arr){out.set(v,i);i+=v.length}return out};
 const zip=parts=>{need(parts.length===3);const local=[],central=[];let offset=0;for(let [name,content] of parts){need(['_rels/.rels','word/document.xml','[Content_Types].xml','mimetype','META-INF/manifest.xml','content.xml'].includes(name));const n=enc.encode(name),raw=enc.encode(content),crc=crc32(raw),size=raw.length;
 const lh=pack([4,0x04034b50],[2,20],[2,0],[2,0],[2,0],[2,0x2821],[4,crc],[4,size],[4,size],[2,n.length],[2,0]);
 const ch=pack([4,0x02014b50],[2,20],[2,20],[2,0],[2,0],[2,0],[2,0x2821],[4,crc],[4,size],[4,size],[2,n.length],[2,0],[2,0],[2,0],[2,0],[4,0],[4,offset]);
 local.push(lh,n,raw);central.push(ch,n);offset+=lh.length+n.length+raw.length}
 const c=concat(central),end=pack([4,0x06054b50],[2,0],[2,0],[2,parts.length],[2,parts.length],[4,c.length],[4,offset],[2,0]),out=concat([...local,c,end]);need(out.length>0&&out.length<=85000);return out};
 const art=(name,mime,parts,meta)=>{let raw=zip(parts),buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));return {...meta,file:{name,mime,base64:btoa(buf)},bytes:raw.length}};
 if(route==='doc.docx_create'){
  const t=checked(a.title,120,false,true),author=checked(a.author,120,true,true);need(Array.isArray(a.paragraphs)&&a.paragraphs.length>=1&&a.paragraphs.length<=64);
  const p=a.paragraphs.map(v=>checked(v,1200));need(p.reduce((n,v)=>n+len(v),0)<=8000&&p.reduce((n,v)=>n+(v.match(/[\n\t]/g)||[]).length,0)<=128);
  const para=(s,size,color,bold=false)=>{let value=esc(s).replace(/\n/g,'</w:t><w:br/><w:t xml:space="preserve">').replace(/\t/g,'</w:t><w:tab/><w:t xml:space="preserve">');return '<w:p><w:pPr><w:spacing w:after="180" w:line="310"/></w:pPr><w:r><w:rPr>'+(bold?'<w:b/>':'')+'<w:color w:val="'+color+'"/><w:sz w:val="'+size+'"/></w:rPr><w:t xml:space="preserve">'+value+'</w:t></w:r></w:p>'};
  const body=para(t,48,'123C55',true)+(author?para(author,22,'106E66'):'')+p.map(s=>para(s,23,'222F3C')).join(''),content=XML+'<w:document xmlns:w="'+WORD+'"><w:body>'+body+'</w:body></w:document>',mime=OO+'wordprocessingml.document';
  const rel=XML+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',types=XML+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="'+mime+'.main+xml"/></Types>';
  return art('report.docx',mime,[['_rels/.rels',rel],['word/document.xml',content],['[Content_Types].xml',types]],{title:t,paragraphs:p.length});
 }
 if(route==='doc.odt_create'){
  const e=a.sections;need(e&&typeof e==='object'&&!Array.isArray(e));const entries=Object.entries(e);need(entries.length>=1&&entries.length<=32);let parts=[],size=0,count=0;
  const od=s=>esc(s).replace(/ {2,}|^ | $/g,m=>'<text:s text:c="'+m.length+'"/>').replace(/\t/g,'<text:tab/>');
  for(const [k,v] of entries){const h=checked(k,120,false,true);need(!/^[0-9]+$/.test(h));const body=checked(v,2000);size+=len(h)+len(body);need(size<=8000);parts.push('<text:h text:outline-level="1">'+od(h)+'</text:h>');for(const line of body.split('\n')){count++;need(count<=128);parts.push('<text:p>'+od(line)+'</text:p>')}}
  const mime=OD+'text',manifest=XML+'<manifest:manifest xmlns:manifest="'+NS+'manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="'+mime+'"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>',content=XML+'<office:document-content xmlns:office="'+NS+'office:1.0" office:version="1.2" xmlns:text="'+NS+'text:1.0"><office:body><office:text>'+parts.join('')+'</office:text></office:body></office:document-content>';
  return art('manuscript.odt',mime,[['mimetype',mime],['META-INF/manifest.xml',manifest],['content.xml',content]],{sections:entries.length,paragraphs:count});
 }
 need(false);
}
export async function run(route,a){
 if(!['doc.docx_create','doc.odt_create'].includes(route)||!a||typeof a!=='object'||Array.isArray(a))throw Error('Invalid route or input');
 const keys=route==='doc.docx_create'?['title','paragraphs','author']:['sections'];
 if(Object.keys(a).length!==keys.length||keys.some(k=>!Object.hasOwn(a,k)))throw Error('Incorrect fields');
 const r=astralOfficeWebCompute(route,a,x=>{if(!x)throw Error('Invalid bounded office input')});
 const raw=Uint8Array.from(atob(r.file.base64),c=>c.charCodeAt(0));return {...r,sha256:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('')};
}
