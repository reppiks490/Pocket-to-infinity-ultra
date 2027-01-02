import random,itertools,json
from typed_row_sort import evaluate
rng=random.Random(158010);orders=list(itertools.permutations(["value","null","missing"]))
def ref(rows,keys):
 ranks=[]
 for k in keys:
  f=k["field"];values=sorted({r[f] for r in rows if f in r and r[f] is not None},reverse=k["direction"]=="desc")
  ranks.append(({v:i for i,v in enumerate(values)},{s:i for i,s in enumerate(k["state_order"])}))
 def make(i):
  r=rows[i];out=[]
  for k,(v,states) in zip(keys,ranks):
   f=k["field"];s="missing" if f not in r else "null" if r[f] is None else "value";out.append((states[s],v[r[f]] if s=="value" else 0))
  return tuple(out)+(i,)
 order=sorted(range(len(rows)),key=make);return order
cases=[]
for i in range(320):
 rows=[]
 for j in range(rng.randrange(60)):
  r={"index":j}
  for f,vs in (("a",[None,0,1,-1,9007199254740991]),("b",[None,"","雪","😀","a\u0301","á"]),("c",[None,True,False])):
   if rng.randrange(6):r[f]=rng.choice(vs)
  rows.append(r)
 keys=[dict(field=f,type=typ,direction=rng.choice(["asc","desc"]),state_order=list(rng.choice(orders))) for f,typ in (("a","integer"),("b","string"),("c","boolean"))];rng.shuffle(keys);cases.append((rows,keys))
key=dict(field="a",type="integer",direction="desc",state_order=["null","missing","value"])
cases.extend([([{"a":i%3,"index":i} for i in range(256)],[key]),([{}]*256,[key]),([],[key])])
checks=0
for rows,keys in cases:
 z=evaluate(dict(records=rows,keys=keys));expected=ref(rows,keys);assert z["order"]==expected;assert z["records"]==[rows[i] for i in expected];assert [z["records"][i] for i in z["inverse"]]==rows;assert z["row_count"]==len(rows);checks+=4
bad=[{},dict(records=[{"a":False}],keys=[key]),dict(records=[{"a":1.0}],keys=[key]),dict(records=[],keys=[key,key]),dict(records=[{}]*257,keys=[key]),dict(records=[{"a":"\ud800"}],keys=[key]),dict(records=[],keys=[{**key,"direction":"up"}]),dict(records=[],keys=[{**key,"state_order":["value","value","null"]}])]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(cases=len(cases),field_checks=checks,expected_refusals=len(bad),source_tests=2)))
