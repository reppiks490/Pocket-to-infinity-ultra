"""AQ10-V2 fixed-formula macro-free materials scenario workbook."""
import io,itertools,json,sys,xml.etree.ElementTree as ET,zipfile

MAIN="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG="http://schemas.openxmlformats.org/package/2006/relationships"
CT="http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("",MAIN);ET.register_namespace("r",REL)
MAX_BYTES=65536

def require(ok):
    if not ok:raise ValueError("invalid_request")
def tag(ns,n):return "{"+ns+"}"+n
def xml(e):return ET.tostring(e,encoding="utf-8",xml_declaration=True)
def axis(v,lo,hi):
    require(isinstance(v,list) and 1<=len(v)<=30 and all(type(x) is int and lo<=x<=hi for x in v) and len(set(v))==len(v))
    return v
def validate(q):
    require(isinstance(q,dict) and set(q)=={"title","quantities","unit_cost_cents","batches","fixed_cost_cents"})
    t=q["title"]
    require(isinstance(t,str) and 1<=len(t)<=100 and t==t.strip() and all(c.isprintable() and not (0xD800<=ord(c)<=0xDFFF) and ord(c) not in (0xFFFE,0xFFFF) for c in t))
    a=axis(q["quantities"],1,100000);b=axis(q["unit_cost_cents"],0,10000000);c=axis(q["batches"],1,1000)
    f=q["fixed_cost_cents"];require(type(f) is int and 0<=f<=100000000 and len(a)*len(b)*len(c)<=500)
    return t,a,b,c,f

def formula(text,value):
    # Internal-only construction; no formula strings from the caller.
    return (text,value)

def sheet(rows,validations=()):
    root=ET.Element(tag(MAIN,"worksheet"));data=ET.SubElement(root,tag(MAIN,"sheetData"))
    for i,row in enumerate(rows,1):
        rr=ET.SubElement(data,tag(MAIN,"row"),{"r":str(i)})
        for j,v in enumerate(row):
            if v is None:continue
            c=ET.SubElement(rr,tag(MAIN,"c"),{"r":chr(65+j)+str(i)})
            if isinstance(v,tuple):
                c.set("t","n");ET.SubElement(c,tag(MAIN,"f")).text=v[0];ET.SubElement(c,tag(MAIN,"v")).text=str(v[1])
            elif type(v) is int:
                c.set("t","n");ET.SubElement(c,tag(MAIN,"v")).text=str(v)
            else:
                c.set("t","inlineStr");s=ET.SubElement(c,tag(MAIN,"is"));ET.SubElement(s,tag(MAIN,"t")).text=v
    if validations:
        ds=ET.SubElement(root,tag(MAIN,"dataValidations"),{"count":str(len(validations))})
        for ref,lo,hi in validations:
            d=ET.SubElement(ds,tag(MAIN,"dataValidation"),{"type":"whole","operator":"between","allowBlank":"0","showErrorMessage":"1","errorStyle":"stop","sqref":ref})
            ET.SubElement(d,tag(MAIN,"formula1")).text=str(lo);ET.SubElement(d,tag(MAIN,"formula2")).text=str(hi)
    return xml(root)
def rels(items):
    r=ET.Element(tag(PKG,"Relationships"))
    for i,typ,target in items:ET.SubElement(r,tag(PKG,"Relationship"),{"Id":i,"Type":REL+"/"+typ,"Target":target})
    return xml(r)

def workbook(req):
    title,qs,cs,bs,fixed=validate(req)
    assumptions=[["Quantity per batch","Unit cost cents","Batches","Fixed cost cents","Title"]]
    for i in range(max(len(qs),len(cs),len(bs))):
        assumptions.append([qs[i] if i<len(qs) else None,cs[i] if i<len(cs) else None,
                            bs[i] if i<len(bs) else None,fixed if i==0 else None,title if i==0 else None])
    headers=["scenario","quantity_per_batch","unit_cost_cents","batches","fixed_cost_cents","total_units","variable_cost_cents","total_cost_cents"]
    grid=[headers]
    for idx,(i,j,k) in enumerate(itertools.product(range(len(qs)),range(len(cs)),range(len(bs))),1):
        n=idx+1;q,c,b=qs[i],cs[j],bs[k];units=q*b;variable=units*c;total=variable+fixed
        require(total<=999999999999999)
        grid.append([idx,formula(f"Assumptions!$A${i+2}",q),formula(f"Assumptions!$B${j+2}",c),
                     formula(f"Assumptions!$C${k+2}",b),formula("Assumptions!$D$2",fixed),
                     formula(f"B{n}*D{n}",units),formula(f"F{n}*C{n}",variable),formula(f"G{n}+E{n}",total)])
    wb=ET.Element(tag(MAIN,"workbook"));ss=ET.SubElement(wb,tag(MAIN,"sheets"))
    for i,n in enumerate(("Assumptions","Scenarios"),1):ET.SubElement(ss,tag(MAIN,"sheet"),{"name":n,"sheetId":str(i),tag(REL,"id"):f"rId{i}"})
    ET.SubElement(wb,tag(MAIN,"calcPr"),{"calcMode":"auto","fullCalcOnLoad":"1","forceFullCalc":"1"})
    ct=ET.Element(tag(CT,"Types"))
    for ext,k in (("rels","application/vnd.openxmlformats-package.relationships+xml"),("xml","application/xml")):
        ET.SubElement(ct,tag(CT,"Default"),{"Extension":ext,"ContentType":k})
    for part,k in (("/xl/workbook.xml","spreadsheetml.sheet.main+xml"),("/xl/worksheets/sheet1.xml","spreadsheetml.worksheet+xml"),("/xl/worksheets/sheet2.xml","spreadsheetml.worksheet+xml")):
        ET.SubElement(ct,tag(CT,"Override"),{"PartName":part,"ContentType":"application/vnd.openxmlformats-officedocument."+k})
    validation=[(f"A2:A{len(qs)+1}",1,100000),(f"B2:B{len(cs)+1}",0,10000000),(f"C2:C{len(bs)+1}",1,1000),("D2",0,100000000)]
    parts={"[Content_Types].xml":xml(ct),"_rels/.rels":rels([("rId1","officeDocument","xl/workbook.xml")]),
           "xl/workbook.xml":xml(wb),"xl/_rels/workbook.xml.rels":rels([("rId1","worksheet","worksheets/sheet1.xml"),("rId2","worksheet","worksheets/sheet2.xml")]),
           "xl/worksheets/sheet1.xml":sheet(assumptions,validation),"xl/worksheets/sheet2.xml":sheet(grid)}
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for n,b in parts.items():
            i=zipfile.ZipInfo(n,(2026,12,31,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    return out.getvalue()
def unique(pairs):
    obj={}
    for k,v in pairs:require(k not in obj);obj[k]=v
    return obj
def constant(_):raise ValueError("invalid_request")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant)
        sys.stdout.buffer.write(workbook(req));return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}',file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
