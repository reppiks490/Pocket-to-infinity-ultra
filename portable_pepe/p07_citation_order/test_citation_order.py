import itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("citation_order.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
recs=[{"id":i,"title":"Original synthetic "+i,"year":None if i=="x" else 2026} for i in ("é","e\u0301","x","uncited")]
n=0
for perm in itertools.permutations(["é","e\u0301","x"]):
    a={"records":recs,"sections":[{"label":"one","citations":[perm[0],perm[1],perm[0]]},{"label":"two","citations":[perm[2],perm[1]]}]}
    r=call(a);assert r.returncode==0
    out=json.loads(r.stdout)
    assert [x["id"] for x in out["bibliography"]]==list(perm)
    assert [x["number"] for x in out["bibliography"]]==[1,2,3]
    assert [x["number"] for x in out["sections"][0]["citations"]]==[1,2,1]
    assert [x["number"] for x in out["sections"][1]["citations"]]==[3,2]
    assert out["uncited_ids"]==["uncited"] and "not externally verified" in out["authority"];n+=1
base={"records":recs,"sections":[{"label":"z","citations":["x"]}]}
bad=[{**base,"sections":[{"label":"z","citations":["missing"]}]},{**base,"records":recs+[recs[0]]},{**base,"sections":[{"label":"z","citations":[]},{"label":"z","citations":[]}]},{**base,"records":[{**recs[0],"year":True}]},{**base,"records":[{**recs[0],"title":""}]},{**base,"sections":[{"label":"z","citations":[None]}]},{**base,"records":[{**recs[0],"id":"\ud800"}]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refused":len(bad)}))
