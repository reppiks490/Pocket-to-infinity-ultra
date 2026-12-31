"""Independent direct-adapter rational boundary qualification; exact reviewed fixed sources."""
import hashlib,json,pathlib,sys,subprocess
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]).resolve();reference=pathlib.Path(sys.argv[2]).resolve()
def sha(b):return hashlib.sha256(b).hexdigest()
pins={"direct_adapters.py":"5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743","saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4","saffron_coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","saffron_coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
for n,h in pins.items():assert sha((root/n).read_bytes())==h
assert sha((reference/"rational_influence.py").read_bytes())=="d9cdc2b3f654e09e6abd1753f39cc8898a66e3b377b796a09e5c5930121e1178"
assert sha((reference/"saffron_weighted_influence.py").read_bytes())==pins["saffron_weighted_influence.py"]
sys.path.insert(0,str(root))
from direct_adapters import rational_influence
D=999999999999999999
def encode(xs):return json.dumps({"observations":[{"id":f"id-{i:02}","value":v,"weight":w} for i,(v,w) in enumerate(xs)]},sort_keys=True).encode()
cases=[("max-common-denominator",[(f"1/{D}",f"1/{D}"),(f"-1/{D}",f"2/{D}")],True),("single-positive-zero-weights",[("3/7","1/3"),("99","0"),("-9","0")],True),("signed-cancellation",[(str(D),"1"),(str(-D),"1"),("1","1")],True),("64 near-cap fractions",[(f"{(-1)**i}/{D}",f"{i+1}/{D}") for i in range(64)],True),("lcm overflow-value",[(f"1/{D}","1"),(f"1/{D-1}","1")],False),("scaled-value-overflow",[(str(D),"1"),("1/2","1")],False),("lcm overflow-weight",[("1",f"1/{D}"),("2",f"1/{D-1}")],False),("all-zero weights",[("1","0"),("2","0")],False)]
rows=[]
for name,xs,ok in cases:
 raw=encode(xs);p=subprocess.run([sys.executable,"-B",str(reference/"rational_influence.py")],input=raw,capture_output=True)
 try:d=rational_influence(raw)
 except (ValueError,UnicodeError,RecursionError,ZeroDivisionError):d=None
 assert (d is not None)==ok and (p.returncode==0)==ok,name
 if ok:
  assert d==json.loads(p.stdout),name
  vv=[(F(v),F(w)) for v,w in xs];t=sum(w for v,w in vv);mu=sum(v*w for v,w in vv)/t
  assert F(d["weighted_mean"])==mu and F(d["effective_sample_size"])==t*t/sum(w*w for v,w in vv)
  for i,z in enumerate(d["observations"]):
   v,w=vv[i];other=[(x,y) for k,(x,y) in enumerate(vv) if k!=i];ot=sum(y for x,y in other)
   assert z["leave_one_out_mean"]==(str(sum(x*y for x,y in other)/ot) if ot else None)
  rows.append({"case":name,"input_sha256":sha(raw),"exact_original":True,"mean":str(mu),"ess":d["effective_sample_size"]})
 else:
  assert p.returncode==2,name;rows.append({"case":name,"input_sha256":sha(raw),"matched_refusal":True})
assert rows[0]["mean"] != "0"
print(json.dumps({"grade":"actual isolated direct function and fixed original CLI with exact dependencies; no gateway registration or installed host","candidate":"3baa01d0941bce88925e9f6248af7e661cd194eb","reference":"c3b97901130e251f37e6b145f0eac080a11393c5","pins":pins,"python":sys.version.split()[0],"cases":rows},sort_keys=True,indent=2))
