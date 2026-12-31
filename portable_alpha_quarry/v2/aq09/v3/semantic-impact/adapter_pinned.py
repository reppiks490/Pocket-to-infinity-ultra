"""Reference-only adapter for exact AQ10 formula-companion OOXML template."""
import hashlib,io,itertools,json,re,sys,zipfile,xml.etree.ElementTree as E
MAIN="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
META={"[Content_Types].xml":"6b4136619753287bb8ade6d34e6b65e949b56d85a4b1f268bf5de8d064ef4168","_rels/.rels":"02494225c497f65ed925c54e1e109f17a922b25cd5d40266d3c544de310d82de","xl/workbook.xml":"e67936e31094ca6620b9392b94eaa3c095a4731817d57c465e9d505ebae97df7","xl/_rels/workbook.xml.rels":"6a821918e4396e5847429ce733fa55a3f415aac26bad6243582f88a54159fca1"}
PARTS=set(META)|{"xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"}
MAX_ZIP=262144
MAX_PART=1048576
class Invalid(ValueError):pass
def need(ok,msg): 
 if not ok:raise Invalid(msg)
def tag(n):return "{"+MAIN+"}"+n
def leaf(e,n):
 need(e.tag==tag(n) and not e.attrib and len(e)==0,"unexpected_xml")
 need(e.text is not None,"missing_text")
 return e.text
def empty_text(e):return (e.text is None or not e.text.strip()) and all(ch.tail is None or not ch.tail.strip() for ch in e)
def unpack(b):
 need(len(b)<=MAX_ZIP,"input_limit")
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  infos=z.infolist()
  need(len(infos)==6 and set(i.filename for i in infos)==PARTS,"unexpected_members")
  for i in infos:
   need(i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and not(i.flag_bits&1) and not i.is_dir() and i.file_size<=MAX_PART and (i.external_attr>>16)&0o170000!=0o120000,"unsafe_member")
  raw={i.filename:z.read(i) for i in infos}
 for k,h in META.items():need(hashlib.sha256(raw[k]).hexdigest()==h,"metadata_not_pinned")
 return raw
def worksheet(data,is_assumptions):
 s=data.decode("utf-8")
 # Reject DTD/entity declarations, comments, and processing instructions after XML declaration.
 prefix=re.match(r"<\?xml [^?]*\?>",s);body=s[prefix.end():] if prefix else s
 need("<!" not in body and "<?" not in body,"forbidden_xml")
 root=E.fromstring(s)
 need(root.tag==tag("worksheet") and not root.attrib and empty_text(root),"unexpected_worksheet")
 want=[tag("sheetData"),tag("dataValidations")] if is_assumptions else [tag("sheetData")]
 need([x.tag for x in root]==want,"unexpected_worksheet_children")
 d=root[0];need(not d.attrib and empty_text(d),"unexpected_sheet_data")
 rows=[]
 for idx,row in enumerate(d,1):
  need(idx<=(31 if is_assumptions else 501) and row.tag==tag("row") and row.attrib=={"r":str(idx)} and empty_text(row),"invalid_row")
  out={};last=""
  for c in row:
   need(c.tag==tag("c") and set(c.attrib)=={"r","t"} and empty_text(c),"invalid_cell")
   ref=c.attrib["r"];typ=c.attrib["t"]
   need(re.fullmatch(("[A-E]" if is_assumptions else "[A-H]")+str(idx),ref) is not None and ref[0]>last,"invalid_cell_order")
   col=ref[0];last=col
   if typ=="inlineStr":
    need(len(c)==1 and c[0].tag==tag("is") and not c[0].attrib and len(c[0])==1 and empty_text(c[0]),"invalid_inline")
    t=leaf(c[0][0],"t");need(1<=len(t)<=100,"inline_limit");out[col]=("text",t)
   elif typ=="n":
    ch=[a.tag for a in c];need(ch in ([tag("v")],[tag("f"),tag("v")]),"unsupported_cell_type")
    v=leaf(c[-1],"v");need(bool(re.fullmatch(r"[0-9]{1,15}",v)),"invalid_numeric_shape")
    if len(c)==2:
     f=leaf(c[0],"f");need(len(f)<=60,"formula_limit");out[col]=("formula",f)
    else:out[col]=("number",None)
   else:raise Invalid("unsupported_cell_type")
  need(bool(out),"empty_row");rows.append(out)
 need(bool(rows),"empty_worksheet")
 if is_assumptions:return rows,root[1]
 return rows,None
