"""Independent daily oracle for maximum-horizon fixed direct capacity adapter."""
from collections import Counter
from fractions import Fraction
import datetime as dt,hashlib,json,pathlib,subprocess,sys
candidate,original=map(pathlib.Path,sys.argv[1:3])
pins={"direct_adapters.py":"5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743","saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","saffron_coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","saffron_coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"}
refs={"capacity_worksheet.py":"3a8e4e21e283881f1ebef3f791f4b21019430b308847dab5b43fd706956e7bbb","compact_coverage.py":pins["saffron_compact_coverage.py"]}
def digest(b):return hashlib.sha256(b).hexdigest()
for path,ps in ((candidate,pins),(original,refs)):
    for n,h in ps.items():assert digest((path/n).read_bytes())==h
sys.path.insert(0,str(candidate.resolve()))
from direct_adapters import capacity_worksheet
def fixed(b):return subprocess.run([sys.executable,"-B",str(original/"capacity_worksheet.py")],input=b,capture_output=True,timeout=20)
start=dt.date(2020,2,29)
def day(i):return (start+dt.timedelta(days=i)).isoformat()
ids=[f"span-{i:02d}" for i in range(64)]
def fixture(spans):
    daily=[sorted(k for k,a,b in spans if a<=i<b) for i in range(3660)]
    hist=Counter(map(len,daily)); per=Counter(k for active in daily for k in active)
    cuts=sorted({0,3660}|{x for _,a,b in spans for x in (a,b)})
    seg=[{"start":day(a),"end":day(b),"days":b-a,"ids":daily[a]} for a,b in zip(cuts,cuts[1:])]
    covered=3660-hist[0];overlap=sum(v for k,v in hist.items() if k>1);assignment=sum(per.values())
    d={"schema":"saffron-date-coverage-v1","convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption","input_sha256":digest(json.dumps(spans).encode()),"days":3660,"covered_days":covered,"overlap_days":overlap,"uncovered_days":3660-covered,"segments":seg}
    expect={"horizon_days":3660,"covered_days":covered,"overlap_days":overlap,"uncovered_days":3660-covered,"assignment_days":assignment,"covered_fraction":str(Fraction(covered,3660)),"average_active_all":str(Fraction(assignment,3660)),"average_active_covered":str(Fraction(assignment,covered)) if covered else None,"peak_active":max(hist),"active_day_histogram":[{"active":k,"days":v} for k,v in sorted(hist.items()) if v],"per_id_days":[{"id":k,"days":v} for k,v in sorted(per.items())]}
    return json.dumps(d,sort_keys=True).encode(),expect,len(seg)
results=[]
for name,spans,pad in [("max_horizon_empty",[],False),("full_horizon_peak64",[(k,0,3660) for k in ids],False),("max_segments_and_horizon",[(k,2*i+1,2*i+2) for i,k in enumerate(ids)],False),("staggered_peak64_and_max_input",[(k,i+1,3660-i-1) for i,k in enumerate(ids)],True)]:
    raw,expect,n=fixture(spans)
    if pad:raw+=b" "*(1048576-len(raw))
    result=capacity_worksheet(raw);p=fixed(raw)
    assert p.returncode==0 and json.loads(p.stdout)==result,p.stderr
    assert result["receipt_sha256"]==digest(raw)
    assert all(result[k]==v for k,v in expect.items())
    results.append({"case":name,"segments":n,"input_bytes":len(raw),"input_sha256":digest(raw),"output_sha256":digest(json.dumps(result,sort_keys=True).encode()),"oracle":expect,"exact_reference":True})
raw,_,_=fixture([])
d=json.loads(raw);d["days"]=3659
for name,b in [("wrong_horizon",json.dumps(d).encode()),("one_byte_over",raw+b" "*(1048577-len(raw)))]:
    p=fixed(b);assert p.returncode==2 and p.stdout==b"",p.stderr
    try:capacity_worksheet(b)
    except ValueError as exc:results.append({"case":name,"input_sha256":digest(b),"matched_refusal":str(exc)})
    else:raise AssertionError("accepted invalid input")
print(json.dumps({"grade":"actual isolated fixed direct source only; no gateway, installed host or deployment","candidate_head":"3baa01d0941bce88925e9f6248af7e661cd194eb","reference_head":"35854ccb91b52f17de057d15e2d43975b4a7aab9","pins":pins,"reference_pins":refs,"python":sys.version.split()[0],"results":results},sort_keys=True,indent=2))
