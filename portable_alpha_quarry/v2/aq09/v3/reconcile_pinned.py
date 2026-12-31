"""Strict reconciliation for AQ10 generated formula workbooks only; no formula execution."""
import base64,binascii,hashlib,io,itertools,json,sys,xml.etree.ElementTree as ET,zipfile
M="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P="http://schemas.openxmlformats.org/package/2006/relationships"
T="http://schemas.openxmlformats.org/package/2006/content-types"
MAX_INPUT=3*1024*1024
MAX_ZIP=2*1024*1024
MAX_PART=1024*1024
class Refusal(ValueError):pass
def need(ok,why="invalid_request"):
    if not ok:raise Refusal(why)
def validate(q):
    need(isinstance(q,dict) and set(q)=={"title","quantities","unit_cost_cents","batches","fixed_cost_cents"},"assumption_schema")
    title=q["title"]
    need(isinstance(title,str) and 1<=len(title)<=100 and title==title.strip() and all(c.isprintable() and not 0xD800<=ord(c)<=0xDFFF and ord(c) not in (0xFFFE,0xFFFF) for c in title),"title_invalid")
    for k,lo,hi in (("quantities",1,100000),("unit_cost_cents",0,10000000),("batches",1,1000)):
        a=q[k];need(isinstance(a,list) and 1<=len(a)<=30 and all(type(v) is int and lo<=v<=hi for v in a) and len(set(a))==len(a),"axis_invalid")
    f=q["fixed_cost_cents"];need(type(f) is int and 0<=f<=100000000,"fixed_cost_invalid")
    need(len(q["quantities"])*len(q["unit_cost_cents"])*len(q["batches"])<=500,"scenario_limit")
    return q
def E(ns,name,attrs=None,text=None,children=()):
    # Independent expected structural tuple, not an XML generator or formula evaluator.
    return (f"{{{ns}}}{name}",tuple(sorted((attrs or {}).items())),text,tuple(children))
def cell(ref,value,formula=None):
    if formula is not None:return E(M,"c",{"r":ref,"t":"n"},children=(E(M,"f",text=formula),E(M,"v",text=str(value))))
    if type(value) is int:return E(M,"c",{"r":ref,"t":"n"},children=(E(M,"v",text=str(value)),))
    return E(M,"c",{"r":ref,"t":"inlineStr"},children=(E(M,"is",children=(E(M,"t",text=value),)),))
def row(n,values,formulas=None):
    formulas=formulas or {}
    return E(M,"row",{"r":str(n)},children=tuple(cell(chr(65+i)+str(n),v,formulas.get(i)) for i,v in enumerate(values) if v is not None))
def relation(i,typ,target):
    return E(P,"Relationship",{"Id":i,"Type":R+"/"+typ,"Target":target})
def expected(q):
    title=q["title"];qs=q["quantities"];cs=q["unit_cost_cents"];bs=q["batches"];f=q["fixed_cost_cents"]
    a=[row(1,["Quantity per batch","Unit cost cents","Batches","Fixed cost cents","Title"])]
    for i in range(max(len(qs),len(cs),len(bs))):
        a.append(row(i+2,[qs[i] if i<len(qs) else None,cs[i] if i<len(cs) else None,bs[i] if i<len(bs) else None,f if i==0 else None,title if i==0 else None]))
    validation=[]
    for ref,lo,hi in ((f"A2:A{len(qs)+1}",1,100000),(f"B2:B{len(cs)+1}",0,10000000),(f"C2:C{len(bs)+1}",1,1000),("D2",0,100000000)):
        validation.append(E(M,"dataValidation",{"type":"whole","operator":"between","allowBlank":"0","showErrorMessage":"1","errorStyle":"stop","sqref":ref},children=(E(M,"formula1",text=str(lo)),E(M,"formula2",text=str(hi)))))
    h=["scenario","quantity_per_batch","unit_cost_cents","batches","fixed_cost_cents","total_units","variable_cost_cents","total_cost_cents"]
    s=[row(1,h)]
    for r,(i,j,k) in enumerate(itertools.product(range(len(qs)),range(len(cs)),range(len(bs))),2):
        qty,cost,batches=qs[i],cs[j],bs[k]
        units=qty*batches;variable=units*cost;total=variable+f
        need(total<=999999999999999,"cost_limit")
        formulas={1:"Assumptions!"+chr(36)+"A"+chr(36)+str(i+2),2:"Assumptions!"+chr(36)+"B"+chr(36)+str(j+2),3:"Assumptions!"+chr(36)+"C"+chr(36)+str(k+2),4:"Assumptions!"+chr(36)+"D"+chr(36)+"2",5:f"B{r}*D{r}",6:f"F{r}*C{r}",7:f"G{r}+E{r}"}
        s.append(row(r,[r-1,qty,cost,batches,f,units,variable,total],formulas))
    types=[E(T,"Default",{"Extension":"rels","ContentType":"application/vnd.openxmlformats-package.relationships+xml"}),E(T,"Default",{"Extension":"xml","ContentType":"application/xml"})]
    for part,kind in (("/xl/workbook.xml","spreadsheetml.sheet.main+xml"),("/xl/worksheets/sheet1.xml","spreadsheetml.worksheet+xml"),("/xl/worksheets/sheet2.xml","spreadsheetml.worksheet+xml")):
        types.append(E(T,"Override",{"PartName":part,"ContentType":"application/vnd.openxmlformats-officedocument."+kind}))
    sheets=E(M,"sheets",children=(E(M,"sheet",{"name":"Assumptions","sheetId":"1","{"+R+"}id":"rId1"}),E(M,"sheet",{"name":"Scenarios","sheetId":"2","{"+R+"}id":"rId2"})))
    return {"[Content_Types].xml":E(T,"Types",children=types),
        "_rels/.rels":E(P,"Relationships",children=(relation("rId1","officeDocument","xl/workbook.xml"),)),
        "xl/workbook.xml":E(M,"workbook",children=(sheets,E(M,"calcPr",{"calcMode":"auto","fullCalcOnLoad":"1","forceFullCalc":"1"}))),
        "xl/_rels/workbook.xml.rels":E(P,"Relationships",children=(relation("rId1","worksheet","worksheets/sheet1.xml"),relation("rId2","worksheet","worksheets/sheet2.xml"))),
        "xl/worksheets/sheet1.xml":E(M,"worksheet",children=(E(M,"sheetData",children=a),E(M,"dataValidations",{"count":"4"},children=validation))),
        "xl/worksheets/sheet2.xml":E(M,"worksheet",children=(E(M,"sheetData",children=s),))},len(s)-1

