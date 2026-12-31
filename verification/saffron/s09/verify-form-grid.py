"""Independent fixed periodic 100×32 grid oracle, no spreadsheet application."""
from collections import Counter
from fractions import Fraction
import csv,io,json,hashlib
from form_csv import export,verify
from form_coverage import audit
HEADER=["kind","row_id","field","declared_type","role","state","value_type","value_json","unexpected_nonblank","required","valid","coverage","detail_json"]
def ratio(n,d):return str(Fraction(n,d)) if d else ""
def j(v):return "json:"+json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def obj():
    fields={f"f{k:02}":("integer","boolean","text")[k%3] for k in range(32)}
    rows=[];expected_cells=[];field_stats={k:Counter() for k in fields};row_stats={}
    total=Counter()
    for i in range(100):
        rid=f"r{i:03}";rr={"id":rid,"roles":{},"values":{}};rc=Counter()
        for k,(name,kind) in enumerate(fields.items()):
            role=("required","optional","not_applicable")[(i+2*k)%3]
            state=("absent","null","blank","invalid","valid")[(i+k)%5]
            values={"null":None,"blank":" \t","invalid":{"integer":False,"boolean":0,"text":123}[kind],"valid":{"integer":0,"boolean":False,"text":"e\u0301｜雪🙂\r\n"}[kind]}
            rr["roles"][name]=role;has=state!="absent"
            val=values.get(state);vt="absent" if not has else "null" if val is None else {int:"integer",bool:"boolean",str:"text"}[type(val)]
            if has:rr["values"][name]=val
            un=role=="not_applicable" and state in ("invalid","valid")
            expected_cells.append(["cell",rid,name,kind,role,state,vt,j(val) if has else "",str(un).lower(),"","","",""])
            for counter in (rc,field_stats[name],total):
                counter[state]+=1;counter[role]+=1;counter["required_valid"]+=int(role=="required" and state=="valid");counter["unexpected_nonblank"]+=int(un)
        row_stats[rid]=rc;rows.append(rr)
    return {"fields":fields,"rows":rows},expected_cells,field_stats,row_stats,total
def main():
    req,cells,fields,rows,t=obj();raw=export(req)
    g=list(csv.reader(io.StringIO(raw,newline="")))
    assert g[0]==HEADER and len(g)==3335
    assert [r for r in g if r[0]=="cell"]==cells
    for r in g:
        if r[0]=="row":
            c=rows[r[1]];assert r[9:12]==[str(c["required"]),str(c["required_valid"]),ratio(c["required_valid"],c["required"])]
        elif r[0]=="field":
            c=fields[r[2]];assert r[9:12]==[str(c["required"]),str(c["required_valid"]),ratio(c["required_valid"],c["required"])]
            f=json.loads(r[12][5:]);assert all(f["states"][k]==c[k] for k in ("absent","null","blank","invalid","valid"))
            assert all(f[k]==c[k] for k in ("optional","not_applicable","unexpected_nonblank"))
    s=json.loads(g[1][12][5:]);assert all(s[k]==t[k] for k in ("required","required_valid","optional","not_applicable","unexpected_nonblank"))
    assert g[1][9:12]==[str(t["required"]),str(t["required_valid"]),ratio(t["required_valid"],t["required"])]
    a=audit(req);d=hashlib.sha256(json.dumps(a,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    assert g[2][12]=="sha256:"+d
    assert not verify(req,raw.replace("json:false","json:true",1))
    req["rows"].reverse();assert raw==export(req)
    print(json.dumps({"source_ref":"3b3ab7a89fb6e180bdd227be599ef45601dde54b","form_csv_sha256":"a3933036c5730d72e1b3464517276dab8163213767d54104bf31ce213a002275","form_coverage_sha256":"f3009fe9ebf9f5c911ada79faae7d478ace07a0db9fc62f29796e0cf5fc3ea7f","command":"python3 -B verify-form-grid.py","data_rows":len(g)-1,"exact_cell_rows":len(cells),"exact_cell_columns":len(cells)*len(HEADER),"summary":s,"csv_bytes":len(raw.encode()),"csv_sha256":hashlib.sha256(raw.encode()).hexdigest(),"audit_sha256":d,"literal_mutation_refused":True,"reversed_input_identical":True,"scope":"actual isolated synthetic grid only; no Office or Pocket invocation"},sort_keys=True,indent=2))
if __name__=="__main__":main()
