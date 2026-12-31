import csv,io,json,subprocess,sys,unittest
from pathlib import Path
root=Path(__file__).parent
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=5)
def decode(v):return int(v[2:]) if v.startswith("i:") else v[2:]
class Tests(unittest.TestCase):
    def check(self,b):
        p=run("unit_csv.py",b);q=run("unit_trim.py",b)
        self.assertEqual((p.returncode,q.returncode),(0,0),(p.stderr,q.stderr))
        data=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True))
        self.assertEqual(data[0],["section","key","value","input_unit","normalized_value","weight","retained_weight"])
        r={"normalized_observations":[],"worksheet":{"bins":[]}}
        for section,key,v,u,n,w,k in data[1:]:
            self.assertFalse(any(x.startswith(("=","+","-","@")) for x in (section,key,v,u,n,w,k)))
            if section in ("metadata","worksheet"):
                dest=r if section=="metadata" else r["worksheet"]
                self.assertNotIn(key,dest);dest[key]=decode(v)
            elif section=="observation":
                self.assertEqual(decode(key),len(r["normalized_observations"]))
                r["normalized_observations"].append({"input_value":decode(v),"input_unit":decode(u),"normalized_value":decode(n),"weight":decode(w)})
            elif section=="bin":
                r["worksheet"]["bins"].append({"value":decode(key),"weight":decode(w),"retained_weight":decode(k)})
            else:self.fail("unknown section")
        self.assertEqual(r,json.loads(q.stdout))
    def test_example(self):self.check((root/"example.json").read_bytes())
    def test_max_and_signed(self):
        self.check(json.dumps({"dimension":"temperature_difference","output_unit":"F","trim_each_tail":"1/7","observations":[{"value":str(i-32),"unit":"C","weight":"1/2"} for i in range(64)]}).encode())
    def test_refusal(self):
        p=run("unit_csv.py",b"{}");self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
