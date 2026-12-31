"""Verify mixed-unit weighted trim against exact separately normalized CLI input."""
from fractions import Fraction as F
import hashlib,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1])
pins={"unit_trim.py":"c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe","weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=10)
temp=[("0","C","1/2"),("32","F","1/3"),("273.15","K","1/6"),("50","F","2"),("373.15","K","1")]
length=[("1","in","1"),("2.54","cm","1"),("25.4","mm","1"),("0.0254","m","1")]
mixed64=[(("10","C","1/2"),("50","F","1/2"),("283.15","K","1/2"))[i%3] for i in range(64)]
cases=[("fractional_duplicates","temperature_absolute","C",temp,["0","0","0","10","100"],"1/4","10"),
       ("exact_inch_duplicates","length","cm",length,["127/50"]*4,"1/8","127/50"),
       ("max64_mixed_equal","temperature_absolute","C",mixed64,["10"]*64,"499999/1000000","10")]
results=[]
for name,dim,unit,rows,expected,t,trimmed in cases:
    raw=json.dumps({"dimension":dim,"output_unit":unit,"trim_each_tail":t,"observations":[{"value":v,"unit":u,"weight":w} for v,u,w in rows]},sort_keys=True).encode()
    fixed=json.dumps({"trim_each_tail":t,"observations":[{"value":v,"weight":row[2]} for v,row in zip(expected,rows)]},sort_keys=True,separators=(",",":")).encode()
    p=run("unit_trim.py",raw);q=run("weighted_trim.py",fixed);assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    out=json.loads(p.stdout);core=json.loads(q.stdout)
    assert out["worksheet"]==core and out["input_sha256"]==sha(raw) and out["normalized_input_sha256"]==sha(fixed)
    assert [r["normalized_value"] for r in out["normalized_observations"]]==expected
    assert core["trimmed_mean"]==trimmed
    assert F(core["total_weight"])==sum(F(r[2]) for r in rows)
    wrong=json.loads(fixed);wrong["observations"][0]["value"]=str(F(expected[0])+1)
    z=run("weighted_trim.py",json.dumps(wrong,sort_keys=True,separators=(",",":")).encode())
    assert z.returncode==0 and json.loads(z.stdout)["mean"]!=core["mean"]
    results.append({"wrong_normalized_value_detected":True,"case":name,"rows":len(rows),"input_sha256":sha(raw),"normalized_input_sha256":sha(fixed),"output_sha256":sha(p.stdout),"total_weight":core["total_weight"],"retained_weight":core["retained_weight"],"trimmed_mean":trimmed,"exact_core_receipt":True})
print(json.dumps({"scope":"actual isolated CLI fixed source comparison, no host or deployment","source_ref":"bb72985d8ea66a27f12a4560dae992ac181507bb","pins":pins,"python":sys.version.split()[0],"cases":results},sort_keys=True,indent=2))
