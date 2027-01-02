import unittest,random,json
from typed_group import evaluate
class T(unittest.TestCase):
 def test_oracle(self):
  rng=random.Random(4407);pool=[None,False,0,True,1,"1","雪","é","e\u0301",""]
  for _ in range(320):
   rows=[{k:rng.choice(pool) for k in ("a","b","x","y") if rng.randrange(5)} for _ in range(rng.randrange(60))]
   z=evaluate(dict(records=rows,keys=["a","b"],summarize=["x","y"]))
   def canonical(r):return json.dumps([[k,r[k]] if k in r else [k] for k in ("a","b")],ensure_ascii=True,separators=(",",":"))
   names=list(dict.fromkeys(canonical(r) for r in rows));self.assertEqual(z["assignment"],[names.index(canonical(r)) for r in rows])
   self.assertEqual(z["group_count"],len(names))
   for i,n in enumerate(names):
    g=z["groups"][i];indices=[j for j,r in enumerate(rows) if canonical(r)==n];self.assertEqual(g["rows"],indices)
    for f in ("x","y"):
     self.assertEqual(g["summary"][f],dict(missing=sum(f not in rows[j] for j in indices),null=sum(f in rows[j] and rows[j][f] is None for j in indices),value=sum(f in rows[j] and rows[j][f] is not None for j in indices)))
 def test_refusal(self):
  a=dict(records=[],keys=["a"],summarize=["x"])
  for b in ({},dict(a,records=[{}]*257),dict(a,records=[{"a":1.0}]),dict(a,records=[{"a":2**53}]),dict(a,keys=["a","a"]),dict(a,summarize=[]),dict(a,records=[{"a":"x"*257}]),dict(a,records=[{"a":"\ud800"}])):
   with self.assertRaises(ValueError):evaluate(b)
if __name__=="__main__":unittest.main()
