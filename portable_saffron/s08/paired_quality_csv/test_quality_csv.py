import csv,hashlib,io,json,subprocess,sys,unittest
from pathlib import Path
root=Path(__file__).parent
cats=("absent","null","blank","zero","boolean","integer","text");statuses=("agreed","conflict","left_only","right_only","both_absent")
HEADER=["section","key","value"]+[s+"_"+k for s in ("left","right") for k in cats]+["status_"+k for k in statuses]+["both_present","both_nonblank_nonnull","agreement_fraction"]
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
def un(v):
    assert v[:2] in ("i:","s:","n:")
    return int(v[2:]) if v[:2]=="i:" else None if v=="n:" else v[2:]
def parse(raw):
    rows=list(csv.reader(io.StringIO(raw.decode(),newline=""),strict=True));assert rows[0]==HEADER
    d={"fields":[]}
    for row in rows[1:]:
        assert len(row)==len(HEADER) and not any(x.startswith(("=","+","-","@")) for x in row)
        s,k,v,*rest=row
        if s=="metadata":assert not any(rest) and k not in d;d[k]=un(v)
        elif s=="field":
            assert not v;x=list(map(un,rest));d["fields"].append({"field":un(k),"left":dict(zip(cats,x[:7])),"right":dict(zip(cats,x[7:14])),"statuses":dict(zip(statuses,x[14:19])),"both_present":x[19],"both_nonblank_nonnull":x[20],"agreement_fraction":x[21]})
        else:raise AssertionError(s)
    return d
class Tests(unittest.TestCase):
    def check(self,raw):
        p=run("quality_csv.py",raw);q=run("pair_quality.py",raw);self.assertEqual((p.returncode,q.returncode),(0,0),(p.stderr,q.stderr))
        d=json.loads(q.stdout);details=d.pop("pair_receipts");d["pair_receipts_sha256"]=hashlib.sha256(json.dumps(details,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.assertEqual(parse(p.stdout),d);self.assertEqual(p.stdout,run("quality_csv.py",raw).stdout)
    def test_example(self):self.check((root/"example.json").read_bytes())
    def test_escaped_labels(self):
        self.check(json.dumps({"pairs":[{"id":"P1","left":{'=label,"é"\r\n🟦':None,"empty":0},"right":{'=label,"é"\r\n🟦':"","empty":False}}]}).encode())
    def test_max_and_empty(self):
        self.check(json.dumps({"pairs":[{"id":f"P{i}","left":{f"l{j}":None for j in range(128)},"right":{f"r{j}":0 for j in range(128)}} for i in range(64)]}).encode())
        self.check(b'{"pairs":[{"id":"X","left":{},"right":{}}]}')
    def test_invalid(self):
        p=run("quality_csv.py",b"{}");self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
