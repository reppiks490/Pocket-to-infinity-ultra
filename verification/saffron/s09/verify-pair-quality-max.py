"""Independent maximum-size paired quality count and original-record reconstruction."""
import hashlib,json,pathlib,subprocess,sys
from fractions import Fraction
root=pathlib.Path(sys.argv[1]);pins={"pair_quality.py":"5241e2255797d77e71837ff9759bbb92b33b24762ef420776570c07213f8514d","literal_record_reconcile.py":"08e4c424b204e9cc8ed5d2dec7b703b62d16b35f763e0db35bb1158ad49b4828"}
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
keys=["é","e\u0301","🟦"]+[f"F{i:03d}" for i in range(253)]
vs=[None,False,True,0,1,-1,"","0","é","e\u0301"," "]
ps=[]
for i in range(64):
    l={keys[(j+4*i)%256]:vs[(i+j)%len(vs)] for j in range(128)}
    r={keys[(j+4*i+64)%256]:vs[(2*i+j)%len(vs)] for j in range(128)}
    ps.append({"id":f"P{i:02d}","left":l,"right":r})
raw=canonical({"pairs":ps});assert len(raw)<=262144
p=subprocess.run([sys.executable,"-B",str(root/"pair_quality.py")],input=raw,capture_output=True,timeout=20);assert p.returncode==0,p.stderr[-500:]
d=json.loads(p.stdout);assert d["field_count"]==256 and d["pair_count"]==64 and d["input_sha256"]==sha(raw)
missing=object()
def category(x):
    if x is missing:return "absent"
    if x is None:return "null"
    if isinstance(x,bool):return "boolean"
    if isinstance(x,int):return "zero" if x==0 else "integer"
    return "blank" if x=="" else "text"
cats=("absent","null","blank","zero","boolean","integer","text");states=("agreed","conflict","left_only","right_only","both_absent")
expected=[]
for k in sorted(keys):
    a=[p["left"].get(k,missing) for p in ps];b=[p["right"].get(k,missing) for p in ps]
    pairs=list(zip(a,b))
    lp=[category(x) for x in a];rp=[category(y) for y in b]
    status=[]
    for x,y in pairs:
        if x is missing and y is missing:status.append("both_absent")
        elif x is missing:status.append("right_only")
        elif y is missing:status.append("left_only")
        else:status.append("agreed" if canonical(x)==canonical(y) else "conflict")
    n=status.count("agreed")+status.count("conflict")
    expected.append({"field":k,"left":{x:lp.count(x) for x in cats},"right":{x:rp.count(x) for x in cats},"statuses":{x:status.count(x) for x in states},"both_present":n,"both_nonblank_nonnull":sum(x not in ("absent","null","blank") and y not in ("absent","null","blank") for x,y in zip(lp,rp)),"agreement_fraction":str(Fraction(status.count("agreed"),n)) if n else None})
assert d["fields"]==expected
for orig,out in zip(ps,d["pair_receipts"]):
    assert orig["id"]==out["id"];t=out["receipt"]
    for side in ("left","right"):
        reconstructed={x["field"]:x[side]["value"] for x in t["fields"] if x[side]["present"]}
        assert canonical(reconstructed)==canonical(orig[side]) and t[side+"_sha256"]==sha(canonical(orig[side]))
bad=json.loads(json.dumps(expected));bad[0]["left"]["absent"]+=1;assert bad!=d["fields"]
print(json.dumps({"scope":"actual isolated synthetic max paired record summary and literal reconstruction; no source truth/host","source_ref":"e67d4e31221eb03c34a479ee9eb1e4bcc370cbcd","source_pins":pins,"pairs":64,"union_fields":256,"pair_field_slots":64*256,"side_category_slots":2*64*256,"summary_fields":256,"input_bytes":len(raw),"input_sha256":sha(raw),"output_bytes":len(p.stdout),"output_sha256":sha(p.stdout),"exact_pair_reconstructions":64,"changed_count_detected":True,"python":sys.version.split()[0]},sort_keys=True,indent=2))
