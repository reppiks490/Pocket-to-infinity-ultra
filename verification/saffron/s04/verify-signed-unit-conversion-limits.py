"""Independent signed unit normalization at exact decimal representability limits."""
import hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]);pins={"unit_round.py":"9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a","round_rows.py":"f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(a):
    raw=json.dumps(a,sort_keys=True,separators=(",",":")).encode()
    p=subprocess.run([sys.executable,"-B",str(root/"unit_round.py")],input=raw,capture_output=True,timeout=5);return raw,p
# Explicit independently calculated small terminating inputs, large admitted conversions, and out-of-bound cases.
vectors=[
("length","m","0.00000001","0.00000001",None,"999999999999.99999999",None),
("length","cm","0.000001","0.00000001","0.00000001","999999999999.999999","0.00000001"),
("length","mm","0.00001","0.00000001","0.00000001","999999999999.99999","0.00000001"),
("length","km","0.00000001","0.00001",None,"999999999.99999999","1000000000"),
("length","in","0.00005","0.00000127","0.000001","999999999999.9999","0.00000001"),
("mass","kg","0.00000001","0.00000001",None,"999999999999.99999999",None),
("mass","g","0.00001","0.00000001","0.00000001","999999999999.99999","0.00000001"),
("mass","mg","0.01","0.00000001","0.00000001","999999999999.99","0.00000001")]
# Exact expected conversion factors supplied independently as simple definition ratios.
factor={"m":F(1),"cm":F(1,100),"mm":F(1,1000),"km":F(1000),"in":F("0.0254"),"kg":F(1),"g":F(1,1000),"mg":F(1,1000000)}
results=[];refusals=[]
for dim,u,minimum,want,tiny,big,bad in vectors:
    for token,expected in [(minimum,F(want)),("-"+minimum,-F(want)),(big,F(big)*factor[u]),("-"+big,-F(big)*factor[u]),("-0.00000000",F(0))]:
        a={"dimension":dim,"scale":6,"mode":"half_even","rows":[{"id":"X","value":token,"unit":u}]}
        raw,p=run(a);assert p.returncode==0,(u,token,p.stderr)
        d=json.loads(p.stdout);r=d["normalized_rows"][0];assert r["original_value"]==token and F(r["normalized_value"])==expected and F(d["rounding"]["exact_total"])==expected
        assert d["rounding"]["rounded_total_units"]==round(expected*10**6)
        results.append({"unit":u,"value":token,"normalized":str(expected),"input_sha256":sha(raw),"output_sha256":sha(p.stdout)})
    for token in sorted({v for v in (tiny,bad) if v}):
        raw,p=run({"dimension":dim,"scale":6,"mode":"half_even","rows":[{"id":"X","value":token,"unit":u}]})
        assert p.returncode==2 and p.stdout==b"",(u,token,p.stdout,p.stderr)
        refusals.append({"unit":u,"value":token,"input_sha256":sha(raw)})
assert F("0.00005")*factor["in"]!=F("0.00005")*F("0.025")
print(json.dumps({"source_ref":"637e5d9d533196c9ee074f643a92f25c59ba5e05","pins":pins,"scope":"actual isolated exact signed unit representability checks; no installed host","results":results,"refusals":refusals,"incorrect_inch_factor_detected":True,"python":sys.version.split()[0]},sort_keys=True,indent=2))
