"""Prove explicitly numbered literal workbook continuation rows against exact typed CSV."""
import base64,csv,hashlib,io,json,pathlib,subprocess,sys,zipfile
from fractions import Fraction as F
from xml.etree import ElementTree as ET
root=pathlib.Path(sys.argv[1]);pins={"literal_typed_xlsx.py":"e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226","unit_csv.py":"d6c81978d95e0def146521ef3d41db217c8b26f6d9f0c0b19fcde5a416920064","unit_trim.py":"c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe","weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
sys.path.insert(0,str(root))
from literal_typed_xlsx import build
vals=[F((-1)**i*(i+1),99999999977-2*i) for i in range(64)];weights=[F(i+1,999999999937-2*i) for i in range(64)]
raw=json.dumps({"dimension":"temperature_difference","output_unit":"C","trim_each_tail":"1/7","observations":[{"value":str(v*F(9,5) if i%3==1 else v),"unit":("C","F","K")[i%3],"weight":str(w)} for i,(v,w) in enumerate(zip(vals,weights))]},sort_keys=True).encode()
p=subprocess.run([sys.executable,"-B",str(root/"unit_csv.py")],input=raw,capture_output=True,timeout=15);assert p.returncode==0,p.stderr
assert sha(p.stdout)=="0c650e29afb7d6a39d88dd4da05e876cd77557ef3c07a48ff7b1cab808b39cc4"
rows=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True))
cell=next(r[2] for r in rows if r[:2]==["worksheet","mean"]);assert len(cell)==2593
# Exact typed CSV cell, including s: marker, remains authoritative.
pieces=[cell[i:i+256] for i in range(0,len(cell),256)]
assert len(pieces)==11 and "".join(pieces)==cell
digest=sha(cell.encode())
def text(v):return {"type":"text","value":v}
def integer(v):return {"type":"integer","value":v}
grid=[[text(x) for x in ("field","part","total_parts","literal_chunk","sha256")]]+[[text("worksheet.mean"),integer(i),integer(len(pieces)),text(x),text(digest)] for i,x in enumerate(pieces,1)]
result=build({"rows":grid});payload=base64.b64decode(result["xlsx_base64"]);assert sha(payload)==result["sha256"]
ns={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    assert z.testzip() is None and len(z.namelist())==6
    decoded=[]
    for name in ("xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"):
        tree=ET.fromstring(z.read(name));assert not tree.findall(".//s:f",ns)
        rows=[]
        for row in tree.findall(".//s:row",ns):
            vals=[]
            for c in row:
                t=c.find("s:is/s:t",ns);v=c.find("s:v",ns)
                vals.append(t.text if t is not None else int(v.text))
            rows.append(vals)
        decoded.append(rows)
    expected=[[x["value"] for x in row] for row in grid]
    assert decoded[0]==expected
    assert decoded[1]==[[x["type"] for x in row] for row in grid]
def restore(rows):
    assert rows[0]==["field","part","total_parts","literal_chunk","sha256"]
    data=rows[1:];assert len(data)==11
    assert all(r[0]=="worksheet.mean" and r[1]==i and r[2]==len(data) and r[4]==digest for i,r in enumerate(data,1))
    out="".join(r[3] for r in data);assert sha(out.encode())==digest
    return out
assert restore(decoded[0])==cell
bad=[row[:] for row in decoded[0]];bad[1],bad[2]=bad[2],bad[1]
try:restore(bad)
except AssertionError:pass
else:raise AssertionError("reordered continuation accepted")
bad=[row[:] for row in decoded[0]];bad[1][3]="X"+bad[1][3][1:]
try:restore(bad)
except AssertionError:pass
else:raise AssertionError("altered continuation accepted")
try:build({"rows":[[text(cell)]]})
except ValueError:pass
else:raise AssertionError("oversize cell accepted")
assert build({"rows":grid})["xlsx_base64"]==result["xlsx_base64"]
if len(sys.argv)>2:pathlib.Path(sys.argv[2]).write_bytes(payload)
print(json.dumps({"scope":"actual isolated generated literal OOXML readback; not spreadsheet app or full workbook bridge","source_pins":pins,"input_sha256":sha(raw),"csv_sha256":sha(p.stdout),"cell_sha256":digest,"codepoints":len(cell),"chunks":[len(x) for x in pieces],"xlsx_sha256":sha(payload),"xlsx_bytes":len(payload),"rows":len(grid),"columns":5,"exact_readback":True,"refusals":["unchunked oversize cell","reordered chunks","altered chunk"],"python":sys.version.split()[0]},sort_keys=True,indent=2))
