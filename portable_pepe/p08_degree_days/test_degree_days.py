from fractions import Fraction
import itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("degree_days.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
def day(d,lo,hi):return {"date":d,"min_millicelsius":lo,"max_millicelsius":hi}
n=0
for base in [-1000,0,18000,21000]:
    for lo,hi in [(-1001,1000),(0,0),(17999,18000),(18000,18001),(20000,30000)]:
        a={"base_millicelsius":base,"days":[day("2024-02-28",lo,hi),day("2024-03-01",base,base)]}
        r=call(a);assert r.returncode==0
        v=json.loads(r.stdout);delta=Fraction(lo+hi,2000)-Fraction(base,1000)
        assert Fraction(v["heating_numerator"],v["denominator"])==max(0,-delta)
        assert Fraction(v["cooling_numerator"],v["denominator"])==max(0,delta)
        assert v["observed_days"]==2 and v["days"][1]["heating_numerator"]==0 and v["days"][1]["cooling_numerator"]==0
        n+=1
base={"base_millicelsius":18000,"days":[day("2024-02-28",0,1000)]}
bad=[{**base,"base_millicelsius":False},{**base,"days":[]},{**base,"days":[day("2023-02-29",0,1)]},{**base,"days":[day("2024-02-28",1,0)]},{**base,"days":[day("2024-02-28",0,100001)]},{**base,"days":base["days"]*2},{**base,"days":[day("2024-03-01",0,1),day("2024-02-28",0,1)]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
