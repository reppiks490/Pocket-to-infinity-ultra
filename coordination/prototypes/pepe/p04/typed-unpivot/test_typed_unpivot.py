import unittest,random,json
from typed_unpivot import evaluate
def pivot(rows):
 def identity(r,k):return json.dumps([r[k]] if k in r else [],ensure_ascii=True,separators=(",",":"))
 def d(r,k):return dict(state="missing" if k not in r else "null" if r[k] is None else "value",value=r.get(k))
 x={};y={};cells={}
 for i,r in enumerate(rows):
  a,b=identity(r,"r"),identity(r,"c")
  x.setdefault(a,d(r,"r"));y.setdefault(b,d(r,"c"))
  k=(list(x).index(a),list(y).index(b));cells.setdefault(k,[]).append(dict(source_index=i,**d(r,"v")))
 return dict(row_axis=list(x.values()),column_axis=list(y.values()),cells=[dict(row=i,column=j,status="collision" if len(v)>1 else "unique",observations=v) for (i,j),v in cells.items()],source_rows=len(rows),row_field="r",column_field="c",value_field="v")
class T(unittest.TestCase):
 def test_identity(self):
  rng=random.Random(4078);pool=[None,False,0,True,1,"1","雪","é","e\u0301",""]
  for _ in range(320):
   rows=[{f:rng.choice(pool) for f in ("r","c","v") if rng.randrange(4)} for i in range(rng.randrange(90))]
   q=pivot(rows);rng.shuffle(q["cells"])
   for c in q["cells"]:rng.shuffle(c["observations"])
   self.assertEqual(evaluate(q)["records"],rows)
 def test_invalid(self):
  import copy
  base=pivot([{"r":1,"c":2,"v":3},{"r":1,"c":2}])
  cases=[{},dict(base,source_rows=3),dict(base,row_field="v"),dict(base,row_axis=base["row_axis"]*2),dict(base,cells=[]),dict(base,cells=base["cells"]*2)]
  for mod in ("index","state","status"):
   v=copy.deepcopy(base)
   if mod=="index":v["cells"][0]["observations"][1]["source_index"]=0
   elif mod=="state":v["cells"][0]["observations"][0]["state"]="missing"
   else:v["cells"][0]["status"]="unique"
   cases.append(v)
  for a in cases:
   with self.assertRaises(ValueError):evaluate(a)
