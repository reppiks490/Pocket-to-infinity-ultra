"""Fixed typed CSV to separately numbered literal workbook parts, exact reconstruction."""
import base64,csv,hashlib,io,json,pathlib,subprocess,sys,zipfile
from xml.etree import ElementTree as ET
root=pathlib.Path(sys.argv[1]);pins={"literal_typed_xlsx.py":"e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226","signed_csv.py":"0e8e8d7e4d3968a6fbb66942f7a926bb0abd99bdd580b08253fbc0c4c644211e","unit_round.py":"9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a","round_rows.py":"f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
sys.path.insert(0,str(root))
from literal_typed_xlsx import build
raw=json.dumps({"dimension":"length","scale":6,"mode":"half_even","rows":[{"id":f"R{i}","value":"999999999999.99999999","unit":"m"} for i in range(512)]},sort_keys=True).encode()
p=subprocess.run([sys.executable,"-B",str(root/"signed_csv.py")],input=raw,capture_output=True,timeout=15)
assert p.returncode==0 and sha(p.stdout)=="e40871630df6055d1e1c1213da032b712a55093694bdf30d6577692747eef3de"
r=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True));head=r[0];data=r[1:];assert len(head)==13
def cell(v):return {"type":"text","value":v}
def grid(rows):return [[cell(v) for v in row] for row in rows]
ns={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
parts=[];recovered=[]
for offset in range(0,len(data),127):
    expected=[head]+data[offset:offset+127];x=build({"rows":grid(expected)});payload=base64.b64decode(x["xlsx_base64"]);assert sha(payload)==x["sha256"]
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        assert z.testzip() is None and len(z.namelist())==6
        decoded=[]
        for file in ("xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"):
            tree=ET.fromstring(z.read(file));assert not tree.findall(".//s:f",ns)
            decoded.append([[c.find("s:is/s:t",ns).text or "" for c in row] for row in tree.findall(".//s:row",ns)])
    assert decoded[0]==expected and decoded[1]==[["text"]*len(head) for row in expected]
    assert build({"rows":grid(expected)})["xlsx_base64"]==x["xlsx_base64"]
    recovered.extend(decoded[0][1:])
    parts.append({"part":len(parts)+1,"start_data_row":offset+1,"data_rows":len(expected)-1,"xlsx_bytes":len(payload),"xlsx_sha256":sha(payload),"exact_text_grid":True})
def serialize(rows):
    out=io.StringIO(newline="");csv.writer(out,lineterminator="\r\n").writerows([head]+rows)
    return out.getvalue().encode()
assert serialize(recovered)==p.stdout
total=sum(int(row[8][2:]) for row in recovered if row[0]=="row")
assert total==511999999999999999995
altered=[row[:] for row in recovered];i=next(i for i,r in enumerate(altered) if r[0]=="row");altered[i][8]="i:"+str(int(altered[i][8][2:])+1);assert sha(serialize(altered))!=sha(p.stdout)
for bad in [{"rows":grid(r)},{"rows":[[{"type":"integer","value":total}]]}]:
    try:build(bad)
    except ValueError:pass
    else:raise AssertionError("documented bound accepted")
print(json.dumps({"scope":"actual isolated generated literal workbook part XML/CRC reconstruction; no spreadsheet app, generic bridge or host","source_pins":pins,"input_sha256":sha(raw),"csv_sha256":sha(p.stdout),"csv_bytes":len(p.stdout),"total_data_rows":len(data),"value_cells":sum((x["data_rows"]+1)*13 for x in parts),"parts":parts,"exact_total_units":str(total),"altered_row_detected":True,"refusals":["unsplit grid","21-digit numeric cell"],"python":sys.version.split()[0]},sort_keys=True,indent=2))
