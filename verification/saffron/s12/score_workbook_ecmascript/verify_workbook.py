"""Read independent XLSX literal cells against Node CSV; no spreadsheet application."""
import csv,hashlib,io,json,subprocess,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
P=Path(__file__).resolve().parent
pins={"score_xlsx.py":"35e7c7204bb60827f2bafa2b57dcbac8918b6bb2581dba679e61a5a498c9f11c","literal_typed_xlsx.py":"e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226","score_csv.mjs":"64bb22c61d9ebb6cc06d5868d8ff704b9dc5678385a79ed1986b5db70452c177","score_coverage.mjs":"f3da9786530c874ded2faeb34cd308eb6143d19a168c01471095e593149f8e44","score_round.mjs":"597d4f9ca6fbb8d7761f7a07af56adf02a7658b21a508fbfd1906b7f13e357ec","grid_node.mjs":"e835b401492e85f07ec78a2ebe0269be2996af53252e4de2b16df04abd40ddc2"}
def sha(b):return hashlib.sha256(b).hexdigest()
for p,h in pins.items():assert sha((P/p).read_bytes())==h,p
from score_xlsx import generate
a=dict(items=[dict(id=f"R{i:03}",maximum=32,weight=i+1) for i in range(500)],observations=[dict(id=f"R{i:03}",earned=[None,"",0,32,False,"雪,e\u0301🙂\r\n\"x\"","\u001c\u0085","\ufeff"][i%8]) for i in range(500)],threshold_percent="50",places=3,mode="half_even")
raw=json.dumps(a).encode()
node_csv=subprocess.run(["node",str(P/"grid_node.mjs")],input=raw,capture_output=True,check=True,timeout=30).stdout
expected=list(csv.reader(io.StringIO(node_csv.decode(),newline="")))
bundle=generate(raw);assert bundle==generate(raw)
ns={"x":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
got=[];types=0;parts=[]
with zipfile.ZipFile(io.BytesIO(bundle)) as z:
    assert z.testzip() is None and z.read("coverage.csv")==node_csv
    m=json.loads(z.read("MANIFEST.json"));assert m["csv_sha256"]==sha(node_csv)
    for p in m["parts"]:
        b=z.read(p["file"]);assert sha(b)==p["sha256"]
        with zipfile.ZipFile(io.BytesIO(b)) as w:
            assert w.testzip() is None
            for sheet in ("sheet1","sheet2"):
                tree=ET.fromstring(w.read(f"xl/worksheets/{sheet}.xml"))
                assert not tree.findall(".//x:f",ns)
                rows=[]
                for row in tree.findall(".//x:row",ns):
                    vals=[]
                    for c in row.findall("x:c",ns):
                        assert c.attrib["t"]=="inlineStr";vals.append(c.findtext("x:is/x:t",default="",namespaces=ns))
                    rows.append(vals)
                if sheet=="sheet1":
                    assert rows[0]==expected[0];got+=rows[1:];assert len(rows)-1==p["data_rows"]
                else:
                    assert all(v=="text" for row in rows for v in row);types+=sum(len(row) for row in rows)
            parts.append(p["data_rows"])
assert got==expected[1:]
changed=[r[:] for r in got];changed[0][0]="changed";assert changed!=expected[1:]
print(json.dumps(dict(pins=pins,parts=parts,rows=len(got),columns=13,data_values=sum(len(r) for r in got),literal_type_cells=types,node_csv_sha256=sha(node_csv),bundle_sha256=sha(bundle),changed_cell_detected=True,identical_bundle_rebuild=True,no_formula_elements=True),indent=2,sort_keys=True))
