import csv,hashlib,io,json,subprocess,sys,unittest,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path(__file__).parent
NS={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def sha(b):return hashlib.sha256(b).hexdigest()
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
class Tests(unittest.TestCase):
    def check(self,b,parts):
        p=run("quality_xlsx.py",b);q=run("quality_csv.py",b);self.assertEqual((p.returncode,q.returncode),(0,0))
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(p.stdout)))
        with zipfile.ZipFile(io.BytesIO(p.stdout)) as z:
            self.assertIsNone(z.testzip());m=json.loads(z.read("MANIFEST.json"));self.assertEqual(len(m["parts"]),parts);self.assertEqual(z.read("summary.csv"),q.stdout);self.assertEqual(m["csv_sha256"],sha(q.stdout));r=list(csv.reader(io.StringIO(q.stdout.decode(),newline=""),strict=True));actual=[]
            for part in m["parts"]:
                x=z.read(part["file"]);self.assertEqual(sha(x),part["sha256"])
                with zipfile.ZipFile(io.BytesIO(x)) as xz:
                    self.assertIsNone(xz.testzip());tree=ET.fromstring(xz.read("xl/worksheets/sheet1.xml"));self.assertFalse(tree.findall(".//s:f",NS))
                    vals=[[c.find("s:is/s:t",NS).text or "" for c in row] for row in tree.findall(".//s:row",NS)]
                    self.assertEqual(vals[0],r[0]);actual+=vals[1:]
                    types=ET.fromstring(xz.read("xl/worksheets/sheet2.xml"));self.assertTrue(all(c.text=="text" for c in types.findall(".//s:t",NS)))
            self.assertEqual(actual,r[1:])
        self.assertEqual(p.stdout,run("quality_xlsx.py",b).stdout)
    def test_example(self):self.check((root/"example.json").read_bytes(),1)
    def test_max(self):
        self.check(json.dumps({"pairs":[{"id":f"P{i}","left":{f"l{j}":None for j in range(128)},"right":{f"r{j}":0 for j in range(128)}} for i in range(64)]}).encode(),3)
    def test_refusals(self):
        for b in (b"{}",b'{"pairs":[{"id":"X","left":{"_x0041_":0},"right":{}}]}'):
            p=run("quality_xlsx.py",b);self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
