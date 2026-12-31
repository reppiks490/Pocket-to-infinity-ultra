import itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("typed_transpose.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),text=True,encoding="utf-8",capture_output=True,timeout=5)
values=[None,0,False,-0.0,"e\u0301","é",True,1]
n=0
for r,c in itertools.product(range(7),repeat=2):
    a={"row_count":r,"column_count":c,"rows":[[values[(i*c+j)%len(values)] for j in range(c)] for i in range(r)]}
    expected={"row_count":c,"column_count":r,"rows":[[] for _ in range(c)]}
    for i,row in enumerate(a["rows"]):
        for j,val in enumerate(row):expected["rows"][j].append(val)
    res=call(a);assert res.returncode==0 and json.dumps(json.loads(res.stdout))==json.dumps(expected)
    back=call(expected);assert back.returncode==0 and json.dumps(json.loads(back.stdout))==json.dumps(a)
    n+=2
bad=[{"row_count":1,"column_count":1,"rows":[[]]},{"row_count":True,"column_count":1,"rows":[[0]]},{"row_count":129,"column_count":0,"rows":[[]]*129},{"row_count":0,"column_count":129,"rows":[]},{"row_count":1,"column_count":1,"rows":[[{}]]},{"row_count":1,"column_count":1,"rows":[[2**53]]},{"row_count":1,"column_count":1,"rows":[["\ud800"]]},{"row_count":0,"column_count":0,"rows":[[]]}]
for x in bad:assert call(x).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
