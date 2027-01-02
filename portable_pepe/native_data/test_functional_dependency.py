import unittest,random,itertools
from functional_dependency import evaluate
def token(v):return type(v).__name__,v
class T(unittest.TestCase):
 def test_seeded_pair_oracle(self):
  rng=random.Random(40469)
  pool=[None,False,True,0,1,-1,"0","雪",""]
  for n in range(256):
   rows=[{k:rng.choice(pool) for k in ["a","b","c"] if rng.randrange(6)} for _ in range(rng.randrange(35))]
   z=evaluate(dict(records=rows,determinant=["a","b"],dependent=["c"]))
   eligible=[i for i,r in enumerate(rows) if set(r)=={"a","b","c"}]
   pairs=[(i,j) for i,j in itertools.combinations(eligible,2) if all(token(rows[i][k])==token(rows[j][k]) for k in ["a","b"])]
   conflicts=[(i,j) for i,j in pairs if token(rows[i]["c"])!=token(rows[j]["c"])]
   self.assertEqual(z["eligible"],len(eligible));self.assertEqual(z["comparable_pairs"],len(pairs));self.assertEqual(z["conflicting_pairs"],len(conflicts))
   self.assertEqual(sorted(i for g in z["groups"] for i in g["rows"]),eligible)
   self.assertEqual([v["row"] for v in z["incomplete"]],[i for i in range(len(rows)) if i not in eligible])
   for g in z["groups"]:
    self.assertEqual(sorted(i for c in g["dependent_classes"] for i in c),g["rows"])
    if g["witness"]:self.assertIn(tuple(sorted(g["witness"])),conflicts)
 def test_literal_missing_and_types(self):
  r=[{"a":False,"c":0},{"a":0,"c":1},{"a":False,"c":None},{"a":False},{"a":False,"c":0}]
  z=evaluate(dict(records=r,determinant=["a"],dependent=["c"]))
  self.assertEqual((z["eligible"],z["comparable_pairs"],z["conflicting_pairs"]),(4,3,2));self.assertEqual(z["incomplete"],[{"row":3,"missing_determinant":[],"missing_dependent":["c"]}])
 def test_refusals(self):
  for a in ({},dict(records=[],determinant=["a","a"],dependent=["c"]),dict(records=[],determinant=["a"],dependent=["a"]),dict(records=[{"a":[]}],determinant=["a"],dependent=["c"]),dict(records=[{"a":0.0}],determinant=["a"],dependent=["c"]),dict(records=[{}]*257,determinant=["a"],dependent=["c"]),dict(records=[{"a":2**53}],determinant=["a"],dependent=["c"]),dict(records=[{"a":"x"*257}],determinant=["a"],dependent=["c"])):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
