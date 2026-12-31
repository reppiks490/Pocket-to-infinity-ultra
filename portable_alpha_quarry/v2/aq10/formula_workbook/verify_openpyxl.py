"""Optional read-only verification; uses installed openpyxl, never installs/executes Excel."""
import io,itertools,json,pathlib,subprocess,sys
import openpyxl
HERE=pathlib.Path(__file__).resolve().parent
cases=json.loads((HERE/"parity.json").read_text())["cases"]
total=0
for case in cases:
    q=case["input"]
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"formula_workbook.py")],input=json.dumps(q).encode(),capture_output=True,check=True)
    w1=openpyxl.load_workbook(io.BytesIO(p.stdout),read_only=True,data_only=False)
    w2=openpyxl.load_workbook(io.BytesIO(p.stdout),read_only=True,data_only=True)
    assert w1.sheetnames==w2.sheetnames==["Assumptions","Scenarios"]
    rows=list(w1["Scenarios"].values);caches=list(w2["Scenarios"].values)
    expected=case["expected"]["rows"]
    assert len(rows)==len(caches)==len(expected)+1
    headers=rows[0];assert headers==caches[0]
    combos=itertools.product(range(len(q["quantities"])),range(len(q["unit_cost_cents"])),range(len(q["batches"])))
    for n,(r,c,e,(i,j,k)) in enumerate(zip(rows[1:],caches[1:],expected,combos),2):
        assert c==tuple(e[h] for h in headers)
        assert r==(n-1,"=Assumptions!"+chr(36)+"A"+chr(36)+str(i+2),"=Assumptions!"+chr(36)+"B"+chr(36)+str(j+2),"=Assumptions!"+chr(36)+"C"+chr(36)+str(k+2),"=Assumptions!"+chr(36)+"D"+chr(36)+"2",f"=B{n}*D{n}",f"=F{n}*C{n}",f"=G{n}+E{n}")
        total+=1
    w1.close();w2.close()
print(f"openpyxl {openpyxl.__version__} read-only formula and data-only cache parity: {total} scenarios, {len(cases)} workbooks")
