"""Literal ODS interchange port of T216 lab_files.py. No formulas or external resources."""
import base64,hashlib,html,re,struct,zlib,math
XML='<?xml version="1.0" encoding="UTF-8"?>'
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
    require([n for n,_ in parts]==['mimetype','META-INF/manifest.xml','content.xml'])
    for name,content in parts:
        require(name in ('mimetype','META-INF/manifest.xml','content.xml'))
        n=name.encode('ascii');raw=content.encode('utf-8');crc=zlib.crc32(raw)&0xffffffff;off=len(local);size=len(raw)
        local.extend(struct.pack('<IHHHHHIIIHH',0x04034b50,20,0,0,0,0x2821,crc,size,size,len(n),0)+n+raw)
        central.extend(struct.pack('<IHHHHHHIIIHHHHHII',0x02014b50,20,20,0,0,0,0x2821,crc,size,size,len(n),0,0,0,0,0,off)+n)
    end=struct.pack('<IHHHHIIH',0x06054b50,0,0,len(parts),len(parts),len(central),len(local),0)
    raw=bytes(local+central+end);require(0<len(raw)<=85000);return raw
def artifact(name,mime,parts,**meta):
    raw=_zip(parts)
    return {**meta,'file':{'name':name,'mime':mime,'base64':base64.b64encode(raw).decode('ascii')},'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def number(v):
    require(type(v) in (int,float) and abs(v)<=10**9 and math.isfinite(v))
    s=f'{v:.6f}';require(float(s)==v)
    s=s.rstrip('0').rstrip('.')
    return '0' if s in ('-0','') else s
def ods(a):
    require(type(a) is dict and set(a)=={'headers','rows'})
    h=a['headers'];r=a['rows']
    require(type(h) is list and 1<=len(h)<=24 and type(r) is list and 1<=len(r)<=128 and len(h)*(len(r)+1)<=1024)
    h=[checked(x,80,single=True) for x in h];require(len(set(h))==len(h))
    require(all(type(row) is list and len(row)==len(h) for row in r))
    used=sum(map(len,h));numeric=0
    def od(s):
        s=esc(s);s=re.sub(r' {2,}|^ | $',lambda m:f'<text:s text:c="{len(m[0])}"/>',s)
        return s.replace('\t','<text:tab/>').replace('\n','<text:line-break/>')
    def cell(v):
        nonlocal used,numeric
        if v is None:return '<table:table-cell/>'
        if type(v) is bool:
            s='true' if v else 'false';attr=f'office:value-type="boolean" office:boolean-value="{s}"'
        elif type(v) is str:
            s=checked(v,512,empty=True);used+=len(s);attr='office:value-type="string"'
        else:
            s=number(v);attr=f'office:value-type="float" office:value="{s}"';numeric+=1
        require(used<=8000)
        return f'<table:table-cell {attr}><text:p>{od(s)}</text:p></table:table-cell>'
    data=''.join('<table:table-row>'+''.join(cell(v) for v in row)+'</table:table-row>' for row in [h,*r])
    table=f'<table:table table:name="Data"><table:table-column table:number-columns-repeated="{len(h)}"/>{data}</table:table>'
    mime='application/vnd.oasis.opendocument.spreadsheet'
    m=XML+f'<manifest:manifest xmlns:manifest="{NS}manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="{mime}"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>'
    c=XML+f'<office:document-content xmlns:office="{NS}office:1.0" xmlns:text="{NS}text:1.0" xmlns:table="{NS}table:1.0" office:version="1.2"><office:body><office:spreadsheet>{table}</office:spreadsheet></office:body></office:document-content>'
    return artifact('data.ods',mime,[('mimetype',mime),('META-INF/manifest.xml',m),('content.xml',c)],rows=len(r),columns=len(h),numeric=numeric)
OPERATIONS={'doc.ods_create':ods}
