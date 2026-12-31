"""Exact review harness: caller provides three previously reviewed source directories.
This verification harness launches only fixed project-owned reference CLIs; adapter code itself never does.
"""
from collections import Counter
from datetime import date,timedelta
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,random,subprocess,sys
from direct_adapters import rational_influence,capacity_worksheet,coverage_roundtrip_csv
def sha(b):return hashlib.sha256(b).hexdigest()
PINS={"saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4","saffron_coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","saffron_coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
for n,h in PINS.items():assert sha(Path(__file__).with_name(n).read_bytes())==h
roots=[Path(x).resolve() for x in sys.argv[1:4]]
assert len(roots)==3
# Exact reference source blob SHA1s, including every fixed sibling invoked by a reference CLI.
BLOBS=[{"capacity_worksheet.py":"4784e7621596fde53d7e30221727acd42c755df3","compact_coverage.py":"cae5c91322cc5b1e3ed52238384cb7dfb33bfb5f"},
{"rational_influence.py":"947efbc49c9f3449eb4c8019c384d1dde77f2a33","saffron_weighted_influence.py":"8964c486c4da9bdc5015f5b85be2d596e0bfc8b1"},
{"roundtrip_csv.py":"5e3253249419971b790fb8666511de0e6d77578e","compact_coverage.py":"cae5c91322cc5b1e3ed52238384cb7dfb33bfb5f","coverage_csv.py":"3ed8a7587fe9135dd42e2a2cda179057f7352ec4","coverage_import.py":"bedfe1fa4381b5607111b8d3ccb6cbd93ed3e510"}]
for root,files in zip(roots,BLOBS):
 for n,h in files.items():
  p=root/n;assert not p.is_symlink();b=p.read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==h
def oracle(root,name,raw):return subprocess.run([sys.executable,"-I","-B",str(root/name)],input=raw,capture_output=True,timeout=10)
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
def check(fn,root,name,raw,binary=False):
 r=oracle(root,name,raw);assert r.returncode==0,r.stderr
 actual=fn(raw);assert actual==(r.stdout if binary else json.loads(r.stdout));return actual
def refuses(fn,root,name,raw):
 r=oracle(root,name,raw);assert r.returncode==2
 try:fn(raw)
 except (ValueError,UnicodeError,RecursionError,OverflowError):return
 raise AssertionError("direct adapter accepted invalid input")
rng=random.Random(731);rational=capacity=csv_cases=refusals=0
for t in range(32):
 n=64 if t==31 else rng.randint(2,48)
 rows=[{"id":f"α{i:02d}","value":f"{rng.randint(-20,20)}/{rng.choice([2,3,5,7,18])}","weight":f"{rng.randint(0,9)}/{rng.choice([2,3,5,7])}"} for i in range(n)]
 rows[0]["weight"]="1/3";raw=enc({"observations":rows});d=check(rational_influence,roots[1],"rational_influence.py",raw);rational+=1
 xs=[(F(r["value"]),F(r["weight"])) for r in rows];total=sum(w for v,w in xs);mean=sum(v*w for v,w in xs)/total
 assert F(d["weighted_mean"])==mean and F(d["effective_sample_size"])==total*total/sum(w*w for v,w in xs)
 for i,r in enumerate(d["observations"]):
  v,w=xs[i];rem=total-w
  assert r["leave_one_out_mean"]==(str((mean*total-v*w)/rem) if rem else None)
def coverage(seq):
 start=date(2024,1,1);day=lambda i:(start+timedelta(days=i)).isoformat()
 segments=[]
 for i,ids in enumerate(seq):
  if segments and segments[-1]["ids"]==ids:segments[-1]["end"]=day(i+1);segments[-1]["days"]+=1
  else:segments.append({"start":day(i),"end":day(i+1),"days":1,"ids":ids})
 cov=sum(bool(x) for x in seq);ov=sum(len(x)>1 for x in seq)
 return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":len(seq),"covered_days":cov,"overlap_days":ov,"uncovered_days":len(seq)-cov,"segments":segments,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
for t in range(32):
 n=rng.randint(1,64);h=rng.randint(1,100);spans=[(f"項目{i:02d}",rng.randrange(h),0) for i in range(n)];spans=[(k,a,rng.randrange(a+1,h+1)) for k,a,b in spans]
 seq=[sorted(k for k,a,b in spans if a<=i<b) for i in range(h)];raw=enc(coverage(seq));d=check(capacity_worksheet,roots[0],"capacity_worksheet.py",raw);capacity+=1
 ass=sum(map(len,seq));hist=Counter(map(len,seq));per=Counter(k for row in seq for k in row)
 assert d["assignment_days"]==ass and d["active_day_histogram"]==[{"active":k,"days":v} for k,v in sorted(hist.items())]
 assert d["per_id_days"]==[{"id":k,"days":v} for k,v in sorted(per.items())] and F(d["average_active_all"])==F(ass,h)
 check(coverage_roundtrip_csv,roots[2],"roundtrip_csv.py",raw,True);csv_cases+=1
# Exact Unicode near-cap case; source uses pretty ASCII JSON, within the direct source envelope.
def fixture(k):
 ids=[f"id{i:02d}"+"🙂"*k for i in range(24)]
 return coverage([[x for j,x in enumerate(ids) if j<=i<j+24] for i in range(48)])
raw=json.dumps(fixture(109),ensure_ascii=True,indent=2,sort_keys=True).encode();assert len(check(coverage_roundtrip_csv,roots[2],"roundtrip_csv.py",raw,True))==260883;csv_cases+=1
for k in [110,111]:
 raw=json.dumps(fixture(k),ensure_ascii=True,indent=2,sort_keys=True).encode();refuses(coverage_roundtrip_csv,roots[2],"roundtrip_csv.py",raw);refusals+=1
for v in ["1/0","1e4","1/-1"]:
 raw=enc({"observations":[{"id":"a","value":v,"weight":"1"}]});refuses(rational_influence,roots[1],"rational_influence.py",raw);refusals+=1
for fn,root,name in [(capacity_worksheet,roots[0],"capacity_worksheet.py"),(coverage_roundtrip_csv,roots[2],"roundtrip_csv.py")]:
 for req in [dict(coverage([["α"],[],["α"]])),dict(coverage([["α"]]),days=True),dict(coverage([["α"]]),covered_days=0)]:
  refuses(fn,root,name,enc(req));refusals+=1
print(json.dumps({"exact_rational_cases":rational,"exact_capacity_cases":capacity,"exact_csv_cases":csv_cases,"matched_refusals":refusals,"seed":731,"scope":"Candidate direct in-process methods; no gateway registration, publication or installed host."}))
