import io,itertools,json,pathlib,subprocess,sys,unittest,xml.etree.ElementTree as ET,zipfile
HERE=pathlib.Path(__file__).resolve().parent
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main","r":"http://schemas.openxmlformats.org/package/2006/relationships"}
def cli(obj=None,raw=None,json_mode=True):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"scenario.py")]+(["--json"] if json_mode else []),
        input=raw if raw is not None else json.dumps(obj).encode(),capture_output=True,timeout=10)
def fixture():return json.loads((HERE/"example.json").read_text())
class TestScenario(unittest.TestCase):
    def test_arithmetic_oracle(self):
        q=fixture();p=cli(q);self.assertEqual(p.returncode,0)
        rows=json.loads(p.stdout)["rows"]
        expected={(x,y,z):(x*z,x*y*z,x*y*z+100) for x,y,z in itertools.product(q["quantities"],q["unit_cost_cents"],q["batches"])}
        actual={(r["quantity_per_batch"],r["unit_cost_cents"],r["batches"]):(r["total_units"],r["variable_cost_cents"],r["total_cost_cents"]) for r in rows}
        self.assertEqual(actual,expected);self.assertEqual(len(rows),8)
    def test_workbook_zip_xml_and_literal(self):
        q=fixture();q["title"]="=1+2 <&>"
        p=cli(q,json_mode=False);self.assertEqual(p.returncode,0)
        self.assertEqual(p.stdout,cli(q,json_mode=False).stdout)
        with zipfile.ZipFile(io.BytesIO(p.stdout)) as z:
            self.assertIsNone(z.testzip())
            names={"[Content_Types].xml","_rels/.rels","xl/workbook.xml","xl/_rels/workbook.xml.rels","xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"}
            self.assertEqual(set(z.namelist()),names)
            docs={n:ET.fromstring(z.read(n)) for n in names}
            for n in ["_rels/.rels","xl/_rels/workbook.xml.rels"]:
                self.assertTrue(all("TargetMode" not in r.attrib for r in docs[n]))
            self.assertEqual([s.attrib["name"] for s in docs["xl/workbook.xml"].findall(".//m:sheet",NS)],["Assumptions","Scenarios"])
            a=docs["xl/worksheets/sheet1.xml"];s=docs["xl/worksheets/sheet2.xml"]
            cell=a.find(".//m:c[@r='B2']",NS)
            self.assertEqual(cell.attrib["t"],"inlineStr");self.assertEqual(cell.find(".//m:t",NS).text,q["title"])
            self.assertEqual(a.findall(".//m:f",NS)+s.findall(".//m:f",NS),[])
            rows=json.loads(cli(q).stdout)["rows"]
            headers=[c.find(".//m:t",NS).text for c in s.findall(".//m:row[@r='1']/m:c",NS)]
            for i,row in enumerate(rows,2):
                actual=[int(c.find("m:v",NS).text) for c in s.findall(f".//m:row[@r='{i}']/m:c",NS)]
                self.assertEqual(actual,[row[k] for k in headers])
    def test_zero_and_limit(self):
        q={"title":"Test","quantities":list(range(1,11)),"unit_cost_cents":list(range(10)),"batches":list(range(1,6)),"fixed_cost_cents":0}
        p=cli(q);self.assertEqual(p.returncode,0)
        self.assertEqual(json.loads(p.stdout)["scenario_count"],500)
        q["batches"].append(6);self.assertEqual(cli(q).returncode,2)
    def test_refusals(self):
        for change in ({"title":"a\n"},{"quantities":[True]},{"quantities":[0]},{"quantities":[1,1]},{"unit_cost_cents":[1.2]},{"unit_cost_cents":[-1]},{"batches":[1001]},{"fixed_cost_cents":True},{"fixed_cost_cents":-1},{"extra":"x"}):
            q=fixture();q.update(change);p=cli(q,json_mode=False)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
    def test_bad_raw(self):
        for raw in (b'\xff',b'NaN',b'{"title":"x","title":"y"}',b' '*65537):
            self.assertEqual(cli(raw=raw).returncode,2)
if __name__=="__main__":unittest.main()
