import base64, hashlib, io, random, unittest, zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal
from literal_typed_xlsx import build
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def cell(k,v):return {"type":k,"value":v}
def independent(result):
    payload=base64.b64decode(result["xlsx_base64"],validate=True)
    assert hashlib.sha256(payload).hexdigest()==result["sha256"]
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        assert z.testzip() is None
        assert set(z.namelist())=={"[Content_Types].xml","_rels/.rels","xl/workbook.xml","xl/_rels/workbook.xml.rels","xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"}
        for n in z.namelist():
            root=ET.fromstring(z.read(n))
            assert not any(x.tag.rsplit("}",1)[-1] in {"f","externalLink","hyperlink","definedName","vbaProject"} or x.get("TargetMode")=="External" for x in root.iter())
        v,t=[ET.fromstring(z.read("xl/worksheets/sheet"+str(i)+".xml")) for i in (1,2)]
        values={x.get("r"):x for x in v.findall(".//m:c",NS)}
        out=[]
        for row in t.findall(".//m:row",NS):
            cells=[]
            for tag in row.findall("m:c",NS):
                kind=tag.find("m:is/m:t",NS).text
                ref=tag.get("r"); node=values.get(ref)
                if kind=="null":assert node is None;value=None
                elif kind=="boolean":assert node.get("t")=="b";value=node.find("m:v",NS).text=="1"
                elif kind=="integer":assert node.get("t")=="n";value=int(node.find("m:v",NS).text)
                else:assert node.get("t")=="inlineStr";value=node.find("m:is/m:t",NS).text or ""
                cells.append(cell(kind,value))
            out.append(cells)
        return out
class Tests(unittest.TestCase):
    def test_literal(self):
        rows=[[cell("null",None),cell("integer",0),cell("boolean",False),cell("text",""),cell("decimal","0.000"),cell("text","=SUM(A1:A9)"),cell("text","日本語 🐸 & < >"),cell("text"," x\r\ny\t "),cell("decimal","-12345678901234567890.00001")]]
        self.assertEqual(independent(build({"rows":rows})),rows)
        self.assertEqual(build({"rows":rows}),build({"rows":rows}))
    def test_random_dimensions(self):
        rng=random.Random(813)
        pool=[cell("null",None),cell("boolean",False),cell("boolean",True),cell("integer",0),cell("integer",999999999999999),cell("decimal","1.00200"),cell("decimal","-0.00053"),cell("text","=3+5"),cell("text",""),cell("text","🐸")]
        count=0
        for h,w in [(1,1),(2,32),(128,32),(9,7),(7,9)]:
            rows=[[rng.choice(pool) for _ in range(w)] for _ in range(h)]
            actual=independent(build({"rows":rows}));self.assertEqual(actual,rows)
            self.assertEqual(sum(Decimal(c["value"]) for row in actual for c in row if c["type"]=="decimal"),sum(Decimal(c["value"]) for row in rows for c in row if c["type"]=="decimal"))
            count+=h*w
        print("Independent cells:",count+9)
    def test_refusals(self):
        malformed=[None,{},{"rows":[]},{"rows":[[]]},{"rows":[[cell("integer",1)],[cell("integer",2),cell("integer",3)]]},{"rows":[[cell("null",None)]]*129}]
        malformed += [{"rows":[[x]]} for x in [cell("integer",True),cell("integer",10**15),cell("decimal","1e2"),cell("decimal",1.2),cell("decimal","01"),cell("boolean",0),cell("null",""),cell("text","\x00"),cell("text","_x000D_"),cell("text","x"*257),cell("text","\ud800"),cell("formula","3+5")]]
        for a in malformed:
            with self.assertRaises(ValueError):build(a)
        print("Refusals:",len(malformed))
if __name__=="__main__":unittest.main()
