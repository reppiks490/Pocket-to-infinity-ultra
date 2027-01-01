"""Allocation-specific bounded literal XLSX; derived from reviewed original literal_typed_xlsx.py."""
import base64
import hashlib
import io
import re
import zipfile
from xml.sax.saxutils import escape

S="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P="http://schemas.openxmlformats.org/package/2006/relationships"
C="http://schemas.openxmlformats.org/package/2006/content-types"
def xml_text(s):
    if type(s) is not str or len(s.encode("utf-16-le",errors="surrogatepass"))//2>4096 or any(not (ord(c) in (9,10,13) or 32<=ord(c)<=0xd7ff or 0xe000<=ord(c)<=0xfffd or 0x10000<=ord(c)<=0x10ffff) for c in s):
        raise ValueError("unsupported or oversized text")
    # Excel uses its own escape syntax; preserve literal strings unambiguously.
    if re.search(r"_x[0-9a-fA-F]{4}_",s):raise ValueError("ambiguous Excel escape sequence")
    return escape(s).replace("\r","&#13;")
def col(index):
    a=""
    while index:
        index,r=divmod(index-1,26); a=chr(65+r)+a
    return a
def inline(ref,s):
    return '<c r="'+ref+'" t="inlineStr"><is><t xml:space="preserve">'+xml_text(s)+'</t></is></c>'
def sheet(rows):
    return '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="'+S+'"><sheetData>'+''.join('<row r="'+str(i)+'">'+''.join(row)+'</row>' for i,row in enumerate(rows,1))+'</sheetData></worksheet>'
def build(args):
    if type(args) is not dict or set(args)!={"rows"}:raise ValueError("expected rows only")
    rows=args["rows"]
    if type(rows) is not list or not 1<=len(rows)<=128 or type(rows[0]) is not list or not 1<=len(rows[0])<=32:raise ValueError("grid bounds")
    width=len(rows[0]);values=[];types=[];literal_units=0
    for i,row in enumerate(rows,1):
        if type(row) is not list or len(row)!=width:raise ValueError("nonrectangular grid")
        v=[];t=[]
        for j,item in enumerate(row,1):
            ref=col(j)+str(i)
            if type(item) is not dict or set(item)!={"type","value"}:raise ValueError("typed cell required")
            kind,x=item["type"],item["value"]
            if type(x) is str:
                literal_units+=len(x.encode("utf-16-le",errors="surrogatepass"))//2
                if literal_units>250000:raise ValueError("literal grid text budget")
            if kind=="null" and x is None: pass
            elif kind=="boolean" and type(x) is bool:v.append('<c r="'+ref+'" t="b"><v>'+str(int(x))+'</v></c>')
            elif kind=="integer" and type(x) is int and abs(x)<=999999999999999:v.append('<c r="'+ref+'" t="n"><v>'+str(x)+'</v></c>')
            elif kind=="decimal" and type(x) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,30})(?:\.[0-9]{1,30})?",x):v.append(inline(ref,x))
            elif kind=="text" and type(x) is str:v.append(inline(ref,x))
            else:raise ValueError("unsupported type/value")
            t.append(inline(ref,kind))
        values.append(v);types.append(t)
    files={
      "[Content_Types].xml":'<Types xmlns="'+C+'"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
      "_rels/.rels":'<Relationships xmlns="'+P+'"><Relationship Id="rId1" Type="'+R+'/officeDocument" Target="xl/workbook.xml"/></Relationships>',
      "xl/workbook.xml":'<workbook xmlns="'+S+'" xmlns:r="'+R+'"><sheets><sheet name="Values" sheetId="1" r:id="rId1"/><sheet name="Types" sheetId="2" r:id="rId2"/></sheets></workbook>',
      "xl/_rels/workbook.xml.rels":'<Relationships xmlns="'+P+'"><Relationship Id="rId1" Type="'+R+'/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="'+R+'/worksheet" Target="worksheets/sheet2.xml"/></Relationships>',
      "xl/worksheets/sheet1.xml":sheet(values),"xl/worksheets/sheet2.xml":sheet(types)}
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,content in files.items():
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,content.encode("utf-8"))
    payload=buf.getvalue()
    return {"row_count":len(rows),"column_count":width,"mime":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","sha256":hashlib.sha256(payload).hexdigest(),"xlsx_base64":base64.b64encode(payload).decode("ascii"),"decimal_policy":"literal text, exact lexical value; type grid identifies decimals"}
