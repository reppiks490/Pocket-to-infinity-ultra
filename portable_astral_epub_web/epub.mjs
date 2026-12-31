async function astralDocumentWithHash(value){
 const raw=Uint8Array.from(atob(value.file.base64),c=>c.charCodeAt(0));
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
 return {...value,sha256:Array.from(digest,c=>c.toString(16).padStart(2,'0')).join('')};
}

function astralEpubPlan(a,need){
 const len=s=>Array.from(s).length;
 const checked=(s,n,empty=false,single=false)=>{need(typeof s==='string'&&len(s)<=n&&(empty||s.replace(/^[ \t\r\n]+|[ \t\r\n]+$/g,''))&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufffe\uffff]/u.test(s)&&Array.from(s).every(c=>{let n=c.codePointAt(0);return n<0xd800||n>0xdfff})&&(!single||!/[\r\n\t]/.test(s)));return s.replace(/\r\n?/g,'\n')};
 const title=checked(a.title,120,false,true),author=checked(a.author,120,true,true);need(Array.isArray(a.chapters)&&a.chapters.length>=1&&a.chapters.length<=24);
 const chapters=a.chapters.map(row=>{need(Array.isArray(row)&&row.length===2);return [checked(row[0],120,false,true),checked(row[1],2000)]});need(chapters.reduce((n,[h,b])=>n+len(h)+len(b),0)<=8000&&chapters.reduce((n,[h,b])=>n+b.split('\n').length,0)<=128);
 return {title,author,chapters}
}
async function astralEpubArtifact(plan){
 const need=x=>{if(!x)throw new Error('Invalid bounded book input')};
 const XML='<?xml version="1.0" encoding="UTF-8"?>',MIME='application/epub+zip';
 const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'}[c]));
 const enc=new TextEncoder();
 const crc32=bytes=>{let crc=-1;for(let x of bytes){crc^=x;for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}return (crc^-1)>>>0};
 const pack=(...args)=>{const size=args.reduce((s,[w])=>s+w,0),b=new Uint8Array(size),v=new DataView(b.buffer);let o=0;for(let [w,x] of args){if(w===2)v.setUint16(o,x,true);else v.setUint32(o,x,true);o+=w}return b};
 const concat=arr=>{let n=arr.reduce((s,v)=>s+v.length,0),out=new Uint8Array(n),i=0;for(let v of arr){out.set(v,i);i+=v.length}return out};
 const zip=parts=>{need(parts.length>=5&&parts.length<=28);const expected=['mimetype','META-INF/container.xml',...Array.from({length:parts.length-4},(_,i)=>'c'+(i+1)+'.xhtml'),'nav.xhtml','book.opf'];need(parts.every(([name],i)=>name===expected[i]));const local=[],central=[];let offset=0;for(let [name,content] of parts){const n=enc.encode(name),raw=enc.encode(content),crc=crc32(raw),size=raw.length;
 const lh=pack([4,0x04034b50],[2,20],[2,0],[2,0],[2,0],[2,0x2821],[4,crc],[4,size],[4,size],[2,n.length],[2,0]);
 const ch=pack([4,0x02014b50],[2,20],[2,20],[2,0],[2,0],[2,0],[2,0x2821],[4,crc],[4,size],[4,size],[2,n.length],[2,0],[2,0],[2,0],[2,0],[4,0],[4,offset]);
 local.push(lh,n,raw);central.push(ch,n);offset+=lh.length+n.length+raw.length}
 const c=concat(central),end=pack([4,0x06054b50],[2,0],[2,0],[2,parts.length],[2,parts.length],[4,c.length],[4,offset],[2,0]),out=concat([...local,c,end]);need(out.length>0&&out.length<=85000);return out};
 const art=(name,mime,parts,meta)=>{let raw=zip(parts),buf='';for(let i=0;i<raw.length;i+=8192)buf+=String.fromCharCode(...raw.subarray(i,i+8192));return {...meta,file:{name,mime,base64:btoa(buf)},bytes:raw.length}};

 const {title:t,author,chapters:c}=plan;
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(JSON.stringify([t,author,c])))),uid=Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('');
 const xhtml=(name,body)=>XML+'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en"><head><title>'+esc(name)+'</title></head><body>'+body+'</body></html>';
 const parts=[['mimetype',MIME],['META-INF/container.xml',XML+'<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>']],nav=[],manifest=[],spine=[];
 c.forEach(([h,b],i)=>{const n=i+1,path='c'+n+'.xhtml';parts.push([path,xhtml(h,'<h1>'+esc(h)+'</h1>'+b.split('\n').map(l=>'<p>'+esc(l)+'</p>').join(''))]);nav.push('<li><a href="'+path+'">'+esc(h)+'</a></li>');manifest.push('<item id="c'+n+'" href="'+path+'" media-type="application/xhtml+xml"/>');spine.push('<itemref idref="c'+n+'"/>')});
 parts.push(['nav.xhtml',xhtml(t,'<nav epub:type="toc"><h1>'+esc(t)+'</h1><ol>'+nav.join('')+'</ol></nav>')]);
 const creator=author?'<dc:creator>'+esc(author)+'</dc:creator>':'';
 parts.push(['book.opf',XML+'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">'+uid+'</dc:identifier><dc:title>'+esc(t)+'</dc:title>'+creator+'<dc:language>en</dc:language><meta property="dcterms:modified">2000-01-01T00:00:00Z</meta></metadata><manifest><item id="toc" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>'+manifest.join('')+'</manifest><spine>'+spine.join('')+'</spine></package>']);
 return astralDocumentWithHash(art('book.epub',MIME,parts,{chapters:c.length,first:c[0][0]}));
}


export async function book(a){
 const need=x=>{if(!x)throw new Error('Invalid bounded book input')};
 need(a&&typeof a==='object'&&!Array.isArray(a)&&Object.keys(a).sort().join(',')==='author,chapters,title');
 return astralEpubArtifact(astralEpubPlan(a,need))
}
