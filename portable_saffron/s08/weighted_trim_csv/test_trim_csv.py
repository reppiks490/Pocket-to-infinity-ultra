import csv,io,json,subprocess,sys,unittest
from pathlib import Path
from fractions import Fraction
root=Path(__file__).parent
def run(n,b):
    return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=5)
class Tests(unittest.TestCase):
    def test_example(self):
        raw=(root/"example.json").read_bytes();p=run("trim_csv.py",raw)
        self.assertEqual(p.returncode,0,p.stderr)
        rows=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True))
        self.assertEqual(rows[0],["kind","key","value","weight","retained_weight"])
        self.assertEqual(rows[-3:],[["bin","s:0","","r:1","r:0"],["bin","s:10","","r:2","r:2"],["bin","s:100","","r:1","r:0"]])
    def test_roundtrip_full_typed(self):
        for values in [[("-1/3","1/2"),("1/3","1/2")],[(str(i),"1") for i in range(64)], [("7","1"),("99","0")]]:
            raw=json.dumps({"trim_each_tail":"1/4","observations":[{"value":v,"weight":w} for v,w in values]}).encode()
            p=run("trim_csv.py",raw);ref=run("weighted_trim.py",raw);self.assertEqual((p.returncode,ref.returncode),(0,0))
            rows=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True))
            out={"bins":[]}
            for kind,key,value,weight,kept in rows[1:]:
                if kind=="field":
                    out[key]=int(value[2:]) if value.startswith("i:") else value[2:]
                else:out["bins"].append({"value":key[2:],"weight":weight[2:],"retained_weight":kept[2:]})
                self.assertFalse(any(x.startswith(("=","+","-","@")) for x in (kind,key,value,weight,kept)))
            self.assertEqual(out,json.loads(ref.stdout))
    def test_invalid_input(self):
        p=run("trim_csv.py",b"{}");self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
