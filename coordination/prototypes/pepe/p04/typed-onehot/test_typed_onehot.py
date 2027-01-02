import unittest,random,json
from typed_onehot import evaluate
class T(unittest.TestCase):
 def test_roundtrip(self):
  rng=random.Random(4083);vals=[None,False,0,True,1,"1","雪","é","e\u0301",""]
  def desc(r,k):return dict(state="missing" if k not in r else "null" if r[k] is None else "value",value=r.get(k))
  def js(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"))
  for _ in range(320):
   names=["a","b","c"][:rng.randrange(1,4)];rows=[{k:rng.choice(vals) for k in names if rng.randrange(4)} for j in range(rng.randrange(1,100))]
   fields=[]
   for k in names:
    ds=[json.loads(x) for x in sorted({js(desc(r,k)) for r in rows})];rng.shuffle(ds);fields.append(dict(name=k,categories=ds))
   z=evaluate(dict(fields=fields,records=rows));back=[]
   for bits in z["matrix"]:
    self.assertEqual(sum(bits),len(names));rest={}
    for bit,col in zip(bits,z["columns"]):
     if bit and col["state"]!="missing":rest[col["field"]]=col["value"]
    back.append(rest)
   self.assertEqual(js(back),js(rows))
 def test_invalid(self):
  d=dict(state="value",value=0);f=dict(name="a",categories=[d]);b=dict(fields=[f],records=[{"a":0}])
  for a in ({},dict(b,fields=[]),dict(b,fields=[f,f]),dict(b,fields=[dict(f,categories=[d,d])]),dict(b,records=[{"a":False}]),dict(b,records=[{}]),dict(b,records=[{"a":None}]),dict(b,records=[{"a":1.1}]),dict(b,fields=[dict(f,categories=[dict(state="missing",value=0)])])):
   with self.assertRaises(ValueError):evaluate(a)
