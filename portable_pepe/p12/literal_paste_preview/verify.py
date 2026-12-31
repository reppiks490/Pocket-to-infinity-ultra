import random,json,copy,math
from literal_paste_preview import preview
rng=random.Random(881)
vals=[None,False,True,0,1,0.0,-0.0,1.0,"0","é","e\u0301","=SUM(A1:A2)","",9007199254740991]
def same(a,b):return json.dumps(a,ensure_ascii=True)==json.dumps(b,ensure_ascii=True)
positive=negative=0
for _ in range(200):
    rows=[[rng.choice(vals) for j in range(8)] for i in range(6)]
    r,c=rng.randrange(5),rng.randrange(7)
    old=[row[c:c+2] for row in rows[r:r+2]];new=[[rng.choice(vals) for j in range(2)] for i in range(2)]
    before=copy.deepcopy(rows);anchor=chr(65+c)+str(r+1)
    x=preview({"rows":rows,"anchor":anchor,"expected":old,"replacement":new})
    oracle=copy.deepcopy(rows)
    for i in range(2):oracle[r+i][c:c+2]=new[i][:]
    assert same(rows,before) and same(x["rows"],oracle)
    assert len(x["changes"])==sum(not same(old[i][j],new[i][j]) for i in range(2) for j in range(2))
    assert same(preview({"rows":x["rows"],**x["inverse"]})["rows"],before)
    positive+=2
base={"rows":[[0,False,-0.0,None]],"anchor":"B1","expected":[[False,-0.0]],"replacement":[[0,0.0]]}
assert len(preview(base)["changes"])==2;positive+=1
for bad in [dict(base,expected=[[0,-0.0]]),dict(base,expected=[[False,0.0]]),dict(base,anchor="D1"),dict(base,anchor="b1"),dict(base,replacement=[[1]]),dict(base,replacement=[[1,float("nan")]]),dict(base,replacement=[[1,2**53]]),dict(base,replacement=[[1,[]]]),dict(base,rows=[[0],[1,2]]),dict(base,foo=0),dict(base,replacement=[[1,"x"*4097]])]:
    try:preview(bad)
    except ValueError:negative+=1
    else:raise AssertionError("invalid input accepted")
print(json.dumps({"positive":positive,"refusals":negative,"seed":881}))
