"""Independent all declared unit-pair exact normalization controls."""
import hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1])
pins={"unit_trim.py":"c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe","weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
# Independent known-equivalence tuples, not copied producer table or formula.
sets={"temperature_absolute":{"K":"300","C":"537/20","F":"8033/100"},
      "temperature_difference":{"K":"-9/5","C":"-9/5","F":"-81/25"},
      "length":{"m":"1","cm":"100","mm":"1000","km":"1/1000","in":"5000/127"},
      "mass":{"kg":"1","g":"1000","mg":"1000000"}}
def run(dim,out,u,x):
    raw=json.dumps({"dimension":dim,"output_unit":out,"trim_each_tail":"1/4","observations":[{"value":x,"unit":u,"weight":"1/2"}]},sort_keys=True).encode()
    p=subprocess.run([sys.executable,"-B",str(root/"unit_trim.py")],input=raw,capture_output=True,timeout=5)
    return raw,p
results=[]
for dim,known in sets.items():
    for source,value in known.items():
        for target,expected in known.items():
            raw,p=run(dim,target,source,value);assert p.returncode==0,p.stderr
            d=json.loads(p.stdout)
            # Source expected exact same physical quantity in each declared unit.
            assert F(d["normalized_observations"][0]["normalized_value"])==F(expected),(dim,source,target)
            assert F(d["worksheet"]["trimmed_mean"])==F(expected) and d["worksheet"]["retained_weight"]=="1/4"
            results.append({"dimension":dim,"source":source,"target":target,"expected":str(F(expected)),"input_sha256":sha(raw),"output_sha256":sha(p.stdout)})
bad=[]
for name,dim,t,u,v in [("below_absolute_zero","temperature_absolute","K","F","-459.6701"),("difference_normalized_denominator_exceeds_12","temperature_difference","C","F","0.000000000001"),("incompatible_units","length","m","kg","1")]:
    raw,p=run(dim,t,u,v);assert p.returncode==2 and p.stdout==b"",p.stderr
    bad.append({"case":name,"input_sha256":sha(raw),"refusal":p.stderr.decode().strip()})
print(json.dumps({"scope":"actual isolated fixed source, exact known quantity unit pairs; no host or deployment","source_ref":"bb72985d8ea66a27f12a4560dae992ac181507bb","pins":pins,"python":sys.version.split()[0],"exact_pair_cases":len(results),"results":results,"refusals":bad},sort_keys=True,indent=2))
