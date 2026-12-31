"""Maximum literal-cell worksheet generation, exact independent XML readback of our synthetic file."""
import base64,hashlib,io,json,pathlib,sys,zipfile,xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1]);pin="e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"literal_typed_xlsx.py").read_bytes())==pin
sys.path.insert(0,str(root.resolve()))
from literal_typed_xlsx import build
def literal(i,j):
    return (f"row {i:03d} col {j:02d} \r\n\t &<> é e\u0301 漢 🙂"+"𐍈"*256)[:256]
rows=[[{"type":"text","value":literal(i,j)} for j in range(1,33)] for i in range(1,129)]
res=build({"rows":rows});assert res==build({"rows":rows})
b=base64.b64decode(res["xlsx_base64"],validate=True);assert sha(b)==res["sha256"]
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
names={"[Content_Types].xml","_rels/.rels","xl/workbook.xml","xl/_rels/workbook.xml.rels","xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"}
with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert z.testzip() is None and set(z.namelist())==names
    for n in names:
        xml=ET.fromstring(z.read(n))
        assert not any(x.tag.rsplit("}",1)[-1] in {"f","hyperlink","externalLink","definedName","vbaProject"} or x.get("TargetMode")=="External" for x in xml.iter())
    v,t=[ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")) for i in (1,2)]
    assert len(v.findall(".//m:c",NS))==len(t.findall(".//m:c",NS))==4096
    for i,(vrow,trow) in enumerate(zip(v.findall(".//m:row",NS),t.findall(".//m:row",NS)),1):
        assert vrow.get("r")==trow.get("r")==str(i)
        for j,(vc,tc) in enumerate(zip(vrow.findall("m:c",NS),trow.findall("m:c",NS)),1):
            col=chr(64+j) if j<=26 else "A"+chr(64+j-26)
            assert vc.get("r")==tc.get("r")==col+str(i)
            assert vc.get("t")==tc.get("t")=="inlineStr"
            assert vc.find("m:is/m:t",NS).text==literal(i,j)
            assert tc.find("m:is/m:t",NS).text=="text"
    totals={n:len(z.read(n)) for n in sorted(names)}
bad={"rows":[[{"type":"text","value":"🙂"*257}]]}
try:build(bad)
except ValueError as exc:refusal=str(exc)
else:raise AssertionError("257 codepoints accepted")
print(json.dumps({"scope":"actual isolated original XLSX binary generation and strict XML readback, no spreadsheet app, active content or imported archive","source_ref":"96634a97c4f25bb8bfc7dd877405614530991416","source_sha256":pin,"python":sys.version.split()[0],"rows":128,"cols":32,"value_cells":4096,"type_cells":4096,"codepoints_per_value":256,"exact_literal_codepoints":4096*256,"archive_bytes":len(b),"archive_sha256":sha(b),"xml_bytes":totals,"deterministic_repeat":True,"refusal":refusal},sort_keys=True,indent=2))
