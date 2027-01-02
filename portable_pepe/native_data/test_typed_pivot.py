import unittest,random,json
from typed_pivot import evaluate
class T(unittest.TestCase):
 def test_oracle(self):
  rng=random.Random(4076);pool=[None,False,0,True,1,"1","雪",""]
  def key(r,f):return json.dumps([r[f]] if f in r else [],ensure_ascii=True,separators=(",",":"))
  def desc(r,f):return dict(state="missing" if f not in r else "null" if r[f] is None else "value",value=r.get(f))
  for _ in range(320):
   rows=[{f:rng.choice(pool) for f in ("r","c","v") if rng.randrange(5)} for i in range(rng.randrange(60))]
   x=list(dict.fromkeys(key(r,"r") for r in rows));y=list(dict.fromkeys(key(r,"c") for r in rows));z=evaluate(dict(records=rows,row_field="r",column_field="c",value_field="v"));expected=[]
   for i,k in enumerate(x):
    for j,l in enumerate(y):
     obs=[dict(source_index=q,**desc(r,"v")) for q,r in enumerate(rows) if key(r,"r")==k and key(r,"c")==l]
     if obs:expected.append(dict(row=i,column=j,status="unique" if len(obs)==1 else "collision",observations=obs))
   self.assertEqual(z["cells"],expected);self.assertEqual(z["collision_cell_count"],sum(q["status"]=="collision" for q in expected));self.assertEqual(z["unobserved_cell_count"],len(x)*len(y)-len(expected))
 def test_refusal(self):
  a=dict(records=[],row_field="r",column_field="c",value_field="v")
  for b in ({},dict(a,records=[{}]*257),dict(a,records=[{"r":i} for i in range(65)]),dict(a,records=[{"r":1.0}]),dict(a,records=[{"r":2**53}]),dict(a,value_field="r"),dict(a,row_field=""),dict(a,records=[{"v":"\ud800"}])):
   with self.assertRaises(ValueError):evaluate(b)
