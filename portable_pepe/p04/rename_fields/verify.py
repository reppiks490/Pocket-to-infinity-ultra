import random,json
from rename_fields import rename
rng=random.Random(84);positive=negative=0
fields=["A","B","é","e\u0301","x"]
vals=[None,False,0,0.0,-0.0,"",True,"文字","null"]
def same(a,b):return json.dumps(a,ensure_ascii=True)==json.dumps(b,ensure_ascii=True)
for _ in range(200):
    rows=[{k:rng.choice(vals) for k in rng.sample(fields,rng.randint(0,len(fields)))} for j in range(12)]
    perm=rng.sample(fields,len(fields));mapping=list(map(list,zip(fields,perm)))
    r=rename({"rows":rows,"mapping":mapping})
    assert same(r["rows"],[{perm[fields.index(k)]:v for k,v in row.items()} for row in rows])
    assert same(rename({"rows":r["rows"],"mapping":r["inverse"]})["rows"],rows)
    positive+=2
for bad in [{"rows":[{"A":None,"B":0}],"mapping":[["A","B"]]},{"rows":[{"A":0}],"mapping":[["A","B"],["A","C"]]},{"rows":[],"mapping":[["A","B"],["C","B"]]},{"rows":[{"A":[]}],"mapping":[["A","B"]]},{"rows":[{"A":2**53}],"mapping":[["A","B"]]},{"rows":[{"":0}],"mapping":[["A","B"]]},{"rows":[],"mapping":[["A",""]]},{"rows":[],"mapping":[]},{"rows":[{"A":float("inf")}],"mapping":[["A","B"]]}]:
    try:rename(bad)
    except ValueError:negative+=1
    else:raise AssertionError
print(json.dumps({"positive":positive,"refusals":negative,"seed":84}))