def validate_headers(row,labels):
 need(row=={chr(65+i):("text",x) for i,x in enumerate(labels)},"header_mismatch")
def assumptions(rows,validations):
 validate_headers(rows[0],["Quantity per batch","Unit cost cents","Batches","Fixed cost cents","Title"])
 need(2<=len(rows)<=31,"assumption_rows")
 counts=[]
 for col in "ABC":
  p=[idx for idx,r in enumerate(rows[1:],2) if col in r]
  need(bool(p) and p==list(range(2,2+len(p))),"assumption_axis_gap")
  counts.append(len(p))
 need(max(counts)==len(rows)-1,"assumption_rows")
 for i,row in enumerate(rows[1:],2):
  want={k:("number",None) for k,n in zip("ABC",counts) if i<=n+1}
  if i==2:
   need("E" in row and row["E"][0]=="text","missing_title_cell")
   want.update({"D":("number",None),"E":row["E"]})
  need(row==want,"assumption_cell_shape")
 v=validations;need(v.attrib=={"count":"4"} and len(v)==4 and empty_text(v),"validation_shape")
 for child,(ref,lo,hi) in zip(v,[(f"A2:A{counts[0]+1}",1,100000),(f"B2:B{counts[1]+1}",0,10000000),(f"C2:C{counts[2]+1}",1,1000),("D2",0,100000000)]):
  need(child.tag==tag("dataValidation") and child.attrib=={"type":"whole","operator":"between","allowBlank":"0","showErrorMessage":"1","errorStyle":"stop","sqref":ref} and len(child)==2 and empty_text(child),"validation_shape")
  need(leaf(child[0],"formula1")==str(lo) and leaf(child[1],"formula2")==str(hi),"validation_shape")
 return counts
def scenario(rows,counts):
 validate_headers(rows[0],["scenario","quantity_per_batch","unit_cost_cents","batches","fixed_cost_cents","total_units","variable_cost_cents","total_cost_cents"])
 n=counts[0]*counts[1]*counts[2];need(n<=500 and len(rows)==n+1,"scenario_grid_shape")
 for k,(i,j,l) in enumerate(itertools.product(*(range(n) for n in counts)),2):
  want={"A":("number",None),"B":("formula",f"Assumptions!$A${i+2}"),"C":("formula",f"Assumptions!$B${j+2}"),"D":("formula",f"Assumptions!$C${l+2}"),"E":("formula","Assumptions!$D$2"),"F":("formula",f"B{k}*D{k}"),"G":("formula",f"F{k}*C{k}"),"H":("formula",f"G{k}+E{k}")}
  need(rows[k-1]==want,"formula_template_mismatch")
def adapter(b):
 raw=unpack(b);ar,dv=worksheet(raw["xl/worksheets/sheet1.xml"],True);sr,_=worksheet(raw["xl/worksheets/sheet2.xml"],False)
 counts=assumptions(ar,dv);scenario(sr,counts)
 need(sum(map(len,ar))+sum(map(len,sr))<=256,"aq09_cell_limit")
 def cellmap(rows):
  return {c+str(i):({"formula":"="+v} if t=="formula" else {"value":None}) for i,row in enumerate(rows,1) for c,(t,v) in row.items()}
 return {"sheets":{"Assumptions":cellmap(ar),"Scenarios":cellmap(sr)}}
def main():
 try:
  b=sys.stdin.buffer.read(MAX_ZIP+1);out=adapter(b);print(json.dumps(out,sort_keys=True));return 0
 except (ValueError,UnicodeError,E.ParseError,zipfile.BadZipFile,RuntimeError,OverflowError,RecursionError,NotImplementedError) as exc:
  print(json.dumps({"error":str(exc) if isinstance(exc,Invalid) else "invalid_workbook"}));return 2
if __name__=="__main__":sys.exit(main())
