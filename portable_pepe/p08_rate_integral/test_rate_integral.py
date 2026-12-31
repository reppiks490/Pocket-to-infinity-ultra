from fractions import Fraction
import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("rate_integral.py")
def call(a):return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
def row(t,x):return {"second":t,"rate_ml_s":x}
n=0
for dt in range(1,13):
    for x,y in [(0,0),(1,2),(19,0)]:
        a={"max_gap_seconds":dt,"samples":[row(0,x),row(dt,y),row(2*dt+1,0),row(3*dt+1,None)]}
        r=call(a);assert r.returncode==0
        v=json.loads(r.stdout);assert Fraction(v["volume_numerator"],v["denominator"])==Fraction((x+y)*dt,2)
        assert v["covered_seconds"]==dt and v["excluded_seconds"]==2*dt+1 and not v["complete"]
        assert [s["status"] for s in v["segments"]]==["included","gap","missing"];n+=1
base={"max_gap_seconds":1,"samples":[row(0,0),row(1,1)]}
bad=[{**base,"max_gap_seconds":True},{**base,"samples":[row(1,0),row(1,1)]},{**base,"samples":[row(0,-1),row(1,0)]},{**base,"samples":[row(0,0.0),row(1,1)]},{**base,"samples":[row(0,0)]},{**base,"samples":[row(0,None),row(0,0)]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
