import unittest,random,json
from typed_lookup import evaluate
def k(row,fs,policy):
 if any(f not in row for f in fs):return "missing_key",None
 v=[row[f] for f in fs]
 if policy=="never" and None in v:return "null_key",None
 return "eligible",json.dumps(v,ensure_ascii=True,separators=(",",":"))
def args(l,r,policy="literal"):return dict(left=l,right=r,left_keys=["a"],right_keys=["x"],right_fields=["v","z"],null_policy=policy)
class T(unittest.TestCase):
 def test_reference(self):
  rng=random.Random(4073);pool=[None,False,0,True,1,"0","雪",""]
  for _ in range(256):
   l=[{f:rng.choice(pool) for f in ("a","u") if rng.randrange(5)} for i in range(rng.randrange(30))]
   r=[{f:rng.choice(pool) for f in ("x","v","z") if rng.randrange(5)} for i in range(rng.randrange(30))]
   for policy in ("literal","never"):
    z=evaluate(args(l,r,policy));used=set()
    for i,q in enumerate(l):
     s,key=k(q,["a"],policy);m=[j for j,v in enumerate(r) if s=="eligible" and k(v,["x"],policy)==("eligible",key)]
     want=s if s!="eligible" else "matched" if len(m)==1 else "ambiguous" if m else "unmatched";a=z["rows"][i];self.assertEqual(a["status"],want);self.assertEqual(a["match_count"],len(m));self.assertEqual(a["left"],q)
     if want=="matched":
      j=m[0];used.add(j);self.assertEqual(a["right_projection"],{f:r[j][f] for f in ("v","z") if f in r[j]});self.assertEqual(a["missing_projection"],[f for f in ("v","z") if f not in r[j]])
     else:self.assertIsNone(a["right_projection"])
    self.assertEqual(z["unjoined_right_indices"],[j for j in range(len(r)) if j not in used]);self.assertEqual(sum(z["counts"].values()),len(l))
 def test_refuse(self):
  for a in ({},args([{}]*257,[]),args([{"a":1.0}],[]),args([],[],"bad"),{**args([],[]),"left_keys":[]},{**args([],[]),"right_keys":["x","y"]},{**args([],[]),"right_fields":["v","v"]},args([{"a":2**53}],[])):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
