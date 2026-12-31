"""Independent literal typed grid comparison on maximum 500 supplied materials."""
from fractions import Fraction
import csv,io,json,hashlib
from material_csv import export,verify
from material_batch import audit
HEADER=["kind","id","unit","status","per_batch","required","pack_size","stock_unit","stock_type","stock_json","shortfall","packs","pack_quantity","remaining","detail_json"]
def j(v):return "json:"+json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def dec(n):return f"{n//100}.{n%100:02}"
items=[];stock=[];expect=[];known=0;total_pack=0
for i in range(500):
    id=f"M{i:03}";unit="kg" if i%2 else "m";req=(i*17)%83;sz=(i*7)%17+1;available=(i*31)%71
    per=dec(req);size=dec(sz);need=Fraction(req*2,100)
    items.append({"id":id,"unit":unit,"per_batch":per,"pack_size":size})
    status=("planned","absent_stock","missing_quantity","null_quantity","blank_quantity","invalid_quantity","unit_mismatch","invalid_quantity")[i%8]
    stock_unit=unit if status!="unit_mismatch" else "g"
    has=status!="absent_stock";present=status not in ("absent_stock","missing_quantity")
    value={"planned":dec(available),"null_quantity":None,"blank_quantity":" \t","invalid_quantity":False,"unit_mismatch":"1"} .get(status)
    if i%8==7:value="e\u0301雪🙂,\r\n\"x\""
    t="absent" if not has else "missing" if not present else "null" if value is None else "boolean" if type(value) is bool else "text"
    if has:
        s={"id":id,"unit":stock_unit}
        if present:s["available"]=value
        stock.append(s)
    result=["","","",""]
    if status=="planned":
        p=next(p for p in range(167) if available+p*sz>=2*req)
        result=[str(Fraction(max(0,2*req-available),100)),str(p),str(Fraction(p*sz,100)),str(Fraction(available+p*sz-2*req,100))]
        known+=1;total_pack+=p
    expect.append(["item",id,unit,status,per,str(need),size,stock_unit if has else "",t,j(value) if present else "",*result,""])
a={"batches":2,"items":items,"stock":stock};raw=export(a)
g=list(csv.reader(io.StringIO(raw,newline="")));assert g[0]==HEADER and len(g)==503 and g[3:]==expect
s=json.loads(g[1][14][5:]);assert s=={"batches":2,"items":500,"planned":known,"unplanned":500-known,"coverage":str(Fraction(known,500)),"known_packs":total_pack,"all_items_planned":False}
d=hashlib.sha256(json.dumps(audit(a),sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
assert g[2][14]=="sha256:"+d;assert not verify(a,raw.replace("json:false","json:0",1))
a["items"].reverse();a["stock"].reverse();assert export(a)==raw
print(json.dumps({"source_ref":"a715a9e0640d64d8fd60914b44308294b8c56e89","source_sha256":"56c86d7fcce762b84db74141401ce8f310f2348a1508917170354f2424a22836","command":"python3 -B verify-material-grid.py","data_rows":502,"item_rows":500,"exact_item_cells":7500,"summary":s,"csv_sha256":hashlib.sha256(raw.encode()).hexdigest(),"csv_bytes":len(raw.encode()),"canonical_result_sha256":d,"mutation_refused":True,"reverse_identical":True,"scope":"actual isolated synthetic grid; no installed application, Office or purchase"},sort_keys=True,indent=2))
