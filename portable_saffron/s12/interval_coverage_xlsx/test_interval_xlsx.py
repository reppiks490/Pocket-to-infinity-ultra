import csv,io,json,unittest,zipfile,hashlib
from xml.etree import ElementTree as ET
from interval_coverage_xlsx import generate
from interval_coverage_csv import restore_csv
S={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def sha(b):return hashlib.sha256(b).hexdigest()
def row(i,s,e,d,u="mm"):
    return {"id":"I"+str(i),"series":"Synthetic","start":s,"end":e,"unit":u,"depth":d}
def input(rows,end):return json.dumps({"start_second":0,"end_second":end,"series":"Synthetic","intervals":rows}).encode()
def grid(payload,path):
    root=ET.fromstring(payload)
    return [[(c.get("t"),c.findtext("s:is/s:t",namespaces=S)) for c in row.findall("s:c",S)] for row in root.findall(".//s:row",S)]
class WorkbookTest(unittest.TestCase):
    def check(self,raw,parts,segments):
        content=generate(raw);self.assertEqual(content,generate(raw))
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            self.assertIsNone(z.testzip());m=json.loads(z.read("MANIFEST.json"));c=z.read("coverage.csv")
            self.assertEqual(m["csv_sha256"],sha(c));self.assertEqual(m["input_sha256"],sha(raw));self.assertEqual(len(m["parts"]),parts)
            self.assertEqual(len(z.namelist()),parts+2)
            rows=list(csv.reader(io.StringIO(c.decode(),newline="")));self.assertEqual(len(rows),segments+18)
            result=[];cursor=1
            for part in m["parts"]:
                self.assertEqual(part["start_data_row"],cursor)
                b=z.read(part["file"]);self.assertEqual(sha(b),part["sha256"])
                with zipfile.ZipFile(io.BytesIO(b)) as w:
                    self.assertIsNone(w.testzip())
                    values=grid(w.read("xl/worksheets/sheet1.xml"),"");types=grid(w.read("xl/worksheets/sheet2.xml"),"")
                    self.assertTrue(all(t=="inlineStr" for line in values for t,v in line))
                    self.assertTrue(all(t=="inlineStr" and v=="text" for line in types for t,v in line))
                    self.assertEqual([v for t,v in values[0]],rows[0])
                    self.assertEqual(len(values),part["data_rows"]+1)
                    result.extend([[v for t,v in line] for line in values[1:]])
                cursor+=part["data_rows"]
            self.assertEqual(result,rows[1:]);self.assertEqual(restore_csv(c.decode()),json.loads(raw));self.assertEqual(m["data_rows"],len(result))
            return m
    def test_example(self):
        self.check(input([row(0,1,3,"0"),row(1,3,5,None),row(2,7,10,"0.125","in")],12),1,6)
    def test_max(self):
        m=self.check(input([row(i,2*i+1,2*i+2,None if i%2 else "999999999.999999","in" if i%4==0 else "mm") for i in range(1024)],2049),17,2049)
        self.assertEqual(m["parts"][-1]["data_rows"],34)
    def test_refuse(self):
        for b in (b"{}",input([row(0,0,3,"0"),row(1,2,5,None)],6),b"x"*400001):
            with self.assertRaises(ValueError):generate(b)
if __name__=="__main__":unittest.main()
