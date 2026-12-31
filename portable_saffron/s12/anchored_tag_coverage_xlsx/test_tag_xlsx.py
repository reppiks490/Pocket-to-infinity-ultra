import csv,io,json,unittest,zipfile,hashlib
from xml.etree import ElementTree as ET
from tag_coverage_xlsx import generate
from tag_coverage_csv import verify_csv
S={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def sha(b):return hashlib.sha256(b).hexdigest()
def note(i,body,claims):
    return {"id":i,"text":body,"sha256":sha(body.encode()),"tags":[{"tag":t,"start":s,"end":e,"quote":body[s:e]} for t,s,e in claims]}
def grid(payload):
    root=ET.fromstring(payload)
    return [[(c.get("t"),c.findtext("s:is/s:t",namespaces=S)) for c in row.findall("s:c",S)] for row in root.findall(".//s:row",S)]
class WorkbookTest(unittest.TestCase):
    def check(self,a,parts):
        raw=json.dumps(a,ensure_ascii=False).encode();content=generate(raw);self.assertEqual(content,generate(raw))
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            self.assertIsNone(z.testzip());m=json.loads(z.read("MANIFEST.json"));c=z.read("coverage.csv")
            self.assertEqual(m["csv_sha256"],sha(c));self.assertEqual(m["input_sha256"],sha(raw));self.assertEqual(len(m["parts"]),parts)
            self.assertEqual(m["coverage_json_sha256"],sha(z.read("coverage.json")));self.assertEqual(len(z.namelist()),parts+3)
            rows=list(csv.reader(io.StringIO(c.decode(),newline="")));self.assertTrue(verify_csv(a,c.decode()))
            result=[];cursor=1
            for part in m["parts"]:
                self.assertEqual(part["start_data_row"],cursor)
                b=z.read(part["file"]);self.assertEqual(sha(b),part["sha256"])
                with zipfile.ZipFile(io.BytesIO(b)) as w:
                    self.assertIsNone(w.testzip())
                    values=grid(w.read("xl/worksheets/sheet1.xml"));types=grid(w.read("xl/worksheets/sheet2.xml"))
                    self.assertTrue(all(t=="inlineStr" for line in values for t,v in line))
                    self.assertTrue(all(t=="inlineStr" and v=="text" for line in types for t,v in line))
                    self.assertEqual([v for t,v in values[0]],rows[0])
                    self.assertEqual(len(values),part["data_rows"]+1)
                    result.extend([[v for t,v in line] for line in values[1:]])
                cursor+=part["data_rows"]
            self.assertEqual(result,rows[1:]);self.assertEqual(m["data_rows"],len(result))
            return m
    def test_sample(self):
        self.check({"notes":[note("A","abcd",[(t,i,i+1) for i,t in enumerate(['=sum(1,2)','"A", café','cafe\u0301','🐸'])]),note("B","",[])]},1)
    def test_max(self):
        a={"notes":[note("N"+str(i).zfill(2),"abcd",[(f'T{(i*4+j)%64:02},"🐸"',j,j+1) for j in range(4)]) for i in range(64)]}
        m=self.check(a,34);self.assertEqual(m["parts"][-1]["data_rows"],43);self.assertEqual(m["data_rows"],4234)
    def test_refuse(self):
        for b in (b"{}",json.dumps({"notes":[note("A","x",[("_x0041_",0,1)])]}).encode(),b"x"*4000001):
            with self.assertRaises(ValueError):generate(b)
if __name__=="__main__":unittest.main()
