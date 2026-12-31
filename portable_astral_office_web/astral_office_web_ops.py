"""Two narrow document writers from first-party Astral T216 lab_files.py.
Fixed internal filenames and literal XML text only. Deterministic ZIP_STORE output
replaces upstream compression to allow byte-identical Python/JavaScript output.
"""
import base64,hashlib,html,re,struct,zlib
XML='<?xml version="1.0" encoding="UTF-8"?>'
WORD='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
OO='application/vnd.openxmlformats-officedocument.'
OD='application/vnd.oasis.opendocument.'
NS='urn:oasis:names:tc:opendocument:xmlns:'
def require(ok):
    if not ok: raise ValueError('Invalid bounded office input')
def checked(s,n,empty=False,single=False):
    require(type(s) is str and len(s)<=n and (empty or s.strip(' \t\r\n')) and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff\ufffe\uffff]',s) and (not single or not re.search(r'[\r\n\t]',s)))
    return s.replace('\r\n','\n').replace('\r','\n')
def esc(s):return html.escape(s)
def _zip(parts):
    """Private fixed-member writer, no file paths or archive data from caller."""
    local=bytearray();central=bytearray()
    require(len(parts)==3)
    for name,content in parts:
        require(name in ('_rels/.rels','word/document.xml','[Content_Types].xml','mimetype','META-INF/manifest.xml','content.xml'))
        n=name.encode('ascii');raw=content.encode('utf-8');crc=zlib.crc32(raw)&0xffffffff;off=len(local);size=len(raw)
        local.extend(struct.pack('<IHHHHHIIIHH',0x04034b50,20,0,0,0,0x2821,crc,size,size,len(n),0)+n+raw)
        central.extend(struct.pack('<IHHHHHHIIIHHHHHII',0x02014b50,20,20,0,0,0,0x2821,crc,size,size,len(n),0,0,0,0,0,off)+n)
    end=struct.pack('<IHHHHIIH',0x06054b50,0,0,len(parts),len(parts),len(central),len(local),0)
    raw=bytes(local+central+end);require(0<len(raw)<=85000);return raw
def artifact(name,mime,parts,**meta):
    raw=_zip(parts)
    return {**meta,'file':{'name':name,'mime':mime,'base64':base64.b64encode(raw).decode('ascii')},'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def docx(a):
    require(type(a) is dict and set(a)=={'title','paragraphs','author'})
    t=checked(a['title'],120,single=True);author=checked(a['author'],120,empty=True,single=True);p=a['paragraphs']
    require(type(p) is list and 1<=len(p)<=64)
    p=[checked(s,1200) for s in p];require(sum(map(len,p))<=8000 and sum(s.count('\n')+s.count('\t') for s in p)<=128)
    def para(s,size,color,bold=False):
        value=esc(s).replace('\n','</w:t><w:br/><w:t xml:space="preserve">').replace('\t','</w:t><w:tab/><w:t xml:space="preserve">')
        return ('<w:p><w:pPr><w:spacing w:after="180" w:line="310"/></w:pPr><w:r><w:rPr>'+('<w:b/>' if bold else '')+f'<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr><w:t xml:space="preserve">{value}</w:t></w:r></w:p>')
    body=para(t,48,'123C55',True)+(para(author,22,'106E66') if author else '')+''.join(para(s,23,'222F3C') for s in p)
    content=XML+f'<w:document xmlns:w="{WORD}"><w:body>{body}</w:body></w:document>'
    mime=OO+'wordprocessingml.document'
    rel=XML+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    types=XML+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="'+mime+'.main+xml"/></Types>'
    return artifact('report.docx',mime,[('_rels/.rels',rel),('word/document.xml',content),('[Content_Types].xml',types)],title=t,paragraphs=len(p))
def odt(a):
    require(type(a) is dict and set(a)=={'sections'} and type(a['sections']) is dict)
    e=a['sections'];require(1<=len(e)<=32)
    parts=[];size=0;count=0
    def od(s):
        value=esc(s)
        value=re.sub(r' {2,}|^ | $',lambda m:f'<text:s text:c="{len(m[0])}"/>',value)
        return value.replace('\t','<text:tab/>')
    for k,v in e.items():
        h=checked(k,120,single=True);require(not re.fullmatch(r'[0-9]+',h))
        body=checked(v,2000);size+=len(h)+len(body);require(size<=8000)
        parts.append('<text:h text:outline-level="1">'+od(h)+'</text:h>')
        for line in body.split('\n'):
            count+=1;require(count<=128);parts.append('<text:p>'+od(line)+'</text:p>')
    mime=OD+'text'
    manifest=XML+f'<manifest:manifest xmlns:manifest="{NS}manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="{mime}"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>'
    content=XML+f'<office:document-content xmlns:office="{NS}office:1.0" office:version="1.2" xmlns:text="{NS}text:1.0"><office:body><office:text>'+''.join(parts)+'</office:text></office:body></office:document-content>'
    return artifact('manuscript.odt',mime,[('mimetype',mime),('META-INF/manifest.xml',manifest),('content.xml',content)],sections=len(e),paragraphs=count)
OPERATIONS={'doc.docx_create':docx,'doc.odt_create':odt}
