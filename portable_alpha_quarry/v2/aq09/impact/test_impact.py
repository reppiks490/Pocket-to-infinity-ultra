import json,subprocess,sys,unittest,random
# Optional memory-mode arguments are exact reviewed source texts (test only).
if len(sys.argv)==3: A,I=sys.argv[1:];sys.argv=sys.argv[:1]
else:
 from pathlib import Path
 P=Path(__file__).parent; A=(P/"audit_pinned.py").read_text(); I=(P/"impact.py").read_text()
def run(src,obj):
 p=subprocess.run([sys.executable,"-I","-B","-c",src],input=json.dumps(obj).encode(),capture_output=True,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
def req(m,changed):
 a=run(A,{"sheets":{"Data":m}})
 assert a[0]==0
 return {"audit":a[1],"cells":["data!"+k for k in m],"changed":["data!"+k for k in changed]}
def v():return {"value":0}
def f(s):return {"formula":s}
class Test(unittest.TestCase):
 def test_chain(self):
  rc,o=run(I,req({"A1":v(),"B1":f("=A1"),"C1":f("=B1+A1"),"Z1":v()},["A1"]))
  self.assertEqual(rc,0);self.assertEqual(o["known_affected"],["data!B1","data!C1"]);self.assertEqual(o["order"],["data!A1","data!B1","data!C1"]);self.assertTrue(o["complete"]);self.assertIn("<table>",o["html"])
 def test_disconnected(self):
  _,o=run(I,req({"A1":v(),"B1":v(),"C1":f("=B1")},["A1"]))
  self.assertEqual(o["known_affected"],[]);self.assertEqual(o["order"],["data!A1"])
 def test_unknowns(self):
  cases=[{"A1":v(),"B1":f("=A1+C1")},{"A1":v(),"B1":f("=INDIRECT(A1)")},{"A1":v(),"B1":f("=C1+A1"),"C1":f("=B1")}]
  for m in cases:
   rc,o=run(I,req(m,["A1"]));self.assertEqual(rc,0);self.assertFalse(o["complete"]);self.assertIsNone(o["order"]);self.assertIn("INCOMPLETE",o["text"])
 def test_multi_seed(self):
  _,o=run(I,req({"A1":v(),"B1":f("=A1"),"C1":f("=B1")},["B1","A1"]))
  self.assertEqual(o["known_affected"],["data!C1"]);self.assertEqual(o["order"],["data!A1","data!B1","data!C1"])
 def test_graph_oracle(self):
  rng=random.Random(7)
  for _ in range(12):
   m={}; dep={}
   for i in range(1,9):
    k="A"+str(i);ds=["A"+str(j) for j in range(1,i) if rng.randrange(3)==0];dep[k]=ds;m[k]=f("="+"+".join(ds)) if ds else v()
   seeds=["A1","A3"];expected=set(seeds)
   while True:
    old=set(expected);expected|={k for k,ds in dep.items() if old.intersection(ds)}
    if old==expected:break
   rc,o=run(I,req(m,seeds));self.assertEqual(rc,0);self.assertEqual(set(o["known_affected"]),{"data!"+k for k in expected-set(seeds)})
   order=[k.split("!")[1] for k in o["order"]];self.assertEqual(set(order),expected)
   for k in order:
    for d in dep[k]:
     if d in expected:self.assertLess(order.index(d),order.index(k))
 def test_refusals(self):
  x=req({"A1":v(),"B1":f("=A1")},["A1"])
  for y in [{**x,"changed":["data!Z1"]},{**x,"changed":["data!A1","data!A1"]},{**x,"cells":[]},{**x,"cells":["data!A1","data!<script>"]},{**x,"audit":{**x["audit"],"edges":999}},{**x,"audit":{**x["audit"],"formulas":2}},{**x,"changed":[]}]:
   rc,o=run(I,y);self.assertEqual(rc,2);self.assertIn("error",o)
 def test_bound(self):
  m={f"A{i}":v() for i in range(1,257)}
  rc,o=run(I,req(m,list(m)));self.assertEqual(rc,0);self.assertEqual(len(o["order"]),256)
if __name__=="__main__":unittest.main()
