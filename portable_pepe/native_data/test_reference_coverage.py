import unittest,random
from reference_coverage import evaluate
class T(unittest.TestCase):
 def test_reference(self):
  rng=random.Random(7051)
  for _ in range(180):
   n=rng.randrange(1,16);ids=[str(i) for i in range(n)];allids=ids+["absent"]
   graph={i:rng.sample(allids,rng.randrange(min(n+1,6))) for i in ids}
   # Independent transitive closure using Floyd-Warshall over all known and absent labels.
   reach={(i,j) for i in ids for j in graph[i]}
   for k in allids:
    for i in allids:
     for j in allids:
      if (i,k) in reach and (k,j) in reach:reach.add((i,j))
   rows=[dict(id=i,references=xs) for i,xs in graph.items()]
   z=evaluate(dict(records=rows,roots=allids[:16]))
   for r in z["roots"]:
    st=r["root"];known=sorted(i for i in ids if i==st or (st,i) in reach)
    self.assertEqual(r["known"],known)
    self.assertEqual(r["missing"],sorted(i for i in ["absent"] if i==st or (st,i) in reach))
    self.assertEqual(r["cycle_members"],[i for i in known if (i,i) in reach])
 def test_duplicate_edges(self):
  z=evaluate(dict(records=[dict(id="A",references=["B","B"])],roots=["A"]));self.assertEqual(z["unique_reference_edges"],1)
 def test_invalid(self):
  for a in ({},dict(records=[],roots=[]),dict(records=[dict(id="a",references=[])]*2,roots=["a"]),dict(records=[],roots=["a","a"]),dict(records=[dict(id="a",references=[1])],roots=["a"]),dict(records=[dict(id="a",references=["b"]*65)],roots=["a"]),dict(records=[],roots=[""])):
   with self.assertRaises(ValueError):evaluate(a)
