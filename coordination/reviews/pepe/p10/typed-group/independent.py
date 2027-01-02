import random,json
from typed_group import evaluate
rng=random.Random(1593);pool=[None,False,True,0,1,-1,9007199254740991,"","雪","é","e\u0301"]
def same(a,b,keys):
 return all((k in a)==(k in b) and (k not in a or type(a[k]) is type(b[k]) and a[k]==b[k]) for k in keys)
total=0
def run(rows,keys,fields):
 global total
 z=evaluate(dict(records=rows,keys=keys,summarize=fields));representatives=[];assignment=[]
 for row in rows:
  i=next((i for i,r in enumerate(representatives) if same(row,r,keys)),None)
  if i is None:i=len(representatives);representatives.append(row)
  assignment.append(i)
 assert z["assignment"]==assignment and z["group_count"]==len(representatives)
 assert sorted(j for g in z["groups"] for j in g["rows"])==list(range(len(rows)))
 for i,rep in enumerate(representatives):
  g=z["groups"][i];assert g["rows"]==[j for j,r in enumerate(rows) if same(r,rep,keys)]
  assert g["key"]==[dict(field=k,state="missing" if k not in rep else "null" if rep[k] is None else "value",value=rep.get(k)) for k in keys]
  for f in fields:
   s=g["summary"][f];assert sum(s.values())==len(g["rows"])
   assert s==dict(missing=sum(f not in rows[j] for j in g["rows"]),null=sum(f in rows[j] and rows[j][f] is None for j in g["rows"]),value=sum(f in rows[j] and rows[j][f] is not None for j in g["rows"]))
 total+=len(rows)
for i in range(384):
 keys=["a","b","c"][:1+i%3];fields=["x","y"]
 rows=[{k:rng.choice(pool) for k in keys+fields if rng.randrange(5)} for j in range(rng.randrange(60))]
 run(rows,keys,fields)
run([dict(a=i,b=i%4,x=None if i%2 else False) for i in range(256)],["a","b"],["x","b"])
a=dict(records=[],keys=["a"],summarize=["x"])
for b in ({},dict(a,records=[{}]*257),dict(a,records=[{"a":1.0}]),dict(a,records=[{"a":2**53}]),dict(a,keys=["a","a"]),dict(a,summarize=[]),dict(a,records=[{"a":"x"*257}]),dict(a,records=[{"a":"\ud800"}])):
 try:evaluate(b)
 except ValueError:pass
 else:raise AssertionError("invalid accepted")
print(json.dumps(dict(cases=385,rows=total,refusals=8,scope="Independent typed pairwise equality grouping")))
