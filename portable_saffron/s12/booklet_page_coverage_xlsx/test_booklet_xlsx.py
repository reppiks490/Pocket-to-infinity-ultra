import csv,io,json,unittest,hashlib,zipfile
from xml.etree import ElementTree as ET
from booklet_coverage_xlsx import generate
from booklet_coverage_csv import verify_csv
S={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def sha(b):return hashlib.sha256(b).hexdigest()
def rec(p,t):return {"page":p,"text":t,"sha256":None if t is None else sha(t.encode())}
def grid(b):
    root=ET.fromstring(b)
    return [[(c.get("t"),c.findtext("s:is/s:t",namespaces=S)) for c in row.findall("s:c",S)] for row in root.findall(".//s:row",S)]
class TestXlsx(unittest.TestCase):
    def check(self,a,parts):
        raw=json.dumps(a,ensure_ascii=False).encode();b=generate(raw);self.assertEqual(b,generate(raw))
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            self.assertIsNone(z.testzip());m=json.loads(z.read("MANIFEST.json"));c=z.read("coverage.csv")
            self.assertEqual(m["input_sha256"],sha(raw));self.assertEqual(m["csv_sha256"],sha(c));self.assertEqual(m["coverage_json_sha256"],sha(z.read("coverage.json")))
            self.assertEqual(len(m["parts"]),parts);self.assertEqual(len(z.namelist()),parts+3)
            self.assertTrue(verify_csv(a,c.decode()))
            rows=list(csv.reader(io.StringIO(c.decode(),newline="")));result=[];cursor=1
            for part in m["parts"]:
                self.assertEqual(part["start_data_row"],cursor);x=z.read(part["file"]);self.assertEqual(sha(x),part["sha256"])
                with zipfile.ZipFile(io.BytesIO(x)) as w:
                    self.assertIsNone(w.testzip());values=grid(w.read("xl/worksheets/sheet1.xml"));types=grid(w.read("xl/worksheets/sheet2.xml"))
                    self.assertTrue(all(t=="inlineStr" for line in values for t,v in line))
                    self.assertTrue(all(t=="inlineStr" and v=="text" for line in types for t,v in line))
                    self.assertEqual([v for t,v in values[0]],rows[0]);self.assertEqual(len(values),part["data_rows"]+1)
                    result.extend([[v for t,v in line] for line in values[1:]])
                cursor+=part["data_rows"]
            self.assertEqual(result,rows[1:]);self.assertEqual(m["data_rows"],len(result));return m
    def test_sample(self):
        self.check({"title":'=title, "café" 🐸',"pages":5,"records":[rec(1,None),rec(2,""),rec(3," "),rec(5,"🐸")]},1)
    def test_max(self):
        m=self.check({"title":"Max","pages":256,"records":[rec(i,"x") for i in range(1,257)]},5);self.assertEqual(m["data_rows"],525);self.assertEqual(m["parts"][-1]["data_rows"],17)
    def test_refuse(self):
        for b in (b"{}",json.dumps({"title":"_x0041_","pages":1,"records":[]}).encode(),b"x"*10_000_001):
            with self.assertRaises(ValueError):generate(b)
if __name__=="__main__":unittest.main()