def structural(elem,depth=0):
    need(depth<=16,"xml_depth_limit")
    children=list(elem)
    text=elem.text
    if children and text is not None and not text.strip():text=None
    # Whitespace-only tails are formatting; all other tails violate exact template.
    need(elem.tail is None or not elem.tail.strip(),"xml_unexpected_tail")
    return (elem.tag,tuple(sorted(elem.attrib.items())),text,tuple(structural(c,depth+1) for c in children))
def compare(exp,obs,trail=()):
    if exp[:3]!=obs[:3]:
        label=exp[0].split("}")[-1]
        return {"kind":"formula_mismatch" if label=="f" else "value_mismatch" if label in ("v","t") else "structure_mismatch",
                "child_indices":list(trail)}
    if len(exp[3])!=len(obs[3]):return {"kind":"structure_mismatch","child_indices":list(trail)}
    for i,(a,b) in enumerate(zip(exp[3],obs[3])):
        found=compare(a,b,trail+(i,))
        if found:return found
    return None
def read_parts(blob,expected_parts):
    need(len(blob)<=MAX_ZIP,"zip_limit")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        entries=z.infolist()
        need(len(entries)==len(expected_parts) and set(e.filename for e in entries)==set(expected_parts),"zip_member_set")
        need(all(e.file_size<=MAX_PART and not (e.flag_bits&1) and e.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) for e in entries),"zip_member_limit")
        need(sum(e.file_size for e in entries)<=4*MAX_PART,"zip_total_limit")
        parts={}
        for e in entries:
            data=z.read(e);need(len(data)==e.file_size,"zip_size_mismatch")
            text=data.decode("utf-8")
            if text.startswith("<?xml "):
                pos=text.find("?>");need(pos>=0,"xml_declaration");text=text[pos+2:]
            need("<!" not in text and "<?" not in text,"xml_forbidden_markup")
            parts[e.filename]=structural(ET.fromstring(text))
        return parts
def reconcile(req):
    need(isinstance(req,dict) and set(req)=={"assumptions","workbook_base64"},"request_schema")
    exp,n=expected(validate(req["assumptions"]))
    enc=req["workbook_base64"];need(isinstance(enc,str),"base64_required")
    try:blob=base64.b64decode(enc,validate=True)
    except (ValueError,binascii.Error):raise Refusal("base64_invalid")
    try:parts=read_parts(blob,exp)
    except (zipfile.BadZipFile,ET.ParseError,UnicodeError,RuntimeError,NotImplementedError,RecursionError):raise Refusal("workbook_invalid")
    for name in exp:
        diff=compare(exp[name],parts[name])
        if diff:return {"status":"mismatch","part":name,**diff},1
    return {"status":"matched_generated_template","workbook_sha256":hashlib.sha256(blob).hexdigest(),"scenario_count":n,"formula_cells_checked":7*n,"cached_cells_checked":7*n,"source_assumptions_exact":True,"recalculation_executed":False},0
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def main():
    def emit(obj,rc):print(json.dumps(obj,sort_keys=True,separators=(",",":")));return rc
    raw=sys.stdin.buffer.read(MAX_INPUT+1)
    if len(raw)>MAX_INPUT:return emit({"error":"input_limit"},2)
    try:
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")))
        obj,rc=reconcile(req);return emit(obj,rc)
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,OverflowError,RecursionError,UnicodeError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
