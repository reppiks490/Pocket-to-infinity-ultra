import io,itertools,json,pathlib,subprocess,sys,unittest,xml.etree.ElementTree as ET,zipfile
HERE=pathlib.Path(__file__).resolve().parent
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def cli(q=None,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"formula_workbook.py")],input=raw if raw is not None else json.dumps(q).encode(),capture_output=True,timeout=10)
def fixture():return json.loads((HERE/"example.json").read_text())
class Tests(unittest.TestCase):
    def test_pinned_model_and_formula_cache_oracle(self):
        cases=json.loads((HERE/"parity.json").read_text())["cases"]
        for case in cases:
            q=case["input"];p=cli(q);self.assertEqual(p.returncode,0)
            with zipfile.ZipFile(io.BytesIO(p.stdout)) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()),{"[Content_Types].xml","_rels/.rels","xl/workbook.xml","xl/_rels/workbook.xml.rels","xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"})
                for rn in ("_rels/.rels","xl/_rels/workbook.xml.rels"):
                    self.assertNotIn(b"TargetMode",z.read(rn))
                wb=ET.fromstring(z.read("xl/workbook.xml"));s=ET.fromstring(z.read("xl/worksheets/sheet2.xml"));a=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
                self.assertEqual(wb.find("m:calcPr",NS).attrib,{"calcMode":"auto","fullCalcOnLoad":"1","forceFullCalc":"1"})
                self.assertEqual(len(a.findall(".//m:dataValidation",NS)),4)
                data={c.attrib["r"]:c for c in a.findall(".//m:c",NS)}
                for axis,col in (("quantities","A"),("unit_cost_cents","B"),("batches","C")):
                    for i,v in enumerate(q[axis],2):self.assertEqual(int(data[f"{col}{i}"].find("m:v",NS).text),v)
                self.assertEqual(int(data["D2"].find("m:v",NS).text),q["fixed_cost_cents"])
                self.assertEqual(data["E2"].attrib["t"],"inlineStr")
                self.assertEqual(data["E2"].find(".//m:t",NS).text,q["title"])
                self.assertEqual(a.findall(".//m:f",NS),[])
                rows=case["expected"]["rows"];headers=[c.find(".//m:t",NS).text for c in s.findall(".//m:row[@r='1']/m:c",NS)]
                combos=itertools.product(range(len(q["quantities"])),range(len(q["unit_cost_cents"])),range(len(q["batches"])))
                self.assertEqual(len(s.findall(".//m:row",NS)),len(rows)+1)
                for idx,(row,(i,j,k)) in enumerate(zip(rows,combos),2):
                    cells=s.findall(f".//m:row[@r='{idx}']/m:c",NS)
                    self.assertEqual([int(c.find("m:v",NS).text) for c in cells],[row[h] for h in headers])
                    expected=[f"Assumptions!$A${i+2}",f"Assumptions!$B${j+2}",f"Assumptions!$C${k+2}","Assumptions!$D$2",f"B{idx}*D{idx}",f"F{idx}*C{idx}",f"G{idx}+E{idx}"]
                    self.assertEqual([c.find("m:f",NS).text for c in cells[1:]],expected)
                    self.assertIsNone(cells[0].find("m:f",NS))
    def test_deterministic(self):
        self.assertEqual(cli(fixture()).stdout,cli(fixture()).stdout)
    def test_limits(self):
        q={"title":"Test","quantities":list(range(1,11)),"unit_cost_cents":list(range(10)),"batches":[1,2,3,4,5],"fixed_cost_cents":0}
        self.assertEqual(cli(q).returncode,0);q["batches"].append(6);self.assertEqual(cli(q).returncode,2)
        q={"title":"Test","quantities":[100000],"unit_cost_cents":[10000000],"batches":[1000],"fixed_cost_cents":0}
        self.assertEqual(cli(q).returncode,2)
    def test_refusals(self):
        for change in ({"title":"x\n"},{"quantities":[True]},{"quantities":[0]},{"quantities":[1,1]},{"unit_cost_cents":[1.2]},{"unit_cost_cents":[-1]},{"batches":[1001]},{"fixed_cost_cents":True},{"fixed_cost_cents":-1},{"formula":"=1"}):
            q=fixture();q.update(change);p=cli(q);self.assertEqual((p.returncode,p.stdout),(2,b""))
        for raw in (b'\xff',b'NaN',b'{"title":"x","title":"y"}',b' '*65537):
            self.assertEqual(cli(raw=raw).returncode,2)
if __name__=="__main__":unittest.main()
