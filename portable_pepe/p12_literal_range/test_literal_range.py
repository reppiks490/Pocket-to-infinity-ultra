import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("literal_range.py")
def call(a):return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
rows=[[None,False,0,"é","e\u0301","=literal"]+[i*100+j for j in range(24)] for i in range(10)]
n=0
for start,end,r0,r1,c0,c1,labels in [("A1","C2",0,1,0,2,["A","B","C"]),("D2","F3",1,2,3,5,["D","E","F"]),("Z1","AB4",0,3,25,27,["Z","AA","AB"]),("AD10","AD10",9,9,29,29,["AD"])]:
    r=call({"rows":rows,"start":start,"end":end});assert r.returncode==0
    v=json.loads(r.stdout);assert json.dumps(v["rows"])==json.dumps([row[c0:c1+1] for row in rows[r0:r1+1]])
    assert v["row_numbers"]==list(range(r0+1,r1+2)) and v["columns"]==labels;n+=1
for r0 in range(3):
    for r1 in range(r0,3):
        for c0 in range(3):
            for c1 in range(c0,3):
                a={"rows":rows,"start":chr(65+c0)+str(r0+1),"end":chr(65+c1)+str(r1+1)}
                v=json.loads(call(a).stdout); assert json.dumps(v["rows"])==json.dumps([row[c0:c1+1] for row in rows[r0:r1+1]])
                assert v["columns"]==[chr(65+x) for x in range(c0,c1+1)] and v["row_numbers"]==list(range(r0+1,r1+2))
                n+=1
base={"rows":rows,"start":"A1","end":"C2"}
bad=[{**base,"start":"A0"},{**base,"end":"AE1"},{**base,"start":"B2","end":"A1"},{**base,"start":"a1"},{**base,"start":"A1:B2"},{**base,"rows":[[None],[False,0]]},{**base,"rows":[[{}]]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
