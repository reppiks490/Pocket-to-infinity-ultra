"""AQ10-V2: ordinary materials scenario grid, macro-free XLSX/JSON."""
import argparse
import io
import itertools
import json
import sys
import xml.etree.ElementTree as ET
import zipfile

MAIN="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG="http://schemas.openxmlformats.org/package/2006/relationships"
CT="http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("",MAIN)
ET.register_namespace("r",REL)
MAX_BYTES=65536
MAX_GRID=500

def require(ok):
    if not ok:raise ValueError("invalid_request")

def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj);obj[k]=v
    return obj

def constant(_):
    raise ValueError("invalid_request")

def axis(values,lo,hi):
    require(isinstance(values,list) and 1<=len(values)<=30 and
            all(type(v) is int and lo<=v<=hi for v in values))
    require(len(set(values))==len(values))
    return values

def model(req):
    require(isinstance(req,dict) and set(req)=={"title","quantities","unit_cost_cents","batches","fixed_cost_cents"})
    title=req["title"]
    require(isinstance(title,str) and 1<=len(title)<=100 and title==title.strip() and
            all(c.isprintable() and not (0xD800<=ord(c)<=0xDFFF) and ord(c) not in (0xFFFE,0xFFFF) for c in title))
    q=axis(req["quantities"],1,100000)
    u=axis(req["unit_cost_cents"],0,10000000)
    b=axis(req["batches"],1,1000)
    f=req["fixed_cost_cents"]
    require(type(f) is int and 0<=f<=100000000)
    require(len(q)*len(u)*len(b)<=MAX_GRID)
    rows=[]
    for i,(qty,cost,batches) in enumerate(itertools.product(q,u,b),1):
        units=qty*batches
        variable=units*cost
        total=variable+f
        require(total<=999999999999999)
        rows.append({"scenario":i,"quantity_per_batch":qty,"unit_cost_cents":cost,"batches":batches,
                     "fixed_cost_cents":f,"total_units":units,"variable_cost_cents":variable,"total_cost_cents":total})
    return {"assumptions":req,"rows":rows,"scenario_count":len(rows),"cost_unit":"integer cents"}

def tag(ns,n):return "{"+ns+"}"+n
def xml(e):return ET.tostring(e,encoding="utf-8",xml_declaration=True)
def sheet(rows):
    root=ET.Element(tag(MAIN,"worksheet"))
    data=ET.SubElement(root,tag(MAIN,"sheetData"))
    for i,row in enumerate(rows,1):
        rr=ET.SubElement(data,tag(MAIN,"row"),{"r":str(i)})
        for j,value in enumerate(row):
            require(j<26)
            c=ET.SubElement(rr,tag(MAIN,"c"),{"r":chr(65+j)+str(i)})
            if type(value) is int:
                c.set("t","n")
                ET.SubElement(c,tag(MAIN,"v")).text=str(value)
            else:
                c.set("t","inlineStr");s=ET.SubElement(c,tag(MAIN,"is"))
                ET.SubElement(s,tag(MAIN,"t")).text=value
    return xml(root)

def rels(items):
    r=ET.Element(tag(PKG,"Relationships"))
    for i,typ,target in items:
        ET.SubElement(r,tag(PKG,"Relationship"),{"Id":i,"Type":REL+"/"+typ,"Target":target})
    return xml(r)

def workbook(result):
    a=result["assumptions"]
    assumption_rows=[["Parameter","Value"],["Title",a["title"]],["Cost units","integer cents"],
                     ["Fixed cost cents",a["fixed_cost_cents"]]]
    for name in ("quantities","unit_cost_cents","batches"):
        assumption_rows.append([name]+a[name][:24])
        if len(a[name])>24:assumption_rows.append([name+" continued"]+a[name][24:])
    hdr=list(result["rows"][0])
    grid=[hdr]+[[r[k] for k in hdr] for r in result["rows"]]
    wb=ET.Element(tag(MAIN,"workbook"));sheets=ET.SubElement(wb,tag(MAIN,"sheets"))
    for i,name in enumerate(("Assumptions","Scenarios"),1):
        ET.SubElement(sheets,tag(MAIN,"sheet"),{"name":name,"sheetId":str(i),tag(REL,"id"):f"rId{i}"})
    types=ET.Element(tag(CT,"Types"))
    for ext,kind in (("rels","application/vnd.openxmlformats-package.relationships+xml"),("xml","application/xml")):
        ET.SubElement(types,tag(CT,"Default"),{"Extension":ext,"ContentType":kind})
    for part,kind in (("/xl/workbook.xml","spreadsheetml.sheet.main+xml"),
                      ("/xl/worksheets/sheet1.xml","spreadsheetml.worksheet+xml"),
                      ("/xl/worksheets/sheet2.xml","spreadsheetml.worksheet+xml")):
        ET.SubElement(types,tag(CT,"Override"),{"PartName":part,"ContentType":"application/vnd.openxmlformats-officedocument."+kind})
    parts={"[Content_Types].xml":xml(types),"_rels/.rels":rels([("rId1","officeDocument","xl/workbook.xml")]),
           "xl/workbook.xml":xml(wb),"xl/_rels/workbook.xml.rels":rels([("rId1","worksheet","worksheets/sheet1.xml"),("rId2","worksheet","worksheets/sheet2.xml")]),
           "xl/worksheets/sheet1.xml":sheet(assumption_rows),"xl/worksheets/sheet2.xml":sheet(grid)}
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,data in parts.items():
            i=zipfile.ZipInfo(name,(2026,12,31,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(i,data)
    return out.getvalue()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json",action="store_true",help="emit model JSON instead of XLSX bytes")
    args=parser.parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant)
        result=model(req)
        if args.json:print(json.dumps(result,ensure_ascii=True,allow_nan=False))
        else:sys.stdout.buffer.write(workbook(result))
        return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}',file=sys.stderr)
        return 2
if __name__=="__main__":sys.exit(main())
