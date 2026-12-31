import csv,io,json,subprocess,sys,unittest
from pathlib import Path
root=Path(__file__).parent
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=10)
HEADER=["section","key","value","id","original_value","input_unit","normalized_value","round_input","allocated_units","rounded_value","independent_units","adjustment_units","exact_error_units"]
def un(v):
    assert v[:2] in ("s:","i:")
    return int(v[2:]) if v[:2]=="i:" else v[2:]
def parse(b):
    rows=list(csv.reader(io.StringIO(b.decode(),newline=""),strict=True))
    assert rows[0]==HEADER
    d={"normalized_rows":[],"rounding":{"rows":[]}}
    for row in rows[1:]:
        assert len(row)==13 and not any(x.startswith(("=","+","-","@")) for x in row)
        s,k,v,*rest=row
        if s in ("metadata","summary"):
            dest=d if s=="metadata" else d["rounding"]
            assert not any(rest) and k not in dest;dest[k]=un(v)
        elif s=="row":
            assert v=="" and un(k)==len(d["normalized_rows"])
            i,o,u,n,ri,a,rv,ind,adj,e=map(un,rest)
            d["normalized_rows"].append({"id":i,"original_value":o,"input_unit":u,"normalized_value":n})
            d["rounding"]["rows"].append({"id":i,"input":ri,"allocated_units":a,"rounded_value":rv,"independent_units":ind,"adjustment_units":adj,"exact_error_units":e})
        else:raise AssertionError(s)
    return d
class Tests(unittest.TestCase):
    def check(self,b):
        p=run("signed_csv.py",b);q=run("unit_round.py",b);self.assertEqual((p.returncode,q.returncode),(0,0),(p.stderr,q.stderr))
        self.assertEqual(parse(p.stdout),json.loads(q.stdout));self.assertEqual(p.stdout,run("signed_csv.py",b).stdout)
        self.assertTrue(p.stdout.endswith(b"\r\n"))
    def test_example(self):self.check((root/"example.json").read_bytes())
    def test_max(self):
        pairs=[("999999999.99999999","m"),("-999999999999.99999","mm")]*255+[("0.005","m"),("-4","mm")]
        self.check(json.dumps({"dimension":"length","scale":6,"mode":"half_even","rows":[{"id":f"R{i}","value":v,"unit":u} for i,(v,u) in enumerate(pairs)]}).encode())
    def test_invalid(self):
        for b in (b"{}",b" "*65537):
            p=run("signed_csv.py",b);self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
