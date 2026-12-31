import json,random,subprocess,sys,unittest,itertools
from fractions import Fraction
from pathlib import Path
HERE=Path("portable_lattice/l18/js-intervals");NODE=["node",str(HERE/"cli.mjs")];PY=[sys.executable,"-m","portable_lattice.l18.intervals.bounds_audit"]
def c(s,lo,hi,rev="r",unit="mm",m="demo",start="2026-01-01T00:00:00Z",end="2026-01-01T00:01:00Z"):
    return dict(source_id=s,lower=lo,upper=hi,revision_id=rev,unit=unit,measurement_id=m,window_start=start,window_end=end)
def fixture():return {"claims":[c("A","0","2"),c("B","1","3"),c("C","1.00","2.0"),c("C","1","2"),c("D","-1","2",unit="cm")]}
def project(r):
    r=dict(r);r.pop("endpoint_validation");r.pop("request_sha256");r["schema"]="pocket-lattice-l18-js-closed-bounds-math-v1";return r
def invoke(argv,raw):return subprocess.run(argv,input=raw,capture_output=True)
def dec(n):return ("-" if n<0 else "")+str(abs(n)//10)+"."+str(abs(n)%10)
class Tests(unittest.TestCase):
    def paired(self,x):
        raw=json.dumps(x,ensure_ascii=True,separators=(",",":")).encode()
        a=invoke(NODE,raw);b=invoke(PY,raw)
        self.assertEqual(a.returncode,0,a.stderr.decode(errors="replace"));self.assertEqual(b.returncode,0,b.stderr.decode(errors="replace"))
        r=json.loads(a.stdout);self.assertEqual(r,project(json.loads(b.stdout)))
        for g in r["groups"]:
            if not g["qualified"]:continue
            source={v["source_id"]:(Fraction(v["lower"]),Fraction(v["upper"])) for v in x["claims"] if all(v[k]==g[k] for k in ("measurement_id","window_start","window_end","unit"))}
            lo=max(v[0] for v in source.values());hi=min(v[1] for v in source.values())
            self.assertEqual(Fraction(g["gap"]),max(Fraction(0),lo-hi))
            self.assertEqual(g["max_lower_sources"],sorted(k for k,v in source.items() if v[0]==lo))
            self.assertEqual(g["min_upper_sources"],sorted(k for k,v in source.items() if v[1]==hi))
            if lo<=hi:self.assertEqual((Fraction(g["intersection"]["lower"]),Fraction(g["intersection"]["upper"])),(lo,hi))
            else:self.assertIsNone(g["intersection"])
            counts=dict(total=0,overlap=0,touching=0,disjoint=0)
            for (a,b),(c,d) in itertools.combinations(source.values(),2):
                l=max(a,c);h=min(b,d);counts["total"]+=1;counts["overlap" if l<h else "touching" if l==h else "disjoint"]+=1
            self.assertEqual(g["pair_counts"],counts)
        return r
    def test_100_generated_pairs(self):
        rng=random.Random(1818)
        for i in range(100):
            rows=[]
            for j in range(rng.randrange(2,12)):
                lo=rng.randrange(-100,100);hi=rng.randrange(lo,101);rows.append(c(str(j),dec(lo),dec(hi)))
            if i%5==0:rows.append(rows[0].copy())
            if i%7==0:rows+=[c("0","0","1",rev="other")]
            if i%11==0:rows+=[dict(rows[0],unit="cm")]
            rng.shuffle(rows)
            with self.subTest(i=i):self.paired({"claims":rows})
    def test_boundary_pairs(self):
        n="9"*32+"."+"9"*32
        for claims in [[],[c("A","0","0")],[c("A","0","1"),c("B","1","2")],[c("A","-0.000","+0"),c("B","0.0","0.00")],
          [c("A","-"+n,"-"+n),c("B",n,n)],[c("A","+0000.1","001.000"),c("B","0.1","1")],
          [c("😀","0","1"),c("\ue000","0","1"),c("e\u0301","0","1")],
          [c("A","0","1",start="0001-01-01T00:00:00Z",end="0001-01-01T00:00:01Z")],
          [c("A","0","1",start="0400-02-29T00:00:00Z",end="0400-03-01T00:00:00Z")],
          [c("A","0","1",start="9999-12-31T23:59:58Z",end="9999-12-31T23:59:59Z")]]:
            self.paired({"claims":claims})
    def test_fixture_and_determinism(self):
        x=fixture();r=self.paired(x);self.assertEqual(r["counts"]["duplicate_extra_rows"],1)
        self.assertEqual(r["counts"]["qualified_groups"],1)
        raw=json.dumps(x).encode();self.assertEqual(invoke(NODE,raw).stdout,invoke(NODE,raw).stdout)
    def test_refusals(self):
        rows=[[c("A","2","1")],[c("A","NaN","1")],[c("A","1e0","2")],[c("A",1,"2")],
              [c("A","0","1",start="1900-02-29T00:00:00Z")],[c("A","0","1",start="0000-01-01T00:00:00Z")],
              [c("A","0","1",end="2026-01-01T00:00:00Z")],[c("A","0","1",start="2026-01-01T24:00:00Z")],
              [c("\ud800","0","1")],[c("A","0."+"0"*33,"1")],[c("A","0","1")]*2001]
        raws=[json.dumps({"claims":x}).encode() for x in rows]+[b'{"claims":[],"claims":[]}',b'\xff',b'{"claims":NaN}',b'x'*2097153,b'{"claims":'+b'['*20+b']'*20+b'}',b'{"claims":[{"source_id":"a","source_id":"b"}]}']
        for raw in raws:
            for cmd in (NODE,PY):self.assertEqual(invoke(cmd,raw).returncode,2)
    def test_core_import(self):
        r=subprocess.run(["node","--input-type=module","-e","import {audit} from './portable_lattice/l18/js-intervals/closed_bounds.mjs';console.log(JSON.stringify(audit(JSON.parse(process.argv[1])).counts));",json.dumps(fixture())],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode(errors="replace"));self.assertEqual(json.loads(r.stdout)["input_claims"],5)
if __name__=="__main__":unittest.main()

