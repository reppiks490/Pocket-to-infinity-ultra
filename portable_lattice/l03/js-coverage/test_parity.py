import datetime as dt,json,random,subprocess,sys,unittest
from pathlib import Path
HERE=Path("portable_lattice/l03/js-coverage")
NODE=["node",str(HERE/"cli.mjs")]
PY=[sys.executable,"-m","portable_lattice.l03.multi.multi_coverage"]
def invoke(argv,raw):return subprocess.run(argv,input=raw,capture_output=True)
def project(r):
    r=dict(r);r.pop("reviewed_l03_sha256");r.pop("parent_zip_sha256")
    r["schema"]="pocket-lattice-l03-js-math-v1"
    r["sources"]=[{"source_id":s["source_id"],"receipt":s["receipt"]} for s in r["sources"]]
    return r
def stamp(x):return x.isoformat(timespec="seconds")+"Z"
def req(start,length,step,lists):
    return {"start":stamp(start),"end":stamp(start+dt.timedelta(seconds=length)),"step_seconds":step,
            "sources":[{"source_id":name,"observations":[stamp(start+dt.timedelta(seconds=x)) for x in obs]} for name,obs in lists]}
def fixture():
    return req(dt.datetime(2024,2,29,23,59,30),65,10,[("B",[0,10,10,11,30,65]),("A",[-1,10,30,60])])
class ParityTests(unittest.TestCase):
    def paired(self,x):
        raw=json.dumps(x,ensure_ascii=True,separators=(",",":")).encode()
        a=invoke(NODE,raw);b=invoke(PY,raw)
        self.assertEqual(a.returncode,0,a.stderr.decode(errors="replace"));self.assertEqual(b.returncode,0,b.stderr.decode(errors="replace"))
        self.assertEqual(json.loads(a.stdout),project(json.loads(b.stdout)))
        return json.loads(a.stdout)
    def test_100_generated_pairs(self):
        rng=random.Random(20261231)
        base=dt.datetime(1999,12,31,23,59,0)
        for i in range(100):
            length=rng.randrange(0,101);step=rng.randrange(1,18)
            start=base+dt.timedelta(days=i*367,seconds=rng.randrange(0,60))
            streams=[(f"S{j}",[rng.randrange(-10,length+11) for _ in range(rng.randrange(0,21))]) for j in range(rng.randrange(1,5))]
            with self.subTest(i=i):self.paired(req(start,length,step,streams))
    def test_boundary_pairs(self):
        for start,length,step,streams in [
          (dt.datetime(1,1,1),2,1,[("a",[0,1,2])]),
          (dt.datetime(99,12,31,23,59,58),4,1,[("a",[0,2,3])]),
          (dt.datetime(100,2,28,23,59,58),4,1,[("a",[0,1,3])]),
          (dt.datetime(400,2,29,23,59,58),5,2,[("1",[0,2,4]),("2",[1,2])]),
          (dt.datetime(1900,2,28,23,59,58),5,2,[("a",[0,2,4])]),
          (dt.datetime(2000,2,29,23,59,58),5,2,[("a",[-1,0,3,5])]),
          (dt.datetime(9999,12,31,23,59,54),5,2,[("a",[0,1,4,5])]),
          (dt.datetime(2026,1,1),0,1,[("a",[0,-1]),("b",[])]),
          (dt.datetime(2026,1,1),11,10,[("\ue000",[0]),("😀",[10]),("a",[0,0])]),
          (dt.datetime(2026,1,1),10000,1,[("a",[0,9999,10000])])]:
            self.paired(req(start,length,step,streams))
    def test_fixture_and_determinism(self):
        r=self.paired(fixture());self.assertEqual(r["counts"],dict(expected=7,union=4,common=2,uncovered=3))
        raw=json.dumps(fixture()).encode();self.assertEqual(invoke(NODE,raw).stdout,invoke(NODE,raw).stdout)
    def test_strict_invalids(self):
        bad=[]
        for field,value in [("start","0000-01-01T00:00:00Z"),("start","1900-02-29T00:00:00Z"),("start","2024-04-31T00:00:00Z"),("start","2024-01-01T24:00:00Z"),("start","2024-01-01T00:00:60Z"),("step_seconds",True),("step_seconds",0),("sources",[])]:
            x=fixture();x[field]=value;bad.append(json.dumps(x).encode())
        x=fixture();x["sources"].append(x["sources"][0]);bad.append(json.dumps(x).encode())
        x=fixture();x["sources"][0]["source_id"]="\ud800";bad.append(json.dumps(x).encode())
        x=fixture();x["sources"][0]["observations"]=["2024-02-30T00:00:00Z"];bad.append(json.dumps(x).encode())
        bad.extend([b'{"a":1,"a":2}',b'\xff',b'{"step_seconds":1.0}',b'{"x":NaN}',b'x'*1048577])
        for raw in bad:
            for cmd in (NODE,PY):
                self.assertEqual(invoke(cmd,raw).returncode,2)
    def test_bounds(self):
        x=req(dt.datetime(2026,1,1),10001,1,[("a",[])])
        for cmd in (NODE,PY):self.assertEqual(invoke(cmd,json.dumps(x).encode()).returncode,2)
        x=fixture();x["sources"]=[{"source_id":str(i),"observations":[]} for i in range(17)]
        for cmd in (NODE,PY):self.assertEqual(invoke(cmd,json.dumps(x).encode()).returncode,2)
    def test_core_import_no_node_specific_dependency(self):
        r=subprocess.run(["node","--input-type=module","-e","import {audit} from './portable_lattice/l03/js-coverage/grid.mjs'; const r=audit(JSON.parse(process.argv[1])); console.log(JSON.stringify(r.counts));",json.dumps(fixture())],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode(errors="replace"));self.assertEqual(json.loads(r.stdout)["expected"],7)
if __name__=="__main__":unittest.main()

