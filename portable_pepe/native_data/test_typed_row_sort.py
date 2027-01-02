import unittest,random,itertools
from typed_row_sort import evaluate
def key(f,typ,d,o):return dict(field=f,type=typ,direction=d,state_order=list(o))
def ref(rows,keys):
 ids=list(range(len(rows)))
 for k in reversed(keys):
  f=k["field"];groups={s:[] for s in k["state_order"]}
  for i in ids:groups["missing" if f not in rows[i] else "null" if rows[i][f] is None else "value"].append(i)
  groups["value"].sort(key=lambda i:rows[i][f],reverse=k["direction"]=="desc")
  ids=[i for s in k["state_order"] for i in groups[s]]
 return ids
class T(unittest.TestCase):
 def test_oracle(self):
  r=random.Random(4071);orders=list(itertools.permutations(["missing","null","value"]))
  for i in range(256):
   rows=[]
   for j in range(r.randrange(40)):
    a={}
    if r.randrange(5):a["a"]=r.choice([None,-1,0,1,2])
    if r.randrange(5):a["b"]=r.choice([None,"","雪","á","a\u0301"])
    if r.randrange(5):a["c"]=r.choice([None,False,True])
    a["idx"]=j;rows.append(a)
   keys=[key(f,t,r.choice(["asc","desc"]),r.choice(orders)) for f,t in [("a","integer"),("b","string"),("c","boolean")]]
   z=evaluate(dict(records=rows,keys=keys));expected=ref(rows,keys);self.assertEqual(z["order"],expected);self.assertEqual(z["records"],[rows[j] for j in expected]);self.assertEqual([z["records"][j] for j in z["inverse"]],rows)
 def test_refuse(self):
  s=key("a","integer","asc",["value","null","missing"])
  for a in ({},dict(records=[{"a":False}],keys=[s]),dict(records=[],keys=[s,s]),dict(records=[],keys=[{**s,"state_order":["null","null","value"]}]),dict(records=[{}]*257,keys=[s]),dict(records=[{"a":1.0}],keys=[s]),dict(records=[{"a":2**53}],keys=[s]),dict(records=[],keys=[])):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
