async function astralDocumentWithHash(value){
 const raw=Uint8Array.from(atob(value.file.base64),c=>c.charCodeAt(0));
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
 return {...value,sha256:Array.from(digest,c=>c.toString(16).padStart(2,'0')).join('')};
}

function astralOdsCompute(a,need){
 const XML='<?xml version="1.0" encoding="UTF-8"?>',NS='urn:oasis:names:tc:opendocument:xmlns:';
 const len=s=>Array.from(s).length,esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'}[c]));
 const checked=(s,n,empty=false,single=false)=>{need(typeof s==='string'&&len(s)<=n&&(empty||s.replace(/^[ \t\r\n]+|[ \t\r\n]+$/g,''))&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufffe\uffff]/u.test(s)&&Array.from(s).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff})&&(!single||!/[\r\n\t]/.test(s)));return s.replace(/\r\n?/g,'\n')};
 const enc=new TextEncoder();
 const crc32=bytes=>{let crc=-1;for(let x of bytes){crc^=x;for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}return (crc^-1)>>>0};
 const pack=(...args)=>{const size=args.reduce((s,[w])=>s+w,0),b=new Uint8Array(size),v=new DataView(b.buffer);let o=0;for(let [w,x] of args){if(w===2)v.setUint16(o,x,true);else v.setUint32(o,x,true);o+=w}return b};
 const concat=arr=>{let n=arr.reduce((s,v)=>s+v.length,0),out=new Uint8Array(n),i=0;for(let v of arr){out.set(v,i);i+=v.length}return out};
 const zip=parts=>{need(parts.length===3&&parts.every(([name],i)=>name===['mimetype','META-INF/manifest.xml','content.xml'][i]));const local=[],central=[];let offset=0;for(let [name,content] of parts){const n=enc.encode(name),raw=enc.encode(content),crc=crc32(raw),size=raw.length;
 const lh=pack([4,0x04034b50],[2,20],[2,0],[2,0],[2,0],[2,0x2821],[4,crc],[4,size],[4,size],[2,n.length],[2,0]);
 const ch=pack([4,0x02014b50],[2,20],[2,20],[2,0],[2,0],[2,0],[2,0x2821],[4,crc],[4,size],[4,size],[2,n.length],[2,0],[2,0],[2,0],[2,0],[4,0],[4,offset]);
 local.push(lh,n,raw);central.push(ch,n);offset+=lh.length+n.length+raw.length}
 const c=concat(central),end=pack([4,0x06054b50],[2,0],[2,0],[2,parts.length],[2,parts.length],[4,c.length],[4,offset],[2,0]),out=concat([...local,c,end]);need(out.length>0&&out.length<=85000);return out};
 const art=(name,mime,parts,meta)=>{let raw=zip(parts),buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));return {...meta,file:{name,mime,base64:btoa(buf)},bytes:raw.length}};

 const h=a.headers,r=a.rows;need(Array.isArray(h)&&h.length>=1&&h.length<=24&&Array.isArray(r)&&r.length>=1&&r.length<=128&&h.length*(r.length+1)<=1024);
 const heads=h.map(x=>checked(x,80,false,true));need(new Set(heads).size===heads.length&&r.every(row=>Array.isArray(row)&&row.length===h.length));
 let used=heads.reduce((n,v)=>n+len(v),0),numeric=0;
 const od=s=>esc(s).replace(/ {2,}|^ | $/g,m=>'<text:s text:c="'+m.length+'"/>').replace(/\t/g,'<text:tab/>').replace(/\n/g,'<text:line-break/>');
 const number=v=>{need(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e9);let s=v.toFixed(6);need(Number(s)===v);s=s.replace(/0+$/,'').replace(/\.$/,'');return s==='-0'||s===''?'0':s};
 const cell=v=>{if(v===null)return '<table:table-cell/>';let s,attr;if(typeof v==='boolean'){s=v?'true':'false';attr='office:value-type="boolean" office:boolean-value="'+s+'"'}else if(typeof v==='string'){s=checked(v,512,true);used+=len(s);attr='office:value-type="string"'}else{s=number(v);attr='office:value-type="float" office:value="'+s+'"';numeric++}need(used<=8000);return '<table:table-cell '+attr+'><text:p>'+od(s)+'</text:p></table:table-cell>'};
 const data=[heads,...r].map(row=>'<table:table-row>'+row.map(cell).join('')+'</table:table-row>').join(''),table='<table:table table:name="Data"><table:table-column table:number-columns-repeated="'+heads.length+'"/>'+data+'</table:table>',mime='application/vnd.oasis.opendocument.spreadsheet';
 const m=XML+'<manifest:manifest xmlns:manifest="'+NS+'manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="'+mime+'"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>',c=XML+'<office:document-content xmlns:office="'+NS+'office:1.0" xmlns:text="'+NS+'text:1.0" xmlns:table="'+NS+'table:1.0" office:version="1.2"><office:body><office:spreadsheet>'+table+'</office:spreadsheet></office:body></office:document-content>';
 return art('data.ods',mime,[['mimetype',mime],['META-INF/manifest.xml',m],['content.xml',c]],{rows:r.length,columns:h.length,numeric})
}


export async function ods(a){
 const need=x=>{if(!x)throw new Error('Invalid bounded spreadsheet input')};
 need(a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).sort().join(',')==='headers,rows');
 return astralDocumentWithHash(astralOdsCompute(a,need))
}
