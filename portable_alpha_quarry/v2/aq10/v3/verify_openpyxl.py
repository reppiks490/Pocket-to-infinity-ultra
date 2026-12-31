"""Optional read-only openpyxl verification of fixed generated examples only."""
import io,itertools,json,base64
import openpyxl
def verify(q,result):
    blob=base64.b64decode(result["workbook_base64"])
    f=openpyxl.load_workbook(io.BytesIO(blob),read_only=True,data_only=False)
    v=openpyxl.load_workbook(io.BytesIO(blob),read_only=True,data_only=True)
    assert f.sheetnames==v.sheetnames==["Assumptions","Scenarios"]
    rows=list(f["Scenarios"].values)[1:];values=list(v["Scenarios"].values)[1:]
    a=q["assumptions"];count=0
    for i,(j,k,l) in enumerate(itertools.product(range(len(a["quantities"])),range(len(a["unit_cost_cents"])),range(len(a["batches"]))),2):
        qty=a["quantities"][j];cost=a["unit_cost_cents"][k];b=a["batches"][l];fixed=a["fixed_cost_cents"]
        assert rows[i-2]==(i-1,"=Assumptions!$A$"+str(j+2),"=Assumptions!$B$"+str(k+2),"=Assumptions!$C$"+str(l+2),"=Assumptions!$D$2",f"=B{i}*D{i}",f"=F{i}*C{i}",f"=G{i}+E{i}")
        assert values[i-2]==(i-1,qty,cost,b,fixed,qty*b,qty*b*cost,qty*b*cost+fixed)
        count+=1
    f.close();v.close()
    return {"reader":"openpyxl "+openpyxl.__version__,"read_only":True,"rows":count,"formula_cells_checked":7*count,"cached_cells_checked":7*count,"recalculation_executed":False}
if __name__=="__main__":
    from decision import build
    from test_decision import example
    a=example();b=example()
    b["assumptions"]["quantities"]=list(range(1,8));b["assumptions"]["unit_cost_cents"]=[1,2];b["assumptions"]["batches"]=[1,2]
    print(json.dumps([verify(q,build(q)) for q in (a,b)],sort_keys=True))
