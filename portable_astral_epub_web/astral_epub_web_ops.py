"""Narrow literal EPUB3 writer derived from T216 lab_files.py.
Fixed file names, no external resources; no user supplied archives.
"""
import base64,hashlib,html,json,re,struct,zlib
XML='<?xml version="1.0" encoding="UTF-8"?>'
MIME='application/epub+zip'
def require(ok):
    if not ok: raise ValueError('Invalid bounded book input')
def checked(s,n,empty=False,single=False):
    require(type(s) is str and len(s)<=n and (empty or s.strip(' \t\r\n')) and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff\ufffe\uffff]',s) and (not single or not re.search(r'[\r\n\t]',s)))
    return s.replace('\r\n','\n').replace('\r','\n')
def _zip(parts):
    local=bytearray();central=bytearray()
    require(5<=len(parts)<=28)
    expected=['mimetype','META-INF/container.xml']+[f'c{i}.xhtml' for i in range(1,len(parts)-3)]+['nav.xhtml','book.opf']
    require([n for n,_ in parts]==expected)
    for name,content in parts:
        n=name.encode('ascii');raw=content.encode('utf-8');crc=zlib.crc32(raw)&0xffffffff;off=len(local);size=len(raw)
        local.extend(struct.pack('<IHHHHHIIIHH',0x04034b50,20,0,0,0,0x2821,crc,size,size,len(n),0)+n+raw)
        central.extend(struct.pack('<IHHHHHHIIIHHHHHII',0x02014b50,20,20,0,0,0,0x2821,crc,size,size,len(n),0,0,0,0,0,off)+n)
    raw=bytes(local+central+struct.pack('<IHHHHIIH',0x06054b50,0,0,len(parts),len(parts),len(central),len(local),0))
    require(0<len(raw)<=85000)
    return raw
def book(a):
    require(type(a) is dict and set(a)=={'title','chapters','author'})
    t=checked(a['title'],120,single=True);author=checked(a['author'],120,empty=True,single=True)
    c=a['chapters'];require(type(c) is list and 1<=len(c)<=24 and all(type(row) is list and len(row)==2 for row in c))
    c=[[checked(row[0],120,single=True),checked(row[1],2000)] for row in c]
    require(sum(len(h)+len(b) for h,b in c)<=8000 and sum(b.count('\n')+1 for _,b in c)<=128)
    uid=hashlib.sha256(json.dumps([t,author,c],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    esc=html.escape
    def xhtml(name,body):return XML+'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en"><head><title>'+esc(name)+'</title></head><body>'+body+'</body></html>'
    parts=[('mimetype',MIME),('META-INF/container.xml',XML+'<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')]
    nav=[];manifest=[];spine=[]
    for i,(h,b) in enumerate(c,1):
        path=f'c{i}.xhtml'
        parts.append((path,xhtml(h,'<h1>'+esc(h)+'</h1>'+''.join('<p>'+esc(s)+'</p>' for s in b.split('\n')))))
        nav.append(f'<li><a href="{path}">{esc(h)}</a></li>')
        manifest.append(f'<item id="c{i}" href="{path}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="c{i}"/>')
    parts.append(('nav.xhtml',xhtml(t,'<nav epub:type="toc"><h1>'+esc(t)+'</h1><ol>'+''.join(nav)+'</ol></nav>')))
    creator='<dc:creator>'+esc(author)+'</dc:creator>' if author else ''
    opf=XML+'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">'+uid+'</dc:identifier><dc:title>'+esc(t)+'</dc:title>'+creator+'<dc:language>en</dc:language><meta property="dcterms:modified">2000-01-01T00:00:00Z</meta></metadata><manifest><item id="toc" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>'+''.join(manifest)+'</manifest><spine>'+''.join(spine)+'</spine></package>'
    parts.append(('book.opf',opf))
    raw=_zip(parts)
    return {'chapters':len(c),'first':c[0][0],'file':{'name':'book.epub','mime':MIME,'base64':base64.b64encode(raw).decode('ascii')},'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
OPERATIONS={'doc.epub_create':book}
