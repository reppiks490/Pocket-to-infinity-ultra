"""Independent pooled agreement and equal-field contrast; no imputation or inference."""
import hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]);pins={"pair_quality.py":"5241e2255797d77e71837ff9759bbb92b33b24762ef420776570c07213f8514d","literal_record_reconcile.py":"08e4c424b204e9cc8ed5d2dec7b703b62d16b35f763e0db35bb1158ad49b4828"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def pair(i,l,r):return {"id":f"P{i}","left":l,"right":r}
results=[]
for name,match,rare in [("sparse_perfect_dense_low",1,True),("sparse_zero_dense_high",63,False)]:
    ps=[]
    for i in range(64):
        l={"dense":i,"null":None,"blank":"","one_side":0};r={"dense":i if i<match else -1,"null":None,"blank":""}
        if i==0:l["rare"]=False;r["rare"]=False if rare else 0
        ps.append(pair(i,l,r))
    raw=json.dumps({"pairs":ps},sort_keys=True,separators=(",",":")).encode()
    p=subprocess.run([sys.executable,"-B",str(root/"pair_quality.py")],input=raw,capture_output=True,timeout=15);assert p.returncode==0,p.stderr
    d=json.loads(p.stdout);f={x["field"]:x for x in d["fields"]}
    assert f["dense"]["both_present"]==64 and F(f["dense"]["agreement_fraction"])==F(match,64)
    assert f["rare"]["both_present"]==1 and F(f["rare"]["agreement_fraction"])==int(rare)
    assert f["one_side"]["both_present"]==0 and f["one_side"]["agreement_fraction"] is None
    for k in ("null","blank"):
        assert f[k]["both_present"]==64 and f[k]["both_nonblank_nonnull"]==0 and f[k]["agreement_fraction"]=="1"
    # Do not pool fields with a different purpose without specifying the scope.
    chosen=[f["dense"],f["rare"]]
    pooled=F(sum(x["statuses"]["agreed"] for x in chosen),sum(x["both_present"] for x in chosen))
    weighted=sum(F(x["agreement_fraction"])*x["both_present"] for x in chosen)/65
    naive=sum(F(x["agreement_fraction"]) for x in chosen)/2
    assert pooled==weighted==F(match+int(rare),65) and pooled!=naive
    results.append({"case":name,"input_sha256":sha(raw),"output_sha256":sha(p.stdout),"dense_denominator":64,"rare_denominator":1,"pooled_literal_agreement":str(pooled),"equal_field_mean":str(naive),"absent_denominator_null":True,"explicit_null_blank_both_present_but_unobserved":True})
print(json.dumps({"scope":"actual isolated exact descriptive agreement denominators; not predictive or inferred truth","source_ref":"e67d4e31221eb03c34a479ee9eb1e4bcc370cbcd","pins":pins,"results":results,"python":sys.version.split()[0]},sort_keys=True,indent=2))
