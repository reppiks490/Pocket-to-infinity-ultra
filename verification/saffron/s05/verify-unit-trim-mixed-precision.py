"""Exact high-denominator mixed-unit normalization and full receipt composition."""
import hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]);pins={"unit_trim.py":"c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe","weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
expected=[F((-1)**i*(i+1),99999999977-2*i) for i in range(64)]
weights=[F(i+1,999999999937-2*i) for i in range(64)]
rows=[{"value":str(v*F(9,5) if i%3==1 else v),"unit":("C","F","K")[i%3],"weight":str(w)} for i,(v,w) in enumerate(zip(expected,weights))]
results=[]
for name,trim,pad in [("mixed_precision64","1/7",False),("near_half","499999999998/999999999999",False),("max_input","1/7",True)]:
    raw=json.dumps({"dimension":"temperature_difference","output_unit":"C","trim_each_tail":trim,"observations":rows},sort_keys=True).encode()
    if pad:raw+=b" "*(65536-len(raw))
    core_raw=json.dumps({"trim_each_tail":trim,"observations":[{"value":str(v),"weight":str(w)} for v,w in zip(expected,weights)]},sort_keys=True,separators=(",",":")).encode()
    p=run("unit_trim.py",raw);q=run("weighted_trim.py",core_raw);assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    a=json.loads(p.stdout);b=json.loads(q.stdout)
    assert a["worksheet"]==b and a["normalized_input_sha256"]==sha(core_raw) and a["input_sha256"]==sha(raw)
    for x,v,w in zip(a["normalized_observations"],expected,weights):assert F(x["normalized_value"])==v and F(x["weight"])==w
    assert F(b["mean"])==sum(v*w for v,w in zip(expected,weights))/sum(weights)
    results.append({"case":name,"input_sha256":sha(raw),"input_bytes":len(raw),"normalized_sha256":sha(core_raw),"output_sha256":sha(p.stdout),"output_bytes":len(p.stdout),"rows":64,"mean_chars":len(b["mean"]),"trimmed_chars":len(b["trimmed_mean"]),"exact_core_receipt":True})
p=run("unit_trim.py",raw+b" ");assert p.returncode==2 and p.stdout==b""
print(json.dumps({"scope":"actual isolated source, independent exact normalized values/weighted mean; no host or deployment","source_ref":"bb72985d8ea66a27f12a4560dae992ac181507bb","pins":pins,"results":results,"refusal":p.stderr.decode().strip(),"python":sys.version.split()[0]},sort_keys=True,indent=2))
