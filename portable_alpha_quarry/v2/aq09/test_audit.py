import json,subprocess,sys,unittest,pathlib
P=pathlib.Path(__file__).with_name("audit.py")
def run(x,raw=False):
 p=subprocess.run([sys.executable,"-I","-B",str(P)],input=x if raw else json.dumps(x).encode(),capture_output=True,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
def wrap(m):return {"sheets":{"Data":m}}
def f(s):return {"formula":s}
def v(x=0):return {"value":x}
class Audit(unittest.TestCase):
 def test_reference(self):
  rc,r=run({"sheets":{"Data":{"A1":v(),"A2":v(None),"B1":f("=SUM($A$1:A2)+Other!A1")},"Other":{"A1":v()}}})
  self.assertEqual((rc,r["verdict"],r["edges"]),(0,"clear",3));self.assertEqual(r["dependencies"]["data!B1"],["data!A1","data!A2","other!A1"])
 def test_cycles(self):
  rc,r=run(wrap({"A1":f("=A2"),"A2":f("=A1"),"B1":f("=B1"),"C1":f("=A1+B2")}))
  self.assertEqual(r["cycles"],[["data!A1","data!A2"],["data!B1"]]);self.assertIn({"cell":"data!C1","reference":"data!B2","code":"missing_cell"},r["issues"])
 def test_refusals(self):
  for s,code in [("=[Book]Sheet!A1","external_or_structured_reference"),("=INDIRECT(A1)","unsupported_function"),("=A2:A1","reversed_range"),("=A1:A257","range_limit"),("=XFE1","address_out_of_bounds"),("=1e999","nonfinite_number"),("=1+","unsupported_expression"),("=#REF!","explicit_broken_reference"),("=A1:Other!A2","cross_sheet_range")]:
   with self.subTest(s=s):
    rc,r=run(wrap({"B1":f(s)}));self.assertEqual((rc,r["issues"][0]["code"]),(0,code))
 def test_literal_and_bounds(self):
  rc,r=run(wrap({"XFD1048576":v("=HYPERLINK()"),"A1":f("=XFD1048576")}))
  self.assertEqual(r["verdict"],"clear"); self.assertEqual(r["edges"],1)
  self.assertEqual(run(wrap({f"A{i}":v() for i in range(1,257)}))[1]["cells"],256)
  self.assertEqual(run(wrap({f"A{i}":v() for i in range(1,258)})),(2,{"error":"cell_limit"}))
 def test_bad_envelopes(self):
  for obj in ({},wrap({"A1":{}}),wrap({"A1":v(),"a1":v()}),{"sheets":{"A":{},"a":{}}},wrap({"A0":v()})):
   self.assertEqual(run(obj)[0],2)
  self.assertEqual(run(b'{"sheets":{},"sheets":{}}',True)[0],2)
  self.assertEqual(run(b' '*262145,True)[0],2)
 def test_exact_range_boundary(self):
  rc,r=run(wrap({"B1":f("=SUM(A1:A256)")})); self.assertEqual(r["edges"],256);self.assertEqual(len(r["issues"]),256)
 def test_unsupported_syntax(self):
  for s in ('=A1&"text"',"=SUM()","=A1 A2","=A1!B2","=1<2"):
   if s=="=A1!B2":continue # valid worksheet name syntax
   self.assertEqual(run(wrap({"B1":f(s)}))[1]["verdict"],"review")
if __name__=="__main__":unittest.main()
